"""Trusted local research composition; unapproved or missing config stays disabled."""

import argparse
import asyncio
import os
from decimal import ROUND_CEILING, Decimal
from pathlib import Path
from typing import Literal

from psycopg.types.json import Jsonb
from pydantic import Field

from pib.adapters.openai.scoped_model import ScopedOpenAIModel
from pib.adapters.postgres.attention import PostgresAttentionRepository
from pib.adapters.postgres.canonical_intents import PostgresCanonicalIntentRepository
from pib.adapters.postgres.database import Database
from pib.adapters.postgres.final_briefs import PostgresFinalBriefs
from pib.adapters.postgres.personal_research import PostgresPersonalResearch
from pib.adapters.postgres.research_execution import PostgresResearchSessions
from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.adapters.postgres.tracking import PostgresTrackingRepository
from pib.adapters.postgres.workbench import PostgresConversationHistory
from pib.adapters.postgres.world import PostgresWorldRepository
from pib.adapters.research_tools.http import (
    ResearchToolProvider,
    SourceDenied,
    create_research_tool_provider,
)
from pib.adapters.research_tools.portfolio import PortfolioSearchAdapter
from pib.adapters.research_tools.tavily_parallel import ParallelSearchAdapter, TavilySearchAdapter
from pib.adapters.research_tools.web_portfolio import (
    BraveNewsDiscoveryAdapter,
    BraveWebDiscoveryAdapter,
    FirecrawlSearchDiscoveryAdapter,
    PerplexitySearchDiscoveryAdapter,
)
from pib.agents.research.models import ResearchSourceScope
from pib.application.attention import AttentionIntelligence
from pib.application.orchestration.service import ApplicationOrchestrator
from pib.application.research_history import ResearchHistory
from pib.application.services.briefs import BriefApplicationService
from pib.application.services.research import ResearchApplicationService
from pib.application.user_understanding import PrivacyReview
from pib.application.world import WorldKnowledge
from pib.bootstrap.durable_runtime import DurableApplication
from pib.bootstrap.personalization_budget import require_personalization_budget
from pib.bootstrap.research_execution import ResearchExecution, research_versions
from pib.core.errors import ErrorCategory, PortError
from pib.core.types import Contract
from pib.identity.models import Principal
from pib.memory.personalization import PersonalizationPort
from pib.memory.research_privacy import contains_research_secret_or_payment_data
from pib.model.ports import ModelPort
from pib.persistence.final_briefs import PublishedBrief
from pib.persistence.research_execution import ResearchProgram, utc_now
from pib.runtime.execution import RuntimeService
from pib.runtime.policy import fail, fingerprint
from pib.source_directory import configured_source_directory
from pib.tools.discovery import DiscoveryAdapter, DiscoveryCapability
from pib.tools.models import ToolPolicy, ToolRequest, ToolResponse
from pib.tools.research import DiscoveryRightsGrant, SourceRightsGrant


LIVE_PORTFOLIO_NAMES = frozenset(
    {"tavily", "parallel", "brave_web", "brave_news", "perplexity", "firecrawl"}
)
LIVE_PROVIDER_ENV = {
    "tavily": "TAVILY_API_KEY",
    "parallel": "PARALLEL_API_KEY",
    "brave_web": "BRAVE_API_KEY",
    "brave_news": "BRAVE_API_KEY",
    "perplexity": "PERPLEXITY_API_KEY",
    "firecrawl": "FIRECRAWL_API_KEY",
}


class LiveProviderPermission(Contract):
    """Operator-owned approval for one provider; not a grant from a model or user."""

    provider: Literal[
        "tavily", "parallel", "brave_web", "brave_news", "perplexity", "firecrawl"
    ]
    approval_ref: str = Field(min_length=1, max_length=512)
    rights: DiscoveryRightsGrant
    tariff_ref: str = Field(min_length=1, max_length=512)
    max_cost_usd: float = Field(gt=0, le=0.5, allow_inf_nan=False)
    cost_per_unit_usd: float | None = Field(
        default=None, gt=0, le=0.5, allow_inf_nan=False
    )


class ResearchConfiguration(Contract):
    program: ResearchProgram
    discovery_mode: Literal["EXA_METADATA", "LIVE_PORTFOLIO", "DISABLED"] = "EXA_METADATA"
    discovery_rights: DiscoveryRightsGrant | None = None
    live_provider_permissions: tuple[LiveProviderPermission, ...] = ()
    source_rights: tuple[SourceRightsGrant, ...] = Field(min_length=1, max_length=100)

    def discovery_admitted(self) -> bool:
        now = utc_now()
        grant = self.discovery_rights
        return (
            self.discovery_mode in {"EXA_METADATA", "LIVE_PORTFOLIO"}
            and grant is not None
            and self.program.expires_at <= grant.expires_at
            and self.program.expires_at <= grant.retention_until
            and grant.expires_at > now
            and grant.retention_until > now
            and grant.allow_query_submission
            and grant.allow_metadata_retention
            and grant.allow_metadata_display
            and grant.rights_ref == self.program.provider_rights_ref
        )

    def portfolio_valid(self) -> bool:
        if self.discovery_mode != "LIVE_PORTFOLIO":
            return not self.live_provider_permissions
        entries = self.live_provider_permissions
        if len(entries) != len(LIVE_PORTFOLIO_NAMES) or {
            item.provider for item in entries
        } != LIVE_PORTFOLIO_NAMES:
            return False
        now = utc_now()
        for item in entries:
            grant = item.rights
            if not (
                grant.expires_at >= self.program.expires_at
                and grant.retention_until >= self.program.expires_at
                and grant.expires_at > now
                and grant.retention_until > now
                and grant.allow_query_submission
                and grant.allow_metadata_retention
                and grant.allow_metadata_display
                and item.max_cost_usd <= self.program.limits.max_cost_usd
            ):
                return False
            if item.provider in {"brave_web", "brave_news", "perplexity", "firecrawl"}:
                if item.cost_per_unit_usd is None or item.cost_per_unit_usd > item.max_cost_usd:
                    return False
        return True

    def valid(self) -> bool:
        now = utc_now()
        return (
            self.portfolio_valid()
            and self.program.expires_at > now
            and (self.discovery_mode == "DISABLED" or self.discovery_admitted())
            and self.program.source_policy_ref
            == fingerprint([source.model_dump(mode="json") for source in self.source_rights])
            and any(
                source.expires_at > now
                and source.retention_until > now
                and source.allow_fetch
                and source.allow_retain
                and source.allow_display
                and source.attribution_notice
                and (source.license_url or source.acquisition_origin == "CONTROLLED_FIXTURE")
                for source in self.source_rights
            )
        )


def load_research_configuration(path: Path) -> ResearchConfiguration:
    if path.stat().st_size > 131072:
        raise ValueError("Research configuration exceeds the deployment bound")
    return ResearchConfiguration.model_validate_json(path.read_text(encoding="utf-8"))


class AuthorizedResearchTools:
    def __init__(
        self,
        provider: ResearchToolProvider,
        sessions: PostgresResearchSessions,
        configuration_path: Path,
        configuration: ResearchConfiguration,
    ) -> None:
        self.provider, self.sessions = provider, sessions
        self.path, self.configuration = configuration_path, configuration

    def ready(self) -> bool:
        try:
            current = load_research_configuration(self.path)
            return current == self.configuration and current.valid()
        except (OSError, ValueError):
            return False

    def discovery_catalog(self) -> tuple[DiscoveryCapability, ...]:
        if not self.ready() or not self.configuration.discovery_admitted():
            return ()
        allowed_rights = {self.configuration.program.provider_rights_ref}
        if self.configuration.discovery_mode == "LIVE_PORTFOLIO":
            allowed_rights.update(
                item.rights.rights_ref for item in self.configuration.live_provider_permissions
            )
        return tuple(
            c
            for c in self.provider.discovery_catalog()
            if c.rights_ref in allowed_rights
            and c.max_cost_usd <= self.configuration.program.limits.max_cost_usd
            and c.execution_kind == "LIVE_ADAPTER"
            and (
                self.configuration.discovery_mode == "LIVE_PORTFOLIO"
                or (c.tool_name == "research.search" and c.max_cost_usd <= 0.007)
            )
        )

    def policy(self, tool_name: str) -> ToolPolicy:
        if tool_name == "research.inspect":
            maximum = 0.0
        else:
            capability = next(
                (c for c in self.discovery_catalog() if c.tool_name == tool_name), None
            )
            if capability is None:
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "DISCOVERY_NOT_ADMITTED")
            maximum = capability.max_cost_usd
        return ToolPolicy(
            max_cost_usd=maximum,
            timeout_seconds=min(60, self.configuration.program.limits.operation_timeout_seconds),
        )

    def catalog(self) -> tuple[bool, tuple[ResearchSourceScope, ...]]:
        if not self.ready():
            return False, ()
        now = utc_now()
        scopes = tuple(
            ResearchSourceScope(
                scope_ref=source.rights_ref,
                url_prefix="https://" + source.host + source.path_prefix,
                entrypoints=("https://" + source.host + source.path_prefix,),
                rights_ref=source.rights_ref,
                license_ref=str(source.license_url or source.rights_ref),
                description="Exact original URL only."
                if source.path_exact
                else "Approved original-source path scope.",
            )
            for source in self.configuration.source_rights
            if source.expires_at > now
            and source.retention_until > now
            and source.allow_fetch
            and source.allow_retain
            and source.allow_display
            and source.attribution_notice
            and (source.license_url or source.acquisition_origin == "CONTROLLED_FIXTURE")
        )[:50]
        return bool(self.discovery_catalog()), scopes

    async def execute(self, request: ToolRequest) -> ToolResponse:
        if not self.ready():
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_RIGHTS_CONFIGURATION_REVOKED")
        if request.tool_name != "research.inspect":
            self.policy(request.tool_name)  # Recheck registration/credentials before dispatch.
        response = await self.provider.execute(request)
        if contains_research_secret_or_payment_data(response.model_dump(mode="json")):
            raise fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_TOOL_TECHNICAL_PRIVACY_DENIED")
        return response

    async def revalidate(self, request: ToolRequest, response: ToolResponse) -> None:
        if not self.ready():
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_RIGHTS_CONFIGURATION_REVOKED")
        if request.tool_name != "research.inspect":
            self.policy(request.tool_name)
        try:
            await self.provider.revalidate(request, response)
        except SourceDenied:
            raise fail(
                ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_SOURCE_RIGHTS_REVOKED"
            ) from None

    async def revalidate_evidence(self, principal: Principal, run_ref: str) -> None:
        if not self.ready():
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_RIGHTS_CONFIGURATION_REVOKED")
        await self.sessions.retained_record(principal, run_ref)
        permits = await self.sessions.permits(principal, run_ref)
        sources = await self.sessions.observations(principal, run_ref)
        try:
            for permit in permits:
                if permit.expires_at <= utc_now() or not permit.display_excerpt:
                    raise SourceDenied("Evidence display or retention denied")
                self.provider.check_source_lineage(
                    permit.source_lineage, permit.lineage_rights_refs
                )
            for source in sources:
                await self.provider.revalidate_observation(source)
        except SourceDenied:
            raise fail(
                ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_SOURCE_RIGHTS_REVOKED"
            ) from None

    async def revalidate_brief(self, brief: PublishedBrief) -> None:
        # Pure current grant checks. Never fetch new evidence or read a revoked run.
        if not self.ready() or brief.expires_at <= utc_now():
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "BRIEF_CONFIGURATION_UNAVAILABLE")
        if {p.observation_ref for p in brief.permits} != {
            source.observation_ref for source in brief.observations
        }:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "BRIEF_PERMITS_MISSING")
        try:
            for permit in brief.permits:
                if permit.expires_at <= utc_now() or not permit.display_excerpt:
                    raise SourceDenied("Brief source rights expired")
                self.provider.check_source_lineage(
                    permit.source_lineage, permit.lineage_rights_refs
                )
            for source in brief.observations:
                await self.provider.revalidate_observation(source)
        except SourceDenied:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "BRIEF_RIGHTS_REVOKED") from None


def compose_research(
    application: DurableApplication,
    *,
    personalization: PersonalizationPort | None = None,
    privacy: PrivacyReview | None = None,
    funded_model: ModelPort | None = None,
) -> ResearchApplicationService | None:
    specialization = getattr(application, "specialization", None)
    path_value = os.environ.get("PIB_RESEARCH_CONFIGURATION")
    if not path_value or os.environ.get("PIB_DEPLOYMENT_ENVIRONMENT") != "DEV":
        return None
    path = Path(path_value)
    try:
        configuration = load_research_configuration(path)
    except (OSError, ValueError):
        return None
    if not configuration.valid() or (
        configuration.discovery_admitted() and not os.environ.get("EXA_API_KEY")
    ):
        return None
    if configuration.discovery_mode == "LIVE_PORTFOLIO":
        if os.environ.get("PIB_LIVE_SEARCH_ENABLED") != "true":
            return None
        if any(not os.environ.get(key) for key in set(LIVE_PROVIDER_ENV.values())):
            return None
    if (
        application.repository.deployed_versions.model_provider
        != configuration.program.model_provider
        or application.repository.deployed_versions.model != configuration.program.model
    ):
        return None
    if funded_model is not None:
        if configuration.discovery_mode != "DISABLED":
            raise ValueError("Shared conversation funding requires zero paid source discovery")
        research_model: ModelPort = funded_model
    elif configuration.program.personalization_approval_ref:
        if configuration.discovery_mode != "DISABLED":
            raise ValueError("Personalized paid discovery requires shared aggregate accounting")
        research_model = require_personalization_budget(
            application.model,
            privacy,
            configuration.program.personalization_approval_ref,
            configuration.program.approved_budget_usd,
            configuration.program.input_token_price_usd,
            configuration.program.output_token_price_usd,
        )
    else:
        # Legacy research keeps its separately funded programme; never inherit
        # an old intent/presentation allowance or any Cluster 4 reserve.
        research_model = ScopedOpenAIModel(
            api_key=os.environ["OPENAI_API_KEY"],
            model=configuration.program.model,
            standard_pricing=True,
            disable_cache_writes=True,
        )
    sessions = PostgresResearchSessions(application.database)
    personal_state = PostgresPersonalResearch(application.database, personalization)
    sessions.private_context_check = personal_state.authorized_check

    def discovery() -> DiscoveryRightsGrant | None:
        try:
            current = load_research_configuration(path)
            return (
                current.discovery_rights
                if current == configuration and current.valid() and current.discovery_admitted()
                else None
            )
        except (OSError, ValueError):
            return None

    def sources() -> tuple[SourceRightsGrant, ...]:
        try:
            current = load_research_configuration(path)
            return current.source_rights if current == configuration and current.valid() else ()
        except (OSError, ValueError):
            return ()

    additional_discovery: list[DiscoveryAdapter] = []
    if configuration.discovery_mode == "LIVE_PORTFOLIO":
        constructors: dict[str, type[PortfolioSearchAdapter]] = {
            "tavily": TavilySearchAdapter,
            "parallel": ParallelSearchAdapter,
            "brave_web": BraveWebDiscoveryAdapter,
            "brave_news": BraveNewsDiscoveryAdapter,
            "perplexity": PerplexitySearchDiscoveryAdapter,
            "firecrawl": FirecrawlSearchDiscoveryAdapter,
        }

        def approved_grant(name: str) -> DiscoveryRightsGrant | None:
            try:
                current = load_research_configuration(path)
                if current != configuration or not current.valid():
                    return None
                return next(
                    (
                        item.rights
                        for item in current.live_provider_permissions
                        if item.provider == name
                    ),
                    None,
                )
            except (OSError, ValueError):
                return None

        for item in configuration.live_provider_permissions:
            additional_discovery.append(
                constructors[item.provider](
                    api_key=os.environ[LIVE_PROVIDER_ENV[item.provider]],
                    grant=lambda name=item.provider: approved_grant(name),
                    max_cost_usd=item.max_cost_usd,
                    tariff_ref=item.tariff_ref,
                    cost_per_unit_usd=item.cost_per_unit_usd,
                    transport=None,
                    allow_live_http=True,
                )
            )
    provider = create_research_tool_provider(
        api_key=os.environ.get("EXA_API_KEY") if configuration.discovery_admitted() else None,
        discovery_grant=discovery,
        source_grants=sources,
        additional_discovery=tuple(additional_discovery),
    )
    tools = AuthorizedResearchTools(provider, sessions, path, configuration)
    versions = research_versions(configuration.program)
    if specialization is not None:
        versions = specialization.versions(versions)
    operations = PostgresRuntimeRepository(application.database, versions)
    runtime = RuntimeService(
        repository=operations,
        execution=(
            execution := ResearchExecution(
                model=research_model,
                operations=operations,
                sessions=sessions,
                artifacts=sessions.artifacts,
                canonical=PostgresCanonicalIntentRepository(application.database),
                authorization=application.service.authorization,
                tools=tools,
                source_directory=configured_source_directory(),
                telemetry=application.telemetry,
                tracking=PostgresTrackingRepository(application.database),
                history=PostgresConversationHistory(application.database),
                personalization=personalization,
                personal_state=personal_state,
                privacy=privacy,
                specialization_catalog=specialization.catalog
                if specialization is not None
                else None,
                specialization_session=(
                    specialization.resolver(operations, application.service.authorization)
                    if specialization is not None
                    else None
                ),
            )
        ),
        authorization=application.service.authorization,
        telemetry=application.telemetry,
    )
    application.runtime.register_execution_service(versions.agent_definition, runtime)
    service = ResearchApplicationService(
        tracking=PostgresTrackingRepository(application.database),
        canonical=PostgresCanonicalIntentRepository(application.database),
        sessions=sessions,
        orchestrator=ApplicationOrchestrator(application.runtime, versions),
        authorization=application.service.authorization,
        rights=tools,
        program=configuration.program,
        versions=versions,
        briefs=BriefApplicationService(
            PostgresTrackingRepository(application.database),
            PostgresFinalBriefs(application.database),
            application.service.authorization,
            tools,
        ),
        final_briefs=PostgresFinalBriefs(application.database),
    )

    execution.research_history = ResearchHistory(service, sessions)
    if configuration.program.world_knowledge_approval_ref is not None:
        execution.world_knowledge = service.world_knowledge = WorldKnowledge(
            PostgresWorldRepository(application.database), application.service.authorization, tools
        )
    if service.briefs:
        service.briefs.world_knowledge = service.world_knowledge
    if configuration.program.attention_approval_ref is not None:
        execution.attention = service.attention = AttentionIntelligence(
            PostgresAttentionRepository(application.database),
            application.service.authorization,
            tools,
            personalization=personalization,
            world=service.world_knowledge,
            history=execution.research_history,
        )
        if service.briefs:
            service.briefs.attention = service.attention
    return service


async def install_program(database: Database, configuration: ResearchConfiguration) -> None:
    """Operator/migrator-only explicit admission; no user API or automatic approval."""
    if not configuration.valid():
        raise ValueError("Current source/provider permission and tariff references required")
    program = configuration.program
    body = program.model_dump(mode="json")
    digest = fingerprint(body)
    async with database.transaction() as cx:
        prior = await (
            await cx.execute(
                "SELECT fingerprint FROM pii.research_programs WHERE program_ref=%s FOR UPDATE",
                (program.program_ref,),
            )
        ).fetchone()
        if prior:
            if prior["fingerprint"] != digest:
                raise ValueError("An approved programme cannot be silently replaced or replenished")
            return
        await cx.execute(
            "INSERT INTO pii.research_programs(program_ref,fingerprint,body) VALUES(%s,%s,%s)",
            (program.program_ref, digest, Jsonb(body)),
        )


async def release_uat(
    database: Database, configuration: ResearchConfiguration, approval_ref: str
) -> None:
    """Explicit operator phase release; cannot increase the programme's total."""
    if not approval_ref.strip() or len(approval_ref) > 512:
        raise ValueError("An explicit UAT release reference is required")
    await install_program(database, configuration)
    async with database.transaction() as cx:
        await cx.execute(
            "SELECT 1 FROM pii.research_programs WHERE program_ref=%s FOR UPDATE",
            (configuration.program.program_ref,),
        )
        await cx.execute(
            "INSERT INTO pii.research_uat_releases(program_ref,approval_ref) "
            "VALUES(%s,%s) ON CONFLICT DO NOTHING",
            (configuration.program.program_ref, approval_ref),
        )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Install an explicitly approved research envelope."
    )
    parser.add_argument("configuration", type=Path)
    parser.add_argument("--release-uat", metavar="APPROVAL_REF")
    args = parser.parse_args()
    try:
        with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
            configuration = load_research_configuration(args.configuration)
            database = Database(os.environ["PIB_POSTGRES_DSN"])
            runner.run(
                release_uat(database, configuration, args.release_uat)
                if args.release_uat
                else install_program(database, configuration)
            )
        print("Approved research programme installed; no external operation dispatched.")
    except (ValueError, OSError, KeyError, PortError):
        raise SystemExit(
            "Research programme admission failed; no approval or budget was inferred."
        ) from None


if __name__ == "__main__":
    main()


def validate_research_token_plan(program: ResearchProgram) -> int:
    """Check a tariff-accounted plan can reserve any operation within its USD envelope.

    Call before installing a plan that intends cost, rather than a smaller token cap,
    to be its funding boundary. This never changes limits or releases reservations.
    Assumes usage is charged at the programme's undiscounted input/output tariffs.
    """
    rates = [
        Decimal(str(program.input_token_price_usd)),
        Decimal(str(program.output_token_price_usd)),
    ]
    budget = min(
        Decimal(str(program.limits.max_cost_usd)),
        Decimal(str(program.approved_budget_usd)) - Decimal(str(program.uat_reserve_usd)),
    )
    bound = int((budget / min(rates)).to_integral_value(rounding=ROUND_CEILING))
    if program.limits.max_total_tokens < bound:
        raise ValueError("research token envelope cannot cover its conservative monetary plan")
    return bound
