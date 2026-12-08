"""Trusted local research composition; unapproved or missing config stays disabled."""

import argparse
import asyncio
import os
from contextvars import ContextVar
from datetime import datetime
from decimal import ROUND_CEILING, Decimal
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from psycopg.types.json import Jsonb
from pydantic import (
    AwareDatetime,
    Field,
    JsonValue,
    ValidationError,
    field_validator,
    model_validator,
)

from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget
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
from pib.adapters.postgres.runtime import Connection
from pib.adapters.postgres.source_policy import PostgresSourcePolicies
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
from pib.adapters.source_policy_witness import FileSourcePolicyWitness
from pib.agents.research.inspection_retry import (
    INSPECTION_RETRY,
    INSPECTION_RETRY_VERSION,
    inspection_retry_requested,
)
from pib.agents.research.models import ResearchSourceScope
from pib.application.attention import AttentionIntelligence
from pib.application.capabilities import CapabilitySettings
from pib.application.orchestration.service import ApplicationOrchestrator
from pib.application.provider_credentials import SecretStore, SecretUnavailable
from pib.application.research_capabilities import component_versions
from pib.application.research_history import ResearchHistory
from pib.application.services.briefs import BriefApplicationService
from pib.application.services.research import ResearchApplicationService
from pib.application.source_policy import SourcePolicyAccess, SourcePolicyService
from pib.application.user_understanding import PrivacyReview
from pib.application.world import WorldKnowledge
from pib.bootstrap.demo_snapshots import academic_snapshot_environment
from pib.bootstrap.durable_runtime import DurableApplication
from pib.bootstrap.execution_trace import execution_trace_service
from pib.bootstrap.model_selection import selected_versions, uses_demo_model_selection
from pib.bootstrap.personalization_budget import require_personalization_budget
from pib.bootstrap.research_execution import (
    ResearchExecution,
    research_capability_snapshot,
    research_versions,
)
from pib.core.brief_quotation import (
    QUOTATION_DELIVERY_CAPABILITY,
    QUOTATION_DELIVERY_VERSION,
    QUOTATION_POLICY,
)
from pib.core.errors import ErrorCategory, PortError
from pib.core.final_brief import INCREMENTAL_WRITING_VERSION
from pib.core.snapshots import SNAPSHOT_HOST
from pib.core.types import Contract, VersionEnvelope
from pib.identity.models import Principal
from pib.memory.personalization import PersonalizationPort
from pib.memory.research_privacy import contains_research_secret_or_payment_data
from pib.model.ports import ModelPort
from pib.persistence.final_briefs import PublishedBrief
from pib.persistence.research_execution import (
    ACADEMIC_DEMO_CORRECTION_PROFILE,
    ResearchLaunch,
    ResearchProgram,
    ResearchTokenCapacity,
    SourcePermit,
    utc_now,
)
from pib.runtime.execution import RuntimeService
from pib.runtime.models import ResourceLimits
from pib.runtime.policy import fail, fingerprint
from pib.source_directory import configured_source_directory
from pib.tools.access_challenge import (
    ACCESS_CHALLENGE,
    ACCESS_CHALLENGE_VERSION,
    access_challenge_requested,
)
from pib.tools.discovery import DiscoveryAdapter, DiscoveryCapability
from pib.tools.host_denials import (
    INSPECTION_HOST_DENIALS,
    INSPECTION_HOST_DENIALS_VERSION,
    inspection_host_denials_requested,
)
from pib.tools.inspection_find import (
    INSPECTION_FIND,
    INSPECTION_FIND_VERSION,
    inspection_find_requested,
)
from pib.tools.models import ToolPolicy, ToolRequest, ToolResponse
from pib.tools.provider_authority import ProviderDiscoveryAuthority
from pib.tools.query_refusal import (
    QUERY_REFUSAL,
    QUERY_REFUSAL_VERSION,
    query_refusal_requested,
)
from pib.tools.research import DiscoveryRightsGrant, SourceRightsGrant
from pib.tools.source_policy import (
    PolicyUnavailable,
    SourceAccessObservation,
    SourcePolicy,
    SourcePolicyAuthority,
)


class DevRecoveryAdmission(Contract):
    """Operator-configured DEV programme opt-in; never accepts a user API flag."""

    version: Literal[
        "dev-recovery-admission-v0.1", "dev-recovery-admission-v0.2", "dev-recovery-admission-v0.3"
    ] = "dev-recovery-admission-v0.1"
    approval_ref: str = Field(min_length=1, max_length=512)
    program_ref: str = Field(min_length=1, max_length=128)
    program_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")
    expires_at: AwareDatetime
    owners: tuple[Principal, ...] = Field(min_length=1, max_length=5)

    def permits(self, principal: Principal) -> bool:
        return self.expires_at > utc_now() and principal in self.owners


class SharedDiscoveryAdmission(Contract):
    """Explicit supplement to an immutable programme, within its original allowance."""

    version: Literal["shared-discovery-admission-v0.1"] = "shared-discovery-admission-v0.1"
    approval_ref: str = Field(min_length=1, max_length=512)
    program_ref: str = Field(min_length=1, max_length=128)
    program_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")
    allowance_ref: str = Field(min_length=1, max_length=512)
    rights_ref: str = Field(min_length=1, max_length=512)


class ResearchConfiguration(Contract):
    quotation_policy: Literal["brief-quotation-india-demo-v0.1"] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    shared_discovery: SharedDiscoveryAdmission | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    dev_recovery: DevRecoveryAdmission | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    source_policy: SourcePolicyAuthority | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    program: ResearchProgram
    token_capacity: ResearchTokenCapacity | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    discovery_mode: Literal["EXA_METADATA", "DISABLED"] = "EXA_METADATA"
    discovery_rights: DiscoveryRightsGrant | None = None
    source_rights: tuple[SourceRightsGrant, ...] = Field(default=(), max_length=100)
    provider_discovery_authority: dict[str, JsonValue] = Field(
        default_factory=dict,
        max_length=5,
        exclude_if=lambda v: not v,
    )

    @property
    def academic_correction(self) -> bool:
        return (
            self.token_capacity is not None
            and self.token_capacity.version == ACADEMIC_DEMO_CORRECTION_PROFILE
        )

    @property
    def effective_limits(self) -> ResourceLimits:
        return (
            self.token_capacity.limits_for(self.program)
            if self.token_capacity
            else self.program.limits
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

    @model_validator(mode="after")
    def capacity_binding(self) -> "ResearchConfiguration":
        if self.shared_discovery is not None and (
            self.shared_discovery.program_ref != self.program.program_ref
            or self.shared_discovery.program_fingerprint
            != fingerprint(self.program.model_dump(mode="json"))
            or self.shared_discovery.allowance_ref != self.program.approval_ref
            or self.program.personalization_approval_ref != self.program.approval_ref
            or self.program.stage != "DEVELOPMENT"
        ):
            raise ValueError(
                "Shared discovery must bind the unchanged Development programme/allowance"
            )
        if self.dev_recovery is not None and (
            self.dev_recovery.program_ref != self.program.program_ref
            or self.dev_recovery.program_fingerprint
            != fingerprint(self.program.model_dump(mode="json"))
            or self.dev_recovery.expires_at > self.program.expires_at
            or self.program.limits.output_capacity_policy is None
            or (
                self.dev_recovery.version == "dev-recovery-admission-v0.3"
                and self.program.limits.max_attempts != 1
            )
            or any(
                profile.max_output_tokens > self.program.limits.max_output_tokens
                for name in type(self.program.limits.output_capacity_policy).model_fields
                if name != "version"
                for profile in (self.program.limits.output_capacity_policy.profile(name),)
            )
            or self.program.stage != "DEVELOPMENT"
        ):
            raise ValueError("DEV recovery requires the exact finite development programme")
        if self.token_capacity is not None:
            self.token_capacity.limits_for(self.program)
        if self.academic_correction and (
            self.dev_recovery is not None
            or self.source_policy is None
            or self.program.approval_ref != f"academic-demo-v1:{self.source_policy.installation_id}"
        ):
            raise ValueError("Demo correction requires the installation's source authority")
        if self.source_policy is not None and (
            self.source_policy.programme_ref != self.program.program_ref
            or self.source_policy.programme_fingerprint
            != fingerprint(self.program.model_dump(mode="json"))
            or self.source_policy.baseline_digest != self.program.source_policy_ref
        ):
            raise ValueError("Source policy must bind the unchanged original programme")
        return self

    def same_core(
        self, other: "ResearchConfiguration", *, independent_source_policy: bool = False
    ) -> bool:
        excluded = {
            "provider_discovery_authority",
            "discovery_rights",
            "discovery_mode",
            "shared_discovery",
        }
        if independent_source_policy:
            excluded.add("source_policy")  # Optional pin is not the independent authority.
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
            and grant.rights_ref
            == (
                self.shared_discovery.rights_ref
                if self.shared_discovery
                else self.program.provider_rights_ref
            )
        )

    def valid(self) -> bool:
        now = utc_now()
        return (
            self.program.expires_at > now
            and (self.token_capacity is None or self.token_capacity.expires_at > now)
            and self.program.source_policy_ref
            == fingerprint([source.model_dump(mode="json") for source in self.source_rights])
        )


def load_research_configuration(path: Path) -> ResearchConfiguration:
    if path.stat().st_size > 131072:
        raise ValueError("Research configuration exceeds the deployment bound")
    return ResearchConfiguration.model_validate_json(path.read_text(encoding="utf-8"))


def configured_research_capabilities(configuration: ResearchConfiguration) -> dict[str, JsonValue]:
    snapshot = research_capability_snapshot(
        inspection_denial_guard=True, selected_writing_version=INCREMENTAL_WRITING_VERSION
    )
    if configuration.quotation_policy is not None:
        if not local_quotation_scope():
            raise ValueError("quotation exception requires the localhost Academic Demo")
        versions = snapshot["versions"]
        assert isinstance(versions, dict)
        versions["brief-selected-writing"] = "v0.2"
        versions[QUOTATION_DELIVERY_CAPABILITY] = QUOTATION_DELIVERY_VERSION
    if configuration.academic_correction:
        if not academic_snapshot_environment():
            raise ValueError("Research correction profile requires the localhost Academic Demo")
        versions = snapshot["versions"]
        assert isinstance(versions, dict)
        versions["research-sequence-feasibility"] = "v0.1"
        versions["research-correction-privacy"] = "v0.1"
    if configuration.dev_recovery is not None:
        if os.environ.get("PIB_DEPLOYMENT_ENVIRONMENT") != "DEV":
            raise ValueError("DEV recovery admission requires explicit DEV environment")
        optional = snapshot["versions"]
        assert isinstance(optional, dict)
        optional.update(
            {
                "research-review-remedy": "v0.1",
                "research-sequence-feasibility": "v0.1",
                "research-review-acquisition": "v0.1",
            }
        )
        if configuration.dev_recovery.version in {
            "dev-recovery-admission-v0.2",
            "dev-recovery-admission-v0.3",
        }:
            optional.update(
                {
                    "research-evidence-gap-recovery": "v0.3",
                    "research-locator-judgment": "v0.1",
                }
            )
        if configuration.dev_recovery.version == "dev-recovery-admission-v0.3":
            optional["research-correction-privacy"] = "v0.1"
    if inspection_retry_requested():
        # Opt-in: only where ordinary gap recovery cannot use the recovery quota.
        if not configuration.academic_correction or configuration.dev_recovery is not None:
            raise ValueError(
                "Inspection retry allowance requires the Academic Demo correction profile "
                "without DEV recovery admission"
            )
        versions = snapshot["versions"]
        assert isinstance(versions, dict)
        versions[INSPECTION_RETRY] = INSPECTION_RETRY_VERSION
    if access_challenge_requested():
        # Opt-in, localhost Academic Demo only until measured.
        if not academic_snapshot_environment():
            raise ValueError("Access-challenge recognition requires the localhost Academic Demo")
        versions = snapshot["versions"]
        assert isinstance(versions, dict)
        versions[ACCESS_CHALLENGE] = ACCESS_CHALLENGE_VERSION
    if inspection_find_requested():
        # Opt-in, localhost Academic Demo only until measured.
        if not academic_snapshot_environment():
            raise ValueError("Inspection find requires the localhost Academic Demo")
        versions = snapshot["versions"]
        assert isinstance(versions, dict)
        versions[INSPECTION_FIND] = INSPECTION_FIND_VERSION
    if inspection_host_denials_requested():
        # Opt-in, localhost Academic Demo only until measured.
        if not academic_snapshot_environment():
            raise ValueError("Inspection host denials require the localhost Academic Demo")
        versions = snapshot["versions"]
        assert isinstance(versions, dict)
        versions[INSPECTION_HOST_DENIALS] = INSPECTION_HOST_DENIALS_VERSION
    if query_refusal_requested():
        # Opt-in, localhost Academic Demo only until measured.
        if not academic_snapshot_environment():
            raise ValueError("Search query refusal requires the localhost Academic Demo")
        versions = snapshot["versions"]
        assert isinstance(versions, dict)
        versions[QUERY_REFUSAL] = QUERY_REFUSAL_VERSION
    return snapshot


def local_quotation_scope() -> bool:
    return (
        os.environ.get("PIB_DEV_LAUNCHER") == "1"
        and os.environ.get("PIB_ACADEMIC_DEMO") == "1"
        and os.environ.get("PIB_DEV_AUTH") == "simulated_email"
        and os.environ.get("PIB_DEPLOYMENT_ENVIRONMENT") == "DEV"
        and not os.environ.get("PIB_CLOUD_WORKLOAD")
        and not os.environ.get("PIB_CLOUD_LIVE")
    )


def source_policy_control(
    configuration: ResearchConfiguration,
    *,
    directory: Path | None = None,
    required: bool = False,
) -> FileSourcePolicyWitness | None:
    """Resolve the independent catalogue before interpreting configuration as legacy."""
    expected = getattr(configuration, "source_policy", None)
    selected = directory
    if selected is None and os.environ.get("PIB_SOURCE_POLICY_WITNESS"):
        selected = Path(os.environ["PIB_SOURCE_POLICY_WITNESS"])
    if selected is None:
        if (
            required
            or expected is not None
            or os.environ.get("PIB_CLOUD_LIVE") == "1"
            or os.environ.get("PIB_DEV_PROVIDERS") == "live"
        ):
            raise PolicyUnavailable(
                "Independent source-policy disposition required for live execution"
            )
        return None  # Controlled legacy fixtures; real execution requires a witnessed disposition.
    control = FileSourcePolicyWitness.discover(selected, expected)
    authority = control.authority
    if (
        authority.programme_ref != configuration.program.program_ref
        or authority.programme_fingerprint
        != fingerprint(configuration.program.model_dump(mode="json"))
        or authority.baseline_digest != configuration.program.source_policy_ref
        or (
            os.environ.get("PIB_DEV_INSTALLATION_ID")
            and authority.installation_id != os.environ["PIB_DEV_INSTALLATION_ID"]
        )
    ):
        raise PolicyUnavailable("Independent source authority differs from installation/programme")
    return control


class AuthorizedResearchTools:
    def __init__(
        self,
        provider: ResearchToolProvider,
        sessions: PostgresResearchSessions,
        configuration_path: Path,
        configuration: ResearchConfiguration,
        controls: PostgresOperatorProviderControls | None = None,
        secret_store: SecretStore | None = None,
        source_policy: SourcePolicyAccess | None = None,
        snapshot_root: Path | None = None,
        snapshot_release: str | None = None,
        snapshot_locator_metadata: bool = False,
        shared_discovery_budget: LocalAcceptanceBudget | None = None,
    ) -> None:
        self.controls = controls
        self.secret_store = secret_store
        self.source_policy = source_policy
        self.snapshot_root, self.snapshot_release = snapshot_root, snapshot_release
        self.snapshot_locator_metadata = snapshot_locator_metadata
        self.shared_discovery_budget = shared_discovery_budget
        self.provider, self.sessions = provider, sessions
        self.path, self.configuration = configuration_path, configuration
        self._eligible: ContextVar[frozenset[str]] = ContextVar(
            "admin_search_eligibility",
            default=frozenset(),
        )

    def for_run(self, launch: ResearchLaunch) -> "AuthorizedResearchTools":
        binding = launch.admission.source_binding
        if binding is None or binding.mode == "LIVE":
            return self
        if binding.release_sha256 is None:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "SNAPSHOT_COMPOSITION_UNAVAILABLE")
        return self._snapshot_tools(
            binding.release_sha256,
            locator_metadata=component_versions(launch.start).get("snapshot-locator-metadata")
            == "v0.1",
        )

    def _snapshot_tools(
        self, release_sha256: str, *, locator_metadata: bool = False
    ) -> "AuthorizedResearchTools":
        if self.snapshot_root is None:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "SNAPSHOT_COMPOSITION_UNAVAILABLE")
        from pib.adapters.research_tools.snapshots import SnapshotInspector, SnapshotToolProvider
        from pib.bootstrap.demo_snapshots import local_discovery_grant
        from pib.snapshots import SnapshotLibrary

        try:
            library = SnapshotLibrary(self.snapshot_root, release_sha256)
            library.validate()
        except (OSError, ValueError):
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "SNAPSHOT_RELEASE_UNAVAILABLE") from None
        provider = SnapshotToolProvider(
            SnapshotInspector(library, self.provider.inspection),
            lambda: local_discovery_grant(self.configuration.program.expires_at),
            environment="ACADEMIC_DEMO",
        )
        return AuthorizedResearchTools(
            provider,
            self.sessions,
            self.path,
            self.configuration,
            source_policy=self.source_policy,
            snapshot_root=self.snapshot_root,
            snapshot_release=library.digest,
            snapshot_locator_metadata=locator_metadata,
        )

    def _source_eligible(self, grant: SourceRightsGrant) -> bool:
        if self.snapshot_release:
            return (
                grant.acquisition_origin == "CONTROLLED_FIXTURE"
                and grant.host == SNAPSHOT_HOST
                and grant.path_prefix.startswith(f"/releases/{self.snapshot_release}/")
            )
        return grant.acquisition_origin == "INDEPENDENT_ORIGINAL" or self.snapshot_root is None

    async def refresh(self) -> None:
        if self.source_policy is not None:
            await self._policy_ready()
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
            if self.source_policy is not None:
                self.source_policy.state()
            return (
                self.configuration.same_core(
                    current, independent_source_policy=self.source_policy is not None
                )
                and current.valid()
            )
        except (OSError, ValueError, PolicyUnavailable):
            return False

    async def _policy_ready(self) -> None:
        if self.source_policy is None:
            return
        try:
            state = await self.source_policy.verify()
            if (
                state is not None
                and (
                    os.environ.get("PIB_CLOUD_LIVE") == "1"
                    or os.environ.get("PIB_DEV_PROVIDERS") == "live"
                )
                and any(
                    r.version.grant.acquisition_origin != "INDEPENDENT_ORIGINAL"
                    and not (
                        self.snapshot_root is not None
                        and r.version.grant.host == SNAPSHOT_HOST
                        and r.version.grant.acquisition_origin == "CONTROLLED_FIXTURE"
                        and r.version.grant.path_exact
                    )
                    for r in state.policy.rules
                )
            ):
                raise PolicyUnavailable("Live source policy contains non-original authority")
            current = load_research_configuration(self.path)
            if (
                current.source_policy is not None
                and current.source_policy != self.source_policy.service.authority
            ):
                raise PolicyUnavailable(
                    "Protected source-policy pin differs from independent authority"
                )
        except (PolicyUnavailable, OSError, ValueError):
            raise fail(ErrorCategory.PERSISTENCE_UNAVAILABLE, "SOURCE_POLICY_UNAVAILABLE") from None

    async def source_access(self, settings: CapabilitySettings) -> SourceAccessObservation:
        await self._policy_ready()
        state = self.source_policy.state() if self.source_policy else None
        return SourceAccessObservation(
            settings_version=settings.version,
            observed_at=utc_now(),
            public_fetch=settings.allow_fetch_all_public and not self.snapshot_release,
            public_inspect=settings.allow_inspect_all_public and not self.snapshot_release,
            public_store=settings.allow_store_all_public and not self.snapshot_release,
            readiness="CURRENT" if self.ready() else "UNAVAILABLE",
            policy_id=state.policy.policy_id if state else None,
            policy_revision=state.policy.revision if state else None,
            activation_epoch=state.epoch if state else None,
            policy_digest=state.policy.digest if state else None,
            catalogue="NOT_ENUMERATED"
            if not self.snapshot_release
            and all(
                (
                    settings.allow_fetch_all_public,
                    settings.allow_inspect_all_public,
                    settings.allow_store_all_public,
                )
            )
            else "BOUNDED_LOCATORS",
        )

    def access_scopes(self) -> tuple[ResearchSourceScope, ...]:
        """New context only: expose partial grants as operation-specific locator hints."""
        if not self.ready():
            return ()
        state = self.source_policy.state() if self.source_policy else None
        sources = (
            tuple(
                r.version.grant
                for r in state.policy.rules
                if r.positive and r.version.grant.rights_ref not in state.revoked
            )
            if state
            else self.configuration.source_rights
        )
        return self._scope_projection(
            tuple(s for s in sources if self._source_eligible(s)), utc_now()
        )

    def replay_scopes(
        self, keys: tuple[str, ...], observed_at: datetime
    ) -> tuple[ResearchSourceScope, ...]:
        """Reconstruct immutable admission metadata; live guards still govern every use."""
        baseline = {fingerprint(g.rights_ref): g for g in self.configuration.source_rights}
        missing = tuple(key for key in keys if key not in baseline)
        if missing:
            if self.source_policy is None:
                raise PolicyUnavailable("Source metadata archive unavailable")
            baseline.update(
                {
                    fingerprint(v.grant.rights_ref): v.grant
                    for v in self.source_policy.scope_versions(missing)
                }
            )
        return self._scope_projection(tuple(baseline[key] for key in keys), observed_at)

    def _scope_projection(
        self, sources: tuple[SourceRightsGrant, ...], observed_at: datetime
    ) -> tuple[ResearchSourceScope, ...]:
        result = []
        for grant in sources:
            if (
                grant.expires_at <= observed_at
                or grant.retention_until <= observed_at
                or not (grant.allow_fetch or grant.allow_retain)
                or not grant.attribution_notice
                or not (grant.license_url or grant.acquisition_origin == "CONTROLLED_FIXTURE")
            ):
                continue
            operations = tuple(
                op
                for op, allowed in (
                    ("fetch", grant.allow_fetch),
                    ("inspect", grant.allow_fetch),
                    ("store", grant.allow_retain),
                    ("display", grant.allow_display),
                )
                if allowed
            )
            result.append(
                ResearchSourceScope(
                    scope_ref=grant.rights_ref,
                    rights_ref=grant.rights_ref,
                    license_ref=str(grant.license_url or grant.rights_ref),
                    url_prefix="https://" + grant.host + grant.path_prefix,
                    entrypoints=("https://" + grant.host + grant.path_prefix,),
                    description="Exact local replay locator; not live original retrieval."
                    if grant.acquisition_origin == "CONTROLLED_FIXTURE"
                    and grant.host == SNAPSHOT_HOST
                    else "Exact original URL only."
                    if grant.path_exact
                    else "Explicit source-path grant; runtime restrictions still apply.",
                    allowed_operations=operations,
                )
            )
        return self._locator_descriptions(tuple(result[:50]))

    def _locator_descriptions(
        self, scopes: tuple[ResearchSourceScope, ...]
    ) -> tuple[ResearchSourceScope, ...]:
        if not (self.snapshot_release and self.snapshot_locator_metadata):
            return scopes
        from pib.adapters.research_tools.snapshots import SnapshotToolProvider

        if not isinstance(self.provider, SnapshotToolProvider):
            raise PolicyUnavailable("Snapshot metadata provider unavailable")
        result = []
        for scope in scopes:
            description = self.provider.snapshot_metadata.locator_description(str(scope.url_prefix))
            result.append(
                scope.model_copy(update={"description": description}) if description else scope
            )
        return tuple(result)

    async def revalidate_locator_metadata(self, scopes: tuple[ResearchSourceScope, ...]) -> None:
        """Admitted titles remain dependencies even before their sources are inspected."""
        if not (self.snapshot_release and self.snapshot_locator_metadata):
            return
        from pib.adapters.research_tools.snapshots import SNAPSHOT_TITLE_PREFIX

        await self._policy_ready()
        try:
            current = {scope.scope_ref: scope for scope in self.access_scopes()}
        except PolicyUnavailable:
            raise fail(
                ErrorCategory.PERSISTENCE_UNAVAILABLE, "SOURCE_ACCESS_SNAPSHOT_UNAVAILABLE"
            ) from None
        for scope in scopes:
            if not scope.description or not scope.description.startswith(SNAPSHOT_TITLE_PREFIX):
                continue
            live = current.get(scope.scope_ref)
            if (
                live is None
                or live.url_prefix != scope.url_prefix
                or live.description != scope.description
            ):
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "SNAPSHOT_LOCATOR_METADATA_STALE")

    def discovery_catalog(self) -> tuple[DiscoveryCapability, ...]:
        if not self.ready() or self.provider is None:
            return ()
        return tuple(
            c
            for c in self.provider.discovery_catalog()
            if (
                c.execution_kind == "LIVE_ADAPTER"
                and not self.snapshot_release
                or c.execution_kind == "CONTROLLED_SIMULATION"
                and self.snapshot_release
                and c.provider_ref == "pib-snapshot"
            )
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

    async def check_stored_source(self, permit: SourceDependency) -> None:
        await self._policy_ready()
        if not self.ready():
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, STORAGE_DENIED)
        try:
            provider = self.provider
            if permit.snapshot is not None:
                from pib.snapshots import SnapshotLibrary

                provider = self._snapshot_tools(permit.snapshot.release_sha256).provider
                assert self.snapshot_root is not None
                library = SnapshotLibrary(self.snapshot_root, permit.snapshot.release_sha256)
                document = library.resolve(permit.snapshot.locator)
                if permit.snapshot != document.provenance(library.digest):
                    raise SourceDenied("Stored snapshot attribution differs")
                library.text(document)
            provider.check_source_lineage(
                tuple(str(url) for url in permit.source_lineage),
                permit.lineage_rights_refs,
                display=permit.display_excerpt,
                permissions=permit.operation_permissions,
            )
        except SourceDenied:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, STORAGE_DENIED) from None

    async def check_source_admission(self, cx: Connection, permit: SourceDependency) -> None:
        if self.source_policy is None:
            return
        try:
            service = self.source_policy.service
            with service.witness.guard():
                state = service.witness.state()
                # Commit linearizes with activation; no lock is held across source I/O.
                await cx.execute("SELECT pg_advisory_xact_lock_shared(710165)")
                row = await (
                    await cx.execute(
                        "SELECT digest FROM pii.source_policy_bindings WHERE program_ref=%s",
                        (service.authority.programme_ref,),
                    )
                ).fetchone()
                if (row["digest"] if row else None) != (state.digest if state else None):
                    raise PolicyUnavailable("Source policy differs at content commitment")
                if state is not None:
                    if len(permit.operation_permissions) != 3 * len(permit.source_lineage):
                        raise PolicyUnavailable("Missing source-policy operation permissions")
                    active = {
                        r.version.grant.rights_ref
                        for r in state.policy.rules
                        if r.positive and r.version.grant.rights_ref not in state.revoked
                    }
                    for permission in permit.operation_permissions:
                        if permission.source_policy is None:
                            raise PolicyUnavailable("Missing source-policy admission attribution")
                        stamp = permission.source_policy
                        admission = await (
                            await cx.execute(
                                "SELECT body->'state'->'policy' AS policy "
                                "FROM pii.source_policy_transitions "
                                "WHERE program_ref=%s AND epoch=%s",
                                (service.authority.programme_ref, stamp.epoch),
                            )
                        ).fetchone()
                        admitted_policy = (
                            SourcePolicy.model_validate(admission["policy"]) if admission else None
                        )
                        if (
                            admitted_policy is None
                            or admitted_policy.digest != stamp.digest
                            or admitted_policy.policy_id != stamp.policy_id
                            or admitted_policy.revision != stamp.revision
                        ):
                            raise PolicyUnavailable("Original source-policy admission differs")
                        if (
                            permission.basis == "SOURCE_RIGHTS"
                            and permission.authorization_ref not in active
                        ):
                            raise SourceDenied(
                                "Admitted source grant retired before content commitment"
                            )
        except PolicyUnavailable:
            raise fail(ErrorCategory.PERSISTENCE_UNAVAILABLE, "SOURCE_POLICY_UNAVAILABLE") from None
        except SourceDenied:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, STORAGE_DENIED) from None

    async def inspection_available(self, url: str) -> bool:
        """Read effective URL permissions only; no network call or source permit.

        Locator catalogues are intentionally non-exhaustive. Actual acquisition
        must still run every normal dispatch/content/lifecycle guard later.
        """
        if not self.snapshot_release and urlsplit(url).hostname == "pib-snapshot.invalid":
            return False
        await self._policy_ready()
        if not self.ready():
            return False
        try:
            await self.provider.inspection.access_for(url)
        except (SourceDenied, ValueError):
            return False
        return True

    def catalog(self) -> tuple[bool, tuple[ResearchSourceScope, ...]]:
        if not self.ready():
            return False, ()
        now = utc_now()
        state = self.source_policy.state() if self.source_policy else None
        sources = (
            tuple(
                r.version.grant
                for r in state.policy.rules
                if r.positive and r.version.grant.rights_ref not in state.revoked
            )
            if state
            else self.configuration.source_rights
        )
        scopes = tuple(
            ResearchSourceScope(
                scope_ref=source.rights_ref,
                url_prefix="https://" + source.host + source.path_prefix,
                entrypoints=("https://" + source.host + source.path_prefix,),
                rights_ref=source.rights_ref,
                license_ref=str(source.license_url or source.rights_ref),
                description="Exact local replay locator; not live original retrieval."
                if source.acquisition_origin == "CONTROLLED_FIXTURE"
                and source.host == SNAPSHOT_HOST
                else "Exact original URL only."
                if source.path_exact
                else "Approved original-source path scope.",
            )
            for source in sources
            if self._source_eligible(source)
            if source.expires_at > now
            and source.retention_until > now
            and source.allow_fetch
            and source.allow_retain
            and source.attribution_notice
            and (source.license_url or source.acquisition_origin == "CONTROLLED_FIXTURE")
        )[:50]
        return bool(self.discovery_catalog()), self._locator_descriptions(scopes)

    async def execute(self, request: ToolRequest) -> ToolResponse:
        await self._policy_ready()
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
        elif not self.snapshot_release and self.snapshot_root is not None:
            if urlsplit(str(request.arguments.get("url", ""))).hostname == SNAPSHOT_HOST:
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "REPLAY_REQUIRES_SNAPSHOT_MODE")
        if (
            request.tool_name != "research.inspect"
            and self.shared_discovery_budget is not None
            and not self.snapshot_release
        ):
            response = await self.shared_discovery_budget.execute_discovery(
                request,
                self.policy(request.tool_name).max_cost_usd,
                lambda: self.provider.execute(request),
            )
        else:
            response = await self.provider.execute(request)
        if contains_research_secret_or_payment_data(response.model_dump(mode="json")):
            raise fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_TOOL_TECHNICAL_PRIVACY_DENIED")
        return response

    async def revalidate(self, request: ToolRequest, response: ToolResponse) -> None:
        await self._policy_ready()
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
        if self.snapshot_root is not None and not self.snapshot_release:
            launch = await self.sessions.launch(principal, run_ref)
            if (
                launch
                and launch.admission.source_binding
                and launch.admission.source_binding.mode == "SNAPSHOT"
            ):
                return await self.for_run(launch).revalidate_evidence(principal, run_ref)
        await self._policy_ready()
        if not self.ready():
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_RIGHTS_CONFIGURATION_REVOKED")
        await self.sessions.retained_record(principal, run_ref)
        # This reuses the SQL storage fence plus pure current lineage checks;
        # it does not refetch sources or create evidence for failed menus.
        await self.sessions.inspection_metadata(principal, run_ref)
        # Acquired observations/permits append atomically, but these reader calls
        # use separate transactions. Read observations first so a concurrent
        # append cannot appear without its later-read permit. A disappearing
        # permit remains a rights denial, never an unchecked lookup/HTTP 503.
        sources = await self.sessions.observations(principal, run_ref)
        permits = await self.sessions.permits(principal, run_ref)
        by_ref = {permit.observation_ref: permit for permit in permits}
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
                source_permit = by_ref.get(source.observation_ref)
                if source_permit is None:
                    raise SourceDenied("Evidence source permit missing")
                await self.provider.revalidate_observation(
                    source,
                    display=source_permit.display_excerpt,
                    permissions=source_permit.operation_permissions,
                )
        except SourceDenied:
            raise fail(
                ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_SOURCE_RIGHTS_REVOKED"
            ) from None

    async def quotation_exception_refs(self, permits: tuple[SourcePermit, ...]) -> frozenset[str]:
        await self._policy_ready()
        if (
            not local_quotation_scope()
            or self.snapshot_release is not None
            or load_research_configuration(self.path).quotation_policy != QUOTATION_POLICY
        ):
            return frozenset()
        refs = set()
        for permit in permits:
            if (
                permit.display_excerpt
                or permit.snapshot is not None
                or not permit.operation_permissions
                or permit.expires_at <= utc_now()
            ):
                continue
            try:
                self.provider.inspection.check_quotation_restrictions(permit.source_lineage)
            except SourceDenied:
                continue
            refs.add(permit.observation_ref)
        return frozenset(refs)

    async def revalidate_brief(self, brief: PublishedBrief) -> None:
        if self.snapshot_root is not None and not self.snapshot_release:
            releases = {p.snapshot.release_sha256 for p in brief.permits if p.snapshot}
            if releases:
                if len(releases) != 1 or any(p.snapshot is None for p in brief.permits):
                    raise fail(ErrorCategory.AUTHORIZATION_DENIED, "BRIEF_SNAPSHOT_BINDING_DIFFERS")
                return await self._snapshot_tools(next(iter(releases))).revalidate_brief(brief)
        await self._policy_ready()
        # Pure current grant checks. Never fetch new evidence or read a revoked run.
        if not self.ready() or brief.expires_at <= utc_now():
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "BRIEF_CONFIGURATION_UNAVAILABLE")
        if {p.observation_ref for p in brief.permits} != {
            source.observation_ref for source in brief.observations
        }:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "BRIEF_PERMITS_MISSING")
        try:
            exception_refs = {
                quote.observation_ref
                for quote in brief.composition.attempts[-1].quotations
                if quote.basis == "INDIA_DEMO_FAIR_DEALING"
            }
            if exception_refs and not exception_refs.issubset(
                await self.quotation_exception_refs(brief.permits)
            ):
                raise SourceDenied("Brief quotation authority is unavailable")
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
    if os.environ.get("PIB_DEV_LAUNCHER") == "1" and (
        os.environ.get("PIB_DEV_PROVIDERS") != "live"
        or not (
            os.environ.get("PIB_DEV_AUTH") == "platform"
            or (
                os.environ.get("PIB_DEV_AUTH") == "simulated_email"
                and os.environ.get("PIB_ACADEMIC_DEMO") == "1"
                and os.environ.get("PIB_DEPLOYMENT_ENVIRONMENT") == "DEV"
                and not os.environ.get("PIB_CLOUD_WORKLOAD")
                and not os.environ.get("PIB_CLOUD_LIVE")
            )
        )
    ):
        return None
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
    if configuration.academic_correction and not academic_snapshot_environment():
        return None
    demo_model_selection = funded_model is None and uses_demo_model_selection(configuration.program)
    if not demo_model_selection and (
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
        if configuration.discovery_mode != "DISABLED" and configuration.shared_discovery is None:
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
    if configuration.shared_discovery is not None and not isinstance(
        research_model, LocalAcceptanceBudget
    ):
        raise ValueError("Shared discovery requires the existing inclusive local allowance")
    sessions = PostgresResearchSessions(
        application.database, token_capacity=configuration.token_capacity
    )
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
                and current.shared_discovery == configuration.shared_discovery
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
        if funded_model is not None or (
            configuration.program.personalization_approval_ref
            and configuration.shared_discovery is None
        ):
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
    )
    if dynamic_credentials:
        provider.discovery["research.search"] = ResolvingDiscoveryAdapter(
            provider.search, "exa", store, controls
        )
    control = source_policy_control(configuration)
    policy_authority = control.authority if control is not None else None
    tools = AuthorizedResearchTools(
        provider,
        sessions,
        path,
        configuration,
        snapshot_root=(Path(os.environ["PIB_DEMO_DIRECTORY"]) / "snapshots")
        if academic_snapshot_environment()
        else None,
        shared_discovery_budget=research_model
        if configuration.shared_discovery is not None
        and isinstance(research_model, LocalAcceptanceBudget)
        else None,
        controls=controls,
        secret_store=store if dynamic_credentials else None,
        source_policy=(
            SourcePolicyAccess(
                SourcePolicyService(
                    PostgresSourcePolicies(application.database),
                    control,
                    policy_authority,
                )
            )
            if policy_authority is not None and control is not None
            else None
        ),
    )
    provider.inspection.source_policy = tools.source_policy
    from pib.bootstrap.developer_auth import identity_versions

    versions = identity_versions(
        research_versions(configuration.program), application.service.authorization
    )
    if configuration.token_capacity and configuration.token_capacity.tool_allocation:
        allocation_version = configuration.token_capacity.tool_allocation.version
        versions = versions.model_copy(
            update={
                "capability_versions": {
                    **versions.capability_versions,
                    "research-tool-allocation": allocation_version,
                }
            }
        )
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
    if demo_model_selection:
        # The stored programme remains the accounting and source-policy authority.
        demo_tariff = (
            configuration.program.input_token_price_usd,
            configuration.program.output_token_price_usd,
        )

        async def resolve_versions() -> VersionEnvelope:
            return await selected_versions(application.database, versions, demo_tariff=demo_tariff)

        operations.version_resolver = resolve_versions
    operations.source_check = tools.check_stored_source
    operations.source_admission_check = tools.check_source_admission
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
                demo_cadence=tools.snapshot_root is not None,
                bind_run_model=demo_model_selection,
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
    recovery = configuration.dev_recovery
    snapshot = configured_research_capabilities(configuration)
    service = ResearchApplicationService(
        tracking=PostgresTrackingRepository(application.database),
        canonical=PostgresCanonicalIntentRepository(application.database),
        sessions=sessions,
        orchestrator=ApplicationOrchestrator(application.runtime, versions),
        authorization=application.service.authorization,
        rights=tools,
        demo_source_root=tools.snapshot_root,
        program=configuration.program,
        token_capacity=configuration.token_capacity,
        capabilities=PostgresCapabilities(application.database),
        versions=versions,
        version_resolver=operations.version_resolver,
        research_capabilities=snapshot,
        admission_check=recovery.permits if recovery is not None else None,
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
