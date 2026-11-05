"""Trusted local research composition; unapproved or missing config stays disabled."""

import argparse
import asyncio
import os
from contextvars import ContextVar
from decimal import ROUND_CEILING, Decimal
from pathlib import Path
from typing import Literal

from psycopg.types.json import Jsonb
from pydantic import Field, JsonValue, ValidationError, field_validator

from pib.adapters.model.provider_control import DatabaseControlledModel
from pib.adapters.postgres.attention import PostgresAttentionRepository
from pib.adapters.postgres.canonical_intents import PostgresCanonicalIntentRepository
from pib.adapters.postgres.capabilities import PostgresCapabilities
from pib.adapters.postgres.database import Database
from pib.adapters.postgres.final_briefs import PostgresFinalBriefs
from pib.adapters.postgres.operator_controls import PostgresOperatorProviderControls
from pib.adapters.postgres.personal_research import PostgresPersonalResearch
from pib.adapters.postgres.research_content import (
    STORAGE_DENIED,
    PostgresResearchRuntimeRepository,
    SourceDependency,
)
from pib.adapters.postgres.research_execution import PostgresResearchSessions
from pib.adapters.postgres.tracking import PostgresTrackingRepository
from pib.adapters.postgres.workbench import PostgresConversationHistory
from pib.adapters.postgres.world import PostgresWorldRepository
from pib.adapters.research_tools.credentials import ResolvingDiscoveryAdapter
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
from pib.adapters.secrets.configuration import configured_secret_store
from pib.agents.research.models import ResearchSourceScope
from pib.application.attention import AttentionIntelligence
from pib.application.orchestration.service import ApplicationOrchestrator
from pib.application.provider_credentials import SecretStore, SecretUnavailable
from pib.application.research_history import ResearchHistory
from pib.application.services.briefs import BriefApplicationService
from pib.application.services.research import ResearchApplicationService
from pib.application.user_understanding import PrivacyReview
from pib.application.world import WorldKnowledge
from pib.bootstrap.durable_runtime import DurableApplication
from pib.bootstrap.execution_trace import execution_trace_service
from pib.bootstrap.personalization_budget import require_personalization_budget
from pib.bootstrap.research_execution import (
    ResearchExecution,
    research_capability_snapshot,
    research_versions,
)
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
from pib.tools.provider_authority import ProviderDiscoveryAuthority
from pib.tools.research import DiscoveryRightsGrant, SourceRightsGrant


class ResearchConfiguration(Contract):
    program: ResearchProgram
    discovery_mode: Literal["EXA_METADATA", "DISABLED"] = "EXA_METADATA"
    discovery_rights: DiscoveryRightsGrant | None = None
    source_rights: tuple[SourceRightsGrant, ...] = Field(default=(), max_length=100)
    provider_discovery_authority: dict[str, JsonValue] = Field(
        default_factory=dict,
        max_length=5,
        exclude_if=lambda v: not v,
    )

    @field_validator("discovery_rights", mode="before")
    @classmethod
    def isolate_invalid_exa_authority(cls, value: object) -> DiscoveryRightsGrant | None:
        if value is None:
            return None
        try:
            return DiscoveryRightsGrant.model_validate(value)
        except ValidationError:
            return None  # Original file retained; malformed Exa authority grants nothing.

    def same_core(self, other: "ResearchConfiguration") -> bool:
        excluded = {"provider_discovery_authority", "discovery_rights", "discovery_mode"}
        return self.model_dump(exclude=excluded) == other.model_dump(exclude=excluded)

    def provider_authority(self, provider: str) -> ProviderDiscoveryAuthority | None:
        if provider not in {"tavily", "parallel", "brave", "perplexity", "firecrawl"}:
            return None
        try:
            authority = ProviderDiscoveryAuthority.model_validate(
                self.provider_discovery_authority.get(provider),
            )
        except ValidationError:
            return None
        grant = authority.rights
        now = utc_now()
        if (
            grant.expires_at <= now
            or grant.retention_until <= now
            or grant.expires_at < self.program.expires_at
            or grant.retention_until < self.program.expires_at
            or not grant.allow_query_submission
            or not grant.allow_metadata_retention
            or not grant.allow_metadata_display
            or authority.max_cost_usd > self.program.limits.max_cost_usd
            or (
                provider in {"brave", "perplexity", "firecrawl"}
                and authority.cost_per_unit_usd is None
            )
            or (provider != "perplexity" and authority.fast_tariff_ref is not None)
        ):
            return None
        return authority

    def discovery_admitted(self) -> bool:
        now = utc_now()
        grant = self.discovery_rights
        return (
            self.discovery_mode == "EXA_METADATA"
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

    def valid(self) -> bool:
        now = utc_now()
        return self.program.expires_at > now and self.program.source_policy_ref == fingerprint(
            [source.model_dump(mode="json") for source in self.source_rights]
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
        controls: PostgresOperatorProviderControls | None = None,
        secret_store: SecretStore | None = None,
    ) -> None:
        self.controls = controls
        self.secret_store = secret_store
        self.provider, self.sessions = provider, sessions
        self.path, self.configuration = configuration_path, configuration
        self._eligible: ContextVar[frozenset[str]] = ContextVar(
            "admin_search_eligibility",
            default=frozenset(),
        )

    async def refresh(self) -> None:
        if self.controls is not None:
            eligible = set()
            for row in await self.controls.eligible():
                try:
                    if (
                        self.secret_store is None
                        or (await self.secret_store.status(row["provider"])).configured
                    ):
                        eligible.add(row["provider"])
                except SecretUnavailable:
                    pass
            self._eligible.set(frozenset(eligible))

    def ready(self) -> bool:
        try:
            current = load_research_configuration(self.path)
            return self.configuration.same_core(current) and current.valid()
        except (OSError, ValueError):
            return False

    def discovery_catalog(self) -> tuple[DiscoveryCapability, ...]:
        if not self.ready() or self.provider is None:
            return ()
        return tuple(
            c
            for c in self.provider.discovery_catalog()
            if c.execution_kind == "LIVE_ADAPTER"
            and (self.controls is None or c.provider_ref in self._eligible.get())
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

    def check_stored_source(self, permit: SourceDependency) -> None:
        if not self.ready():
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, STORAGE_DENIED)
        try:
            self.provider.check_source_lineage(
                tuple(str(url) for url in permit.source_lineage),
                permit.lineage_rights_refs,
                display=permit.display_excerpt,
                permissions=permit.operation_permissions,
            )
        except SourceDenied:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, STORAGE_DENIED) from None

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
            and source.attribution_notice
            and (source.license_url or source.acquisition_origin == "CONTROLLED_FIXTURE")
        )[:50]
        return bool(self.discovery_catalog()), scopes

    async def execute(self, request: ToolRequest) -> ToolResponse:
        if not self.ready():
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_RIGHTS_CONFIGURATION_REVOKED")
        if request.tool_name != "research.inspect":
            await self.refresh()
            self.policy(request.tool_name)
            if self.controls is not None:
                capability = next(
                    c for c in self.discovery_catalog() if c.tool_name == request.tool_name
                )
                await self.controls.require_enabled(capability.provider_ref)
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
        # This reuses the SQL storage fence plus pure current lineage checks;
        # it does not refetch sources or create evidence for failed menus.
        await self.sessions.inspection_metadata(principal, run_ref)
        permits = await self.sessions.permits(principal, run_ref)
        sources = await self.sessions.observations(principal, run_ref)
        try:
            for permit in permits:
                if permit.expires_at <= utc_now():
                    raise SourceDenied("Evidence display or retention denied")
                self.provider.check_source_lineage(
                    permit.source_lineage,
                    permit.lineage_rights_refs,
                    display=permit.display_excerpt,
                    permissions=permit.operation_permissions,
                )
            for source in sources:
                await self.provider.revalidate_observation(
                    source,
                    display=next(
                        p.display_excerpt
                        for p in permits
                        if p.observation_ref == source.observation_ref
                    ),
                    permissions=next(
                        p.operation_permissions
                        for p in permits
                        if p.observation_ref == source.observation_ref
                    ),
                )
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
                if permit.expires_at <= utc_now():
                    raise SourceDenied("Brief source rights expired")
                self.provider.check_source_lineage(
                    permit.source_lineage,
                    permit.lineage_rights_refs,
                    display=permit.display_excerpt,
                    permissions=permit.operation_permissions,
                )
            for source in brief.observations:
                await self.provider.revalidate_observation(
                    source,
                    display=next(
                        p.display_excerpt
                        for p in brief.permits
                        if p.observation_ref == source.observation_ref
                    ),
                    permissions=next(
                        p.operation_permissions
                        for p in brief.permits
                        if p.observation_ref == source.observation_ref
                    ),
                )
        except SourceDenied:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "BRIEF_RIGHTS_REVOKED") from None


def compose_research(
    application: DurableApplication,
    *,
    personalization: PersonalizationPort | None = None,
    privacy: PrivacyReview | None = None,
    funded_model: ModelPort | None = None,
) -> ResearchApplicationService | None:
    from pib.bootstrap.private_cloud import (
        private_cloud_live,
        require_private_composition,
        validate_campaign,
    )

    if os.environ.get("PIB_DEV_LAUNCHER") == "1" and (
        os.environ.get("PIB_DEV_PROVIDERS") != "live"
        or (os.environ.get("PIB_DEV_AUTH") != "platform" and not private_cloud_live())
    ):
        return None
    if private_cloud_live():
        require_private_composition(funded_model)
        require_private_composition(application.model, application.service.authorization)
    specialization = getattr(application, "specialization", None)
    path_value = os.environ.get("PIB_RESEARCH_CONFIGURATION")
    if not path_value or os.environ.get("PIB_DEPLOYMENT_ENVIRONMENT") != "DEV":
        return None
    path = Path(path_value)
    try:
        configuration = load_research_configuration(path)
    except (OSError, ValueError):
        return None
    if not configuration.valid():
        return None
    if (
        application.repository.deployed_versions.model_provider
        != configuration.program.model_provider
        or application.repository.deployed_versions.model != configuration.program.model
    ):
        return None
    if funded_model is not None:
        if configuration.discovery_mode != "DISABLED":
            if not private_cloud_live():
                raise ValueError("Shared conversation funding requires zero paid source discovery")
            validate_campaign()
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
        research_model = DatabaseControlledModel(
            PostgresOperatorProviderControls(application.database),
            expected_model=configuration.program.model,
            expected_provider=configuration.program.model_provider,
            standard_pricing=True,
            disable_cache_writes=True,
            timeout_seconds=configuration.program.limits.operation_timeout_seconds,
        )
    sessions = PostgresResearchSessions(application.database)
    personal_state = PostgresPersonalResearch(application.database, personalization)
    sessions.private_context_check = personal_state.authorized_check

    def discovery() -> DiscoveryRightsGrant | None:
        try:
            current = load_research_configuration(path)
            return (
                current.discovery_rights
                if configuration.same_core(current)
                and current.valid()
                and current.discovery_admitted()
                and current.discovery_rights == configuration.discovery_rights
                and current.discovery_mode == configuration.discovery_mode
                else None
            )
        except (OSError, ValueError):
            return None

    def sources() -> tuple[SourceRightsGrant, ...]:
        try:
            current = load_research_configuration(path)
            return (
                current.source_rights
                if configuration.same_core(current) and current.valid()
                else ()
            )
        except (OSError, ValueError):
            return ()

    constructors: dict[str, tuple[type[PortfolioSearchAdapter], ...]] = {
        "tavily": (TavilySearchAdapter,),
        "parallel": (ParallelSearchAdapter,),
        "brave": (BraveWebDiscoveryAdapter, BraveNewsDiscoveryAdapter),
        "perplexity": (PerplexitySearchDiscoveryAdapter,),
        "firecrawl": (FirecrawlSearchDiscoveryAdapter,),
    }
    additional: list[DiscoveryAdapter] = []
    store = configured_secret_store()
    dynamic_credentials = os.environ.get("PIB_SECRET_BACKEND", "environment") == "encrypted_file"
    controls = PostgresOperatorProviderControls(application.database)

    def current_authority(name: str) -> ProviderDiscoveryAuthority | None:
        try:
            current = load_research_configuration(path)
            expected = configuration.provider_authority(name)
            actual = current.provider_authority(name)
            return (
                actual
                if (
                    expected is not None
                    and expected == actual
                    and configuration.same_core(current)
                    and current.valid()
                )
                else None
            )
        except (OSError, ValueError):
            return None

    configured_authority = getattr(configuration, "provider_discovery_authority", {})
    for name, classes in constructors.items() if configured_authority else ():
        authority = configuration.provider_authority(name)
        key = (
            "resolved-per-attempt"
            if dynamic_credentials
            else os.environ.get(name.upper() + "_API_KEY")
        )
        if authority is None or not key:
            continue
        # Existing shared conversation funding explicitly excludes paid source
        # discovery. Never bypass that bound for a newly wired provider.
        if funded_model is not None or configuration.program.personalization_approval_ref:
            continue

        def rights(provider_name: str = name) -> DiscoveryRightsGrant | None:
            item = current_authority(provider_name)
            return item.rights if item is not None else None

        def live(provider_name: str = name) -> bool:
            return current_authority(provider_name) is not None

        for constructor in classes:
            item: PortfolioSearchAdapter
            if constructor is PerplexitySearchDiscoveryAdapter:
                item = PerplexitySearchDiscoveryAdapter(
                    key,
                    rights,
                    max_cost_usd=authority.max_cost_usd,
                    tariff_ref=authority.tariff_ref,
                    cost_per_unit_usd=authority.cost_per_unit_usd,
                    fast_tariff_ref=authority.fast_tariff_ref,
                    fast_cost_per_unit_usd=authority.fast_cost_per_unit_usd,
                    live_authorization=live,
                )
            else:
                item = constructor(
                    key,
                    rights,
                    max_cost_usd=authority.max_cost_usd,
                    tariff_ref=authority.tariff_ref,
                    cost_per_unit_usd=authority.cost_per_unit_usd,
                    live_authorization=live,
                )
            if item.capability() is not None:
                additional.append(
                    ResolvingDiscoveryAdapter(item, name, store, controls)
                    if dynamic_credentials
                    else item
                )
    provider = create_research_tool_provider(
        api_key=("resolved-per-attempt" if dynamic_credentials else os.environ.get("EXA_API_KEY"))
        if configuration.discovery_admitted()
        else None,
        discovery_grant=discovery,
        source_grants=sources,
        capabilities=PostgresCapabilities(application.database),
        retention_until=lambda: configuration.program.expires_at,
        additional_discovery=tuple(additional),
        proxy_url=(os.environ.get("HTTPS_PROXY") or os.environ.get("HTTP_PROXY"))
        if private_cloud_live()
        else None,
        ca_bundle=os.environ.get("PIB_PRIVATE_CLOUD_CA_BUNDLE") if private_cloud_live() else None,
    )
    if dynamic_credentials:
        provider.discovery["research.search"] = ResolvingDiscoveryAdapter(
            provider.search, "exa", store, controls
        )
    tools = AuthorizedResearchTools(
        provider,
        sessions,
        path,
        configuration,
        controls=controls,
        secret_store=store if dynamic_credentials else None,
    )
    versions = research_versions(configuration.program)
    if configured_authority:
        versions = versions.model_copy(
            update={
                "capability_versions": {
                    **versions.capability_versions,
                    "provider-discovery-authority": fingerprint(
                        configuration.provider_discovery_authority
                    ),
                }
            }
        )
    if specialization is not None:
        versions = specialization.versions(versions)
    sessions.source_storage_check = tools.check_stored_source
    operations = PostgresResearchRuntimeRepository(application.database, versions)
    operations.source_check = tools.check_stored_source
    runtime = RuntimeService(
        trace_service=execution_trace_service(application.database),
        repository=operations,
        execution=(
            execution := ResearchExecution(
                model=research_model,
                capabilities=PostgresCapabilities(application.database),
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
        capabilities=PostgresCapabilities(application.database),
        versions=versions,
        research_capabilities=research_capability_snapshot(),
        briefs=BriefApplicationService(
            PostgresTrackingRepository(application.database),
            PostgresFinalBriefs(application.database),
            application.service.authorization,
            tools,
        ),
        final_briefs=PostgresFinalBriefs(application.database),
    )

    execution.research_history = ResearchHistory(service, sessions)
    execution.world_knowledge = service.world_knowledge = WorldKnowledge(
        PostgresWorldRepository(application.database),
        application.service.authorization,
        tools,
        capabilities=PostgresCapabilities(application.database),
    )
    if service.briefs:
        service.briefs.world_knowledge = service.world_knowledge
    execution.attention = service.attention = AttentionIntelligence(
        PostgresAttentionRepository(application.database),
        application.service.authorization,
        tools,
        personalization=(
            personalization
            if funded_model is not None or configuration.program.personalization_approval_ref
            else None
        ),
        world=service.world_knowledge,
        history=execution.research_history,
        capabilities=PostgresCapabilities(application.database),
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
