"""One-time localhost academic defaults through existing stores, never provider dispatch."""

import argparse
import asyncio
import hashlib
import json
import os
import stat
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Literal

from psycopg import sql
from pydantic import AwareDatetime, Field

from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget
from pib.adapters.model.local_knowledge_privacy import LocalKnowledgePrivacy
from pib.adapters.model.provider_control import DatabaseControlledModel
from pib.adapters.postgres.capabilities import PostgresCapabilities
from pib.adapters.postgres.database import Database
from pib.adapters.postgres.local_restore_authority import LocalRestoreAuthority
from pib.adapters.postgres.operator_controls import PostgresOperatorProviderControls
from pib.adapters.postgres.research_execution import PostgresResearchSessions
from pib.adapters.postgres.source_policy import PostgresSourcePolicies
from pib.adapters.source_policy_witness import FileSourcePolicyWitness
from pib.application.capabilities import CapabilityPatch
from pib.application.model_catalog import STANDARD_TOKEN_PRICES, TARIFF_VERSION
from pib.application.provider_administration import (
    ActiveLLMUpdate,
    ProviderConfigurationBatch,
    ProviderConfigurationPatch,
)
from pib.application.source_policy import SourcePolicyService
from pib.bootstrap.demo_snapshots import (
    APPROVED_RELEASES,
    DEFAULT_SNAPSHOT_CHOICE,
    DUAL_CHOICE,
    E001_CHOICE,
    SnapshotChoice,
    bundle_digests,
)
from pib.bootstrap.developer_auth import LocalIdentity
from pib.bootstrap.local_knowledge_setup import initialize as initialize_knowledge
from pib.bootstrap.personalization_budget import require_personalization_budget
from pib.bootstrap.research import (
    ResearchConfiguration,
    SharedDiscoveryAdmission,
    install_program,
    load_research_configuration,
)
from pib.core.brief_quotation import QUOTATION_POLICY
from pib.core.types import Contract
from pib.model.capacity import OperationCapacity, OutputCapacityPolicy
from pib.persistence.research_execution import (
    ACADEMIC_DEMO_CORRECTION_LIMITS,
    ACADEMIC_DEMO_CORRECTION_PROFILE,
    ResearchProgram,
    ResearchTokenCapacity,
    ResearchToolAllocation,
)
from pib.runtime.models import ResourceLimits
from pib.runtime.policy import fingerprint
from pib.tools.research import DiscoveryRightsGrant
from pib.tools.source_policy import SourcePolicy, SourcePolicyAuthority

DIRECTORY = Path("/demo")
WITNESS = Path("/source-policy-witness")
CAPACITY_PROFILE: Literal["academic-attention-20261118"] = "academic-attention-20261118"
DemoCapacityProfile = Literal[
    "base-v1", "pib-dev-20261114", "academic-attention-20261118", "academic-demo-correction-v0.1"
]


def cloud_capacity() -> OutputCapacityPolicy:
    """Actual pib-dev role bounds verified through read-only SSM on 14 Nov 2026."""
    inputs = dict(
        decision=160000, synthesis=192000, evaluation=224000, composition=96000, fidelity=112000
    )
    return OutputCapacityPolicy.model_validate(
        {
            role: OperationCapacity(
                max_input_bytes=inputs.get(role, 56000),
                max_output_tokens=8192 if role == "synthesis" else 4096,
            )
            for role in OutputCapacityPolicy.model_fields
            if role != "version"
        }
    )


def attention_capacity() -> OutputCapacityPolicy:
    """Local demo planning headroom; preserve the historical cloud profile."""
    previous = cloud_capacity()
    return previous.model_copy(
        update={"planning": previous.planning.model_copy(update={"max_input_bytes": 240000})}
    )


class DemoSettings(Contract):
    india_quotation_pilot: bool = Field(default=False, exclude_if=lambda value: not value)
    web_discovery: Literal["shared-exa-v1"] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    snapshot_library: SnapshotChoice | None = Field(default=None, exclude_if=lambda v: v is None)
    version: Literal["academic-demo-v1"] = "academic-demo-v1"
    installation: str = Field(pattern=r"^[a-f0-9]{32}$")
    created_at: AwareDatetime
    budget_usd: float = Field(default=100, ge=4, le=1000000, allow_inf_nan=False)
    capacity_profile: DemoCapacityProfile = Field(
        default="base-v1", exclude_if=lambda value: value == "base-v1"
    )

    @property
    def reference(self) -> str:
        return f"{self.version}:{self.installation}"

    def configuration(self) -> ResearchConfiguration:
        prices = STANDARD_TOKEN_PRICES["openai"]["gpt-6-sol"]
        correction = self.capacity_profile == ACADEMIC_DEMO_CORRECTION_PROFILE
        program = ResearchProgram(
            program_ref=f"academic-demo-{self.installation}",
            approval_ref=self.reference,
            approved_budget_usd=self.budget_usd,
            uat_reserve_usd=0,
            expires_at=self.created_at + timedelta(days=90),
            model_provider="openai",
            model="gpt-6-sol",
            input_token_price_usd=prices[0],
            output_token_price_usd=prices[1],
            tariff_ref=TARIFF_VERSION,
            provider_rights_ref="academic-demo:no-paid-discovery:v1",
            source_policy_ref=fingerprint([]),
            brief_composition_approval_ref=self.reference,
            personalization_approval_ref=self.reference,
            limits=ResourceLimits(
                max_steps=40,
                max_model_calls=30,
                max_tool_calls=6,
                max_total_tokens=2000000,
                max_output_tokens=8192,
                max_attempts=1,
                operation_timeout_seconds=180,
                max_cost_usd=4,
                output_capacity_policy=OutputCapacityPolicy(),
            ),
        )
        return ResearchConfiguration(
            quotation_policy=QUOTATION_POLICY if self.india_quotation_pilot else None,
            program=program,
            token_capacity=ResearchTokenCapacity(
                version=ACADEMIC_DEMO_CORRECTION_PROFILE
                if correction
                else "research-capacity-v0.2",
                program_ref=program.program_ref,
                program_fingerprint=fingerprint(program.model_dump(mode="json")),
                approval_ref=self.reference + ":" + self.capacity_profile,
                expires_at=program.expires_at,
                max_total_tokens=ACADEMIC_DEMO_CORRECTION_LIMITS["max_total_tokens"]
                if correction
                else program.limits.max_total_tokens,
                output_capacity_policy=attention_capacity()
                if correction or self.capacity_profile == CAPACITY_PROFILE
                else cloud_capacity(),
                tool_allocation=ResearchToolAllocation(initial_tool_calls=4, recovery_tool_calls=2),
            )
            if self.capacity_profile != "base-v1"
            else None,
            discovery_mode="EXA_METADATA" if self.web_discovery else "DISABLED",
            discovery_rights=DiscoveryRightsGrant(
                rights_ref=self.reference + ":shared-exa-v1",
                expires_at=program.expires_at,
                retention_until=program.expires_at,
                allow_query_submission=True,
                allow_metadata_retention=True,
                allow_metadata_display=True,
            )
            if self.web_discovery
            else None,
            shared_discovery=SharedDiscoveryAdmission(
                approval_ref=self.reference + ":shared-exa-v1",
                program_ref=program.program_ref,
                program_fingerprint=fingerprint(program.model_dump(mode="json")),
                allowance_ref=self.reference,
                rights_ref=self.reference + ":shared-exa-v1",
            )
            if self.web_discovery
            else None,
            provider_discovery_authority={
                name: {
                    "version": "provider-discovery-authority-v0.1",
                    "rights": DiscoveryRightsGrant(
                        rights_ref=f"{self.reference}:shared-{name}-v1",
                        expires_at=program.expires_at,
                        retention_until=program.expires_at,
                        allow_query_submission=True,
                        allow_metadata_retention=True,
                        allow_metadata_display=True,
                    ).model_dump(mode="json"),
                    "tariff_ref": f"academic-demo:{name}-paygo-v1",
                    "max_cost_usd": 0.05,
                    "cost_per_unit_usd": 0.008,
                }
                for name in ("tavily", "parallel", "brave", "perplexity", "firecrawl")
            }
            if self.web_discovery
            else {},
            source_rights=(),
            source_policy=SourcePolicyAuthority(
                installation_id=self.installation,
                witness_store_id=f"academic-demo-{self.installation}",
                programme_ref=program.program_ref,
                programme_fingerprint=fingerprint(program.model_dump(mode="json")),
                baseline_digest=program.source_policy_ref,
                tenant_id=f"local-demo:{self.installation}",
                approval_ref=self.reference,
            ),
        )

    def matches_configuration(self, saved: ResearchConfiguration) -> bool:
        expected = self.configuration()
        # Older shared-Exa installations have no grants for the other providers.
        legacy = expected.model_copy(update={"provider_discovery_authority": {}})
        return saved.valid() and saved in (expected, legacy)


def write_new(path: Path, value: object, *, application: bool = False) -> None:
    """Exclusive durable creation; incomplete initialization is never repaired."""
    content = value if isinstance(value, bytes) else json.dumps(value, indent=2).encode("utf-8")
    with path.open("xb") as stream:
        stream.write(content)
        stream.flush()
        os.fsync(stream.fileno())
        os.fchmod(stream.fileno(), 0o600 if application else 0o640)
        os.fchown(stream.fileno(), 10001 if application else 0, 10001)
    descriptor = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def directory(path: Path, *, application: bool = False) -> None:
    path.mkdir(exist_ok=True)
    os.chown(path, 10001 if application else 0, 10001)
    path.chmod(0o700 if application else 0o750)


async def require_empty(database: Database) -> None:
    """Reject any user/history/financial/control mutation before first setup."""
    defaults = {
        "schema_migrations",
        "operator_provider_controls",
        "provider_administration",
        "active_llm_configuration",
        "admin_capabilities",
        "llm_trace_settings",
        # Migration 0070 seeds the Ask My Knowledge limit at version 1.
        "library_answer_limit",
        # Migration 0076 seeds the Assumption Watch monthly cap at version 1.
        "library_assumption_limit",
    }
    async with database.transaction() as connection:
        tables = await (
            await connection.execute("SELECT tablename FROM pg_tables WHERE schemaname='pii'")
        ).fetchall()
        for row in tables:
            if row["tablename"] in defaults:
                continue
            count = await (
                await connection.execute(
                    sql.SQL("SELECT count(*) AS n FROM pii.{}").format(
                        sql.Identifier(row["tablename"])
                    )
                )
            ).fetchone()
            if count and count["n"]:
                raise ValueError(
                    "Demo setup requires an empty installation; retained state preserved"
                )
        changed = await (
            await connection.execute(
                "SELECT 1 FROM pii.provider_administration WHERE version<>0 OR enabled "
                "UNION ALL SELECT 1 FROM pii.admin_capabilities WHERE version<>0 "
                "UNION ALL SELECT 1 FROM pii.active_llm_configuration WHERE version<>0 "
                "UNION ALL SELECT 1 FROM pii.llm_trace_settings WHERE version<>0 "
                "UNION ALL SELECT 1 FROM pii.library_answer_limit WHERE version<>1 "
                "UNION ALL SELECT 1 FROM pii.library_assumption_limit WHERE version<>1 "
                "UNION ALL SELECT 1 FROM pii.operator_provider_controls "
                "WHERE version<>0 OR enabled OR automatic_paid_execution "
                "OR spent_usd<>0 OR reserved_usd<>0 OR aggregate_budget_usd<>0 "
                "OR max_operation_usd<>0 OR credential_reference IS NOT NULL"
            )
        ).fetchone()
        if changed:
            raise ValueError("Existing administration settings cannot be adopted as a fresh demo")


def config_digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


async def verify(
    database: Database,
    settings: DemoSettings,
    root: Path = DIRECTORY,
    witness: Path = WITNESS,
) -> None:
    receipt = json.loads((root / "ready.json").read_text())
    if receipt.get("settings") != fingerprint(settings.model_dump(mode="json")):
        raise ValueError("Demo installation/settings differ; no reinitialization")
    if receipt.get("configuration") != config_digest(root / "research.json"):
        raise ValueError("Retained demo configuration changed")
    configuration = load_research_configuration(root / "research.json")
    if not settings.matches_configuration(configuration):
        raise ValueError("Retained demo programme differs or expired; never refilled")
    ledger = LocalAcceptanceBudget(
        DatabaseControlledModel(
            PostgresOperatorProviderControls(database),
            expected_provider=configuration.program.model_provider,
            standard_pricing=True,
            disable_cache_writes=True,
        ),
        root / "accounting/model-ledger.json",
        configuration.program.input_token_price_usd,
        configuration.program.output_token_price_usd,
        output_capacity_policy=configuration.effective_limits.output_capacity_policy,
    )
    raw = json.loads(ledger.path.read_text())
    if raw.get("max_usd") != settings.budget_usd or raw.get("max_calls") != 1000:
        raise ValueError("Retained demo allowance differs; never replenished")
    require_personalization_budget(
        ledger,
        LocalKnowledgePrivacy(ledger),
        settings.reference,
        settings.budget_usd,
        ledger.input_price,
        ledger.output_price,
    )
    if not await PostgresResearchSessions(database).program_ready(configuration.program):
        raise ValueError("Retained demo programme unavailable")
    knowledge = json.loads((root / "knowledge/authority.json").read_text())
    async with database.transaction() as cx:
        identity = await (
            await cx.execute("SELECT system_identifier::text AS identity FROM pg_control_system()")
        ).fetchone()
    if not identity or identity["identity"] != knowledge.get("postgres_system_identifier"):
        raise ValueError("Demo database identity changed; restore reconciliation required")
    if not await LocalRestoreAuthority(
        database, knowledge["epoch"], root / "knowledge/authority.json"
    ).verify():
        raise ValueError("Retained knowledge authority unavailable; no recertification")
    assert configuration.source_policy is not None
    service = SourcePolicyService(
        PostgresSourcePolicies(database),
        FileSourcePolicyWitness.discover(witness, configuration.source_policy),
        configuration.source_policy,
    )
    if await service.read() is None:
        raise ValueError("Retained source enrollment missing; no re-enrollment")
    if settings.snapshot_library:
        from pib.snapshots import SnapshotLibrary

        # Active release may be changed by developer tooling, never repaired on startup.
        for digest in bundle_digests(settings.snapshot_library):
            SnapshotLibrary(root / "snapshots", digest).validate()
        active = SnapshotLibrary.active(root / "snapshots")
        active.validate()
        if settings.snapshot_library in {DUAL_CHOICE, E001_CHOICE} and active.digest not in (
            bundle_digests(settings.snapshot_library)
        ):
            raise ValueError("Active release is outside this installation's engineering bundle")


async def setup(
    database: Database,
    instance: str,
    budget_usd: float = 100,
    root: Path = DIRECTORY,
    witness: Path = WITNESS,
    *,
    upgrade_limits: bool = False,
    enable_research_correction: bool = False,
    enable_web_discovery: bool = False,
    snapshot_library: SnapshotChoice | None = None,
    india_quotation_pilot: bool = False,
) -> None:
    if os.name != "posix" or getattr(os, "geteuid", lambda: -1)() != 0:
        raise ValueError("Demo initialization requires the isolated container operator")
    restricted_snapshot = snapshot_library == E001_CHOICE
    if restricted_snapshot and india_quotation_pilot:
        raise ValueError("Companion E001 uses only its admitted snapshot excerpts")
    proposed = DemoSettings(
        india_quotation_pilot=india_quotation_pilot,
        installation=instance,
        created_at=datetime.now(UTC),
        budget_usd=budget_usd,
        capacity_profile=ACADEMIC_DEMO_CORRECTION_PROFILE,
        snapshot_library=snapshot_library or DEFAULT_SNAPSHOT_CHOICE,
        web_discovery=None if restricted_snapshot else "shared-exa-v1",
    )
    for path in (root, witness):
        if path.is_symlink() or not path.is_dir():
            raise ValueError("Dedicated retained demo volumes required")
    settings_path = root / "settings.json"
    if (root / "limits-upgrade.pending").exists() or (root / "discovery-upgrade.pending").exists():
        raise ValueError("Interrupted demo amendment; preserve state for operator review")
    if settings_path.exists():
        settings = DemoSettings.model_validate_json(settings_path.read_text())
        if settings.installation != instance or settings.budget_usd != budget_usd:
            raise ValueError("Retained demo settings differ; no overwrite or refill")
        if snapshot_library is not None and snapshot_library != settings.snapshot_library:
            raise ValueError("Retained snapshot selection differs; use a new isolated installation")
        if india_quotation_pilot and not settings.india_quotation_pilot:
            raise ValueError("Quotation policy requires a new isolated demo installation")
        await verify(database, settings, root, witness)
        if settings.snapshot_library == E001_CHOICE and enable_web_discovery:
            raise ValueError("Companion E001 does not admit live discovery")
        if enable_web_discovery and settings.web_discovery is None:
            await upgrade_discovery(database, settings, root, witness)
            return
        if (
            enable_research_correction
            and settings.capacity_profile != ACADEMIC_DEMO_CORRECTION_PROFILE
        ):
            await upgrade_capacity(
                database, settings, root, witness, ACADEMIC_DEMO_CORRECTION_PROFILE
            )
            return
        if upgrade_limits and settings.capacity_profile in {"base-v1", "pib-dev-20261114"}:
            await upgrade_capacity(database, settings, root, witness, CAPACITY_PROFILE)
            return
        print("Academic demo retained state verified; no settings or allowances changed.")
        return
    if any(root.iterdir()) or any(witness.iterdir()):
        raise ValueError("Partial demo authority; preserve both volumes, never reinitialize")
    if upgrade_limits or enable_research_correction or enable_web_discovery:
        raise ValueError("Limits amendment requires an already initialized demo")
    await require_empty(database)
    from pib.bootstrap.demo_snapshots import approved_libraries, prepare_replay_policy

    libraries = approved_libraries(snapshot_library or DEFAULT_SNAPSHOT_CHOICE)  # Before authority.
    library = libraries[0]
    directory(root)
    directory(witness)
    write_new(settings_path, proposed.model_dump(mode="json"))
    directory(root / "accounting", application=True)
    directory(root / "knowledge")
    configuration = proposed.configuration()
    write_new(root / "research.json", configuration.model_dump(mode="json"))
    write_new(
        root / "accounting/model-ledger.json",
        {
            "approval_ref": proposed.reference,
            "max_usd": proposed.budget_usd,
            "max_calls": 1000,
            "single_attempt_per_operation": True,
            "calls": [],
            "input_token_price_ceiling_usd": configuration.program.input_token_price_usd,
            "output_token_price_ceiling_usd": configuration.program.output_token_price_usd,
        },
        application=True,
    )
    await initialize_knowledge(database, root / "knowledge/authority.json")
    await install_program(database, configuration)
    identity = LocalIdentity(instance, email_mode=True)
    actor = await identity.authenticate(identity.login("bootstrap@academic-demo.invalid"))
    control = FileSourcePolicyWitness(witness, configuration.source_policy)
    control.initialize()
    assert configuration.source_policy is not None
    service = SourcePolicyService(
        PostgresSourcePolicies(database), control, configuration.source_policy
    )
    directory(root / "snapshots")
    for name in ("assets", "releases"):
        directory(root / "snapshots" / name)
    # Existing exclusive operator writes, no provider acquisition or policy ceremony.
    assets: set[str] = set()
    for member in libraries:
        for document in member.release.documents:
            if document.asset_sha256 in assets:
                continue
            write_new_snapshot_asset = root / "snapshots/assets" / f"{document.asset_sha256}.txt"
            with write_new_snapshot_asset.open("xb") as asset:
                asset.write(member.text(document).encode("utf-8"))
                asset.flush()
                os.fsync(asset.fileno())
            os.chown(write_new_snapshot_asset, 0, 10001)
            write_new_snapshot_asset.chmod(0o640)
            assets.add(document.asset_sha256)
        write_new(
            root / f"snapshots/releases/{member.digest}.json",
            member.release.model_dump(mode="json"),
        )
    write_new(root / "snapshots/active.json", {"release_sha256": library.digest})
    await service.change(
        actor,
        kind="ENROLL",
        expected_epoch=0,
        idempotency_key="academic-demo-initialize-v1",
        reason="Empty demo setup; exact reviewed replay; baseline enrollment grants no rights",
        approval_ref=proposed.reference,
        policy=SourcePolicy(
            policy_id=f"academic-demo-{instance}",
            revision=1,
        ),
    )
    await prepare_replay_policy(
        service, actor, library, configuration.program.expires_at, additional=libraries[1:]
    )
    # A restrictive host umask must not hide operator-owned files from serving UID10001.
    for path in witness.iterdir():
        if path.is_file():
            os.chown(path, 0, 10001)
            path.chmod(0o640)
    caps = PostgresCapabilities(database)
    before = await caps.current()
    await caps.update(
        actor,
        CapabilityPatch(
            expected_version=before.version,
            allow_fetch_all_public=not restricted_snapshot,
            allow_inspect_all_public=not restricted_snapshot,
            allow_store_all_public=not restricted_snapshot,
            enable_brief_composition=True,
            enable_personalized_research=True,
        ),
    )
    providers = PostgresOperatorProviderControls(database)
    before_providers = await providers.list(actor)
    openai = next(r for r in before_providers["items"] if r["provider"] == "openai")
    await providers.batch(
        actor,
        ProviderConfigurationBatch(
            updates=(
                ProviderConfigurationPatch(
                    provider="openai",
                    expected_version=openai["version"],
                    enabled=True,
                    model_id="gpt-6-sol",
                ),
                ProviderConfigurationPatch(
                    provider="exa",
                    expected_version=next(
                        r["version"] for r in before_providers["items"] if r["provider"] == "exa"
                    ),
                    enabled=not restricted_snapshot,
                ),
            ),
            active_llm=ActiveLLMUpdate(
                provider="openai",
                expected_version=before_providers["active_llm"]["version"],
                expected_provider_version=openai["version"],
            ),
        ),
    )
    write_new(
        root / "ready.json",
        {
            "settings": fingerprint(proposed.model_dump(mode="json")),
            "configuration": config_digest(root / "research.json"),
        },
    )
    await verify(database, proposed, root, witness)
    print(
        "Academic demo initialized; consent OFF; configure your own provider key in Administration."
    )


async def upgrade_discovery(
    database: Database,
    settings: DemoSettings,
    root: Path,
    witness: Path,
) -> None:
    """Explicit drained operator amendment; retain programme, expiry and ledger."""
    await require_idle(database)
    updated = settings.model_copy(update={"web_discovery": "shared-exa-v1"})
    configuration = updated.configuration()
    if configuration.program != settings.configuration().program:
        raise ValueError("Discovery amendment cannot replace programme or funding")
    write_new(
        root / "discovery-upgrade.pending",
        {
            "version": "demo-discovery-amendment-v0.1",
            "from": fingerprint(settings.model_dump(mode="json")),
            "to": fingerprint(updated.model_dump(mode="json")),
        },
    )
    archive = root / "discovery-before-shared-exa-v1"
    directory(archive)
    for name in ("settings.json", "research.json", "ready.json"):
        write_new(archive / name, (root / name).read_bytes())
    write_new(root / "settings.next.json", updated.model_dump(mode="json"))
    write_new(root / "research.next.json", configuration.model_dump(mode="json"))
    write_new(
        root / "ready.next.json",
        {
            "settings": fingerprint(updated.model_dump(mode="json")),
            "configuration": config_digest(root / "research.next.json"),
        },
    )
    for name in ("settings", "research", "ready"):
        (root / (name + ".next.json")).replace(root / (name + ".json"))
    await verify(database, updated, root, witness)
    (root / "discovery-upgrade.pending").unlink()
    FileSourcePolicyWitness._sync(root)
    print(
        "Web discovery enabled persistently within the existing shared allowance; "
        "no provider calls."
    )


async def upgrade_capacity(
    database: Database,
    settings: DemoSettings,
    root: Path,
    witness: Path,
    profile: DemoCapacityProfile,
) -> None:
    """Explicit owner-authorized future-admission change, never startup repair.

    The operator stops web/runtime before this command. Existing programme,
    source witness, owner data, credentials and accounting are never rewritten.
    A crash leaves a marker that prevents startup; no automatic repair/retry.
    """
    await require_idle(database)
    updated = settings.model_copy(update={"capacity_profile": profile})
    previous = load_research_configuration(root / "research.json")
    configuration = updated.configuration().model_copy(
        update={"provider_discovery_authority": previous.provider_discovery_authority}
    )
    if (
        configuration.program != previous.program
        or configuration.source_policy != previous.source_policy
    ):
        raise ValueError("Capacity amendment cannot replace programme funding or source authority")
    write_new(
        root / "limits-upgrade.pending",
        {
            "version": "demo-limits-amendment-v0.1",
            "from": fingerprint(settings.model_dump(mode="json")),
            "to": fingerprint(updated.model_dump(mode="json")),
        },
    )
    archive = root / ("limits-before-" + profile)
    directory(archive)
    for name in ("settings.json", "research.json", "ready.json"):
        write_new(archive / name, (root / name).read_bytes())
    write_new(root / "settings.next.json", updated.model_dump(mode="json"))
    write_new(root / "research.next.json", configuration.model_dump(mode="json"))
    write_new(
        root / "ready.next.json",
        {
            "settings": fingerprint(updated.model_dump(mode="json")),
            "configuration": config_digest(root / "research.next.json"),
        },
    )
    for name in ("settings", "research", "ready"):
        (root / (name + ".next.json")).replace(root / (name + ".json"))
    await verify(database, updated, root, witness)
    (root / "limits-upgrade.pending").unlink()
    FileSourcePolicyWitness._sync(root)
    print("Demo limits amended for future runs; original programme, charges and data preserved.")


async def require_idle(database: Database) -> None:
    """Read-only operator check after the serving runtime has been stopped."""
    async with database.transaction() as cx:
        active = await (
            await cx.execute(
                "SELECT 1 FROM pii.runs WHERE status NOT IN ('COMPLETED','FAILED','CANCELLED') "
                "UNION ALL SELECT 1 FROM pii.research_budget_operations WHERE actual_usd IS NULL"
            )
        ).fetchone()
    if active:
        raise ValueError("Drain active work and reconcile unresolved accounting before updating")


async def check_retained(
    database: Database, instance: str, budget_usd: float, *, idle: bool
) -> None:
    """Never initializes stores, including if the setup marker is absent."""
    settings = validate_serving(DIRECTORY, instance)
    if settings.budget_usd != budget_usd:
        raise ValueError("Retained demo allowance differs; no overwrite or refill")
    await verify(database, settings)
    if idle:
        await require_idle(database)
    print("Retained demo authority verified" + ("; no active/unsettled work." if idle else "."))


async def select_release(
    database: Database,
    instance: str,
    release: str,
    expected: str,
    root: Path = DIRECTORY,
    witness: Path = WITNESS,
) -> None:
    """Existing setup operator only, after launcher quiescence; no policy/funding writes."""
    from pib.adapters.model.local_model_lock import LocalModelLock
    from pib.bootstrap.demo_snapshots import academic_snapshot_environment, replay_rules
    from pib.snapshots import SnapshotLibrary, activate_release

    if not academic_snapshot_environment() or os.name != "posix" or os.geteuid() != 0:
        raise ValueError("Release selection requires the isolated localhost demo operator")
    settings = validate_serving(root, instance)
    if settings.snapshot_library != DUAL_CHOICE:
        raise ValueError("Release selector requires the explicitly installed engineering bundle")
    allowed = bundle_digests(settings.snapshot_library)
    if release not in allowed or expected not in allowed:
        raise ValueError("Release selection is restricted to the installed pair")
    await verify(database, settings, root, witness)
    await require_idle(database)
    async with database.transaction() as cx:
        unresolved = await (
            await cx.execute(
                "SELECT 1 FROM pii.operations WHERE "
                "(record->>'status') IS NULL OR "
                "(record->>'status') NOT IN ('SUCCEEDED','FAILED') LIMIT 1"
            )
        ).fetchone()
    if unresolved:
        raise ValueError("Unresolved Runtime operation; preserve execution history")
    ledger = json.loads((root / "accounting/model-ledger.json").read_text())
    if any(
        activity["status"] != "COMPLETED"
        for activity in ledger.get("conversation_activities", {}).values()
    ):
        raise ValueError("Unresolved conversation operation; preserve accounting")
    configuration = settings.configuration()
    assert configuration.source_policy is not None
    service = SourcePolicyService(
        PostgresSourcePolicies(database),
        FileSourcePolicyWitness.discover(witness, configuration.source_policy),
        configuration.source_policy,
    )
    state = await service.read()
    rules = tuple(
        rule
        for digest in allowed
        for rule in replay_rules(
            SnapshotLibrary(root / "snapshots", digest), configuration.program.expires_at
        )
    )
    if state is None or state.revoked or state.policy.rules != rules:
        raise ValueError("Complete exact dual-release source authority required")
    async with LocalModelLock(
        root / "snapshots/.snapshot-manager.lock", acquisition_timeout_seconds=2
    ):
        activate_release(root / "snapshots", release, expected)
        if SnapshotLibrary.active(root / "snapshots").digest != release:
            raise ValueError("Release readback differs; preserve state for inspection")
    print(f"Future Snapshot runs select {release}; existing bindings and Live mode unchanged.")


def validate_serving(root: Path, instance: str) -> DemoSettings:
    """Offline startup guard, also on Docker restart; never recreates anything."""
    if (root / "limits-upgrade.pending").exists() or (root / "discovery-upgrade.pending").exists():
        raise ValueError("Interrupted limits amendment; no serving or automatic repair")
    settings = DemoSettings.model_validate_json((root / "settings.json").read_text())
    receipt = json.loads((root / "ready.json").read_text())
    if (
        settings.installation != instance
        or receipt.get("settings") != fingerprint(settings.model_dump(mode="json"))
        or receipt.get("configuration") != config_digest(root / "research.json")
    ):
        raise ValueError("Demo retained authority missing or inconsistent")
    for path in (root, root / "settings.json", root / "ready.json", root / "research.json"):
        info = path.lstat()
        if path.is_symlink() or info.st_uid != 0 or stat.S_IMODE(info.st_mode) & 0o022:
            raise ValueError("Operator-owned demo configuration required")
    if (
        not (root / "accounting/model-ledger.json").is_file()
        or not (root / "knowledge/authority.json").is_file()
    ):
        raise ValueError("Retained ledger/knowledge authority missing; no reinitialization")
    configuration = load_research_configuration(root / "research.json")
    if not settings.matches_configuration(configuration):
        raise ValueError("Retained demo programme expired or changed")
    control = FileSourcePolicyWitness.discover(WITNESS, configuration.source_policy)
    with control.guard():
        if control.state() is None or control.pending() is not None:
            raise ValueError("Retained source witness missing or pending")
    if settings.snapshot_library in {DUAL_CHOICE, E001_CHOICE}:
        from pib.snapshots import SnapshotLibrary

        allowed = bundle_digests(settings.snapshot_library)
        for digest in allowed:
            SnapshotLibrary(root / "snapshots", digest).validate()
        if SnapshotLibrary.active(root / "snapshots").digest not in allowed:
            raise ValueError("Active release is outside this installation's engineering bundle")
    return settings


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installation", required=True)
    parser.add_argument("--budget-usd", type=float, default=100)
    parser.add_argument("--snapshot-library", choices=tuple(APPROVED_RELEASES))
    parser.add_argument("--india-quotation-pilot", action="store_true")
    operations = parser.add_mutually_exclusive_group()
    operations.add_argument("--check-only", action="store_true", help="Verify; never initialize")
    operations.add_argument(
        "--check-idle", action="store_true", help="Verify drained update readiness"
    )
    operations.add_argument(
        "--upgrade-limits",
        action="store_true",
        help="Explicit local operator amendment; never resets or funds an installation",
    )
    operations.add_argument(
        "--enable-research-correction",
        action="store_true",
        help="Explicit retained Academic Demo correction and run-capacity amendment",
    )
    operations.add_argument("--select-release", help="Select within the installed engineering pair")
    operations.add_argument(
        "--enable-web-discovery",
        action="store_true",
        help="Explicit retained-demo amendment; share original allowance with Exa",
    )
    parser.add_argument("--expected-release", help="Required previous digest for release selection")
    args = parser.parse_args()
    if bool(args.select_release) != bool(args.expected_release):
        parser.error("--select-release and --expected-release must be supplied together")
    from pib.bootstrap.developer_runtime import validate_local_mode

    validate_local_mode(dedicated=True)
    if os.environ.get("PIB_ACADEMIC_DEMO") != "1":
        raise SystemExit("Explicit academic demo required")
    try:
        if args.select_release:
            asyncio.run(
                select_release(
                    Database(os.environ["PIB_POSTGRES_DSN"]),
                    args.installation,
                    args.select_release,
                    args.expected_release,
                )
            )
        elif args.check_only or args.check_idle:
            asyncio.run(
                check_retained(
                    Database(os.environ["PIB_POSTGRES_DSN"]),
                    args.installation,
                    args.budget_usd,
                    idle=args.check_idle,
                )
            )
        else:
            asyncio.run(
                setup(
                    Database(os.environ["PIB_POSTGRES_DSN"]),
                    args.installation,
                    args.budget_usd,
                    upgrade_limits=args.upgrade_limits,
                    enable_research_correction=args.enable_research_correction,
                    enable_web_discovery=args.enable_web_discovery,
                    snapshot_library=args.snapshot_library,
                    india_quotation_pilot=args.india_quotation_pilot,
                )
            )
    except Exception as error:
        # No credential, model payload or SQL body in startup output.
        raise SystemExit(f"Academic demo setup refused ({type(error).__name__}): {error}") from None


if __name__ == "__main__":
    main()
