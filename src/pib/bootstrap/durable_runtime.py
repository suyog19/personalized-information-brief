"""Concrete production composition; secrets/configuration stay at the boundary."""

import os
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from pib.adapters.dapr.runtime import DaprAgentRuntimeAdapter
from pib.adapters.platform_iam.authorization import PlatformIAM
from pib.adapters.postgres.canonical_intents import PostgresCanonicalIntentRepository
from pib.adapters.postgres.database import Database
from pib.adapters.postgres.evidence import PostgresConversationRepository, PostgresEvidenceMetadata
from pib.adapters.postgres.memory import PostgresMemory
from pib.adapters.postgres.pool import PoolSettings
from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.adapters.postgres.telemetry import PostgresTelemetry
from pib.agents.intent_formation.canonicalization import (
    CanonicalizationService,
    CanonicalizationValidator,
)
from pib.agents.intent_formation.prompt_assets import AGENT_VERSION, PROMPT_VERSION, SCHEMA_VERSION
from pib.bootstrap.execution_trace import execution_trace_service
from pib.bootstrap.intent_execution import IntentExecution
from pib.bootstrap.specialization import SpecializationPolicy
from pib.core.types import VersionEnvelope
from pib.identity.models import Principal
from pib.identity.ports import AuthorizationPort
from pib.memory.personalization import PersonalizationPort
from pib.model.ports import ModelPort
from pib.observability.ports import TelemetryPort
from pib.runtime.execution import RuntimeService
from pib.runtime.policy import fingerprint


@dataclass(frozen=True)
class DurableApplication:
    runtime: DaprAgentRuntimeAdapter
    service: RuntimeService
    repository: PostgresRuntimeRepository
    database: Database
    model: ModelPort
    telemetry: TelemetryPort
    input_token_price_usd: float
    output_token_price_usd: float
    specialization: SpecializationPolicy | None = None


def deployed_versions(provider: str, model: str, *, configuration: str = "v0.1") -> VersionEnvelope:
    return VersionEnvelope(
        agent_definition=AGENT_VERSION,
        agent_contract="v0.1",
        prompt=PROMPT_VERSION,
        schema_version=SCHEMA_VERSION,
        semantic_policy="v0.1",
        model_provider=provider,
        model=model,
        runtime="pii-runtime-v0.1",
        runtime_configuration=configuration,
        capability_versions={
            "model": "durable-v0.1",
            "context": "v0.1",
            "canonicalize": "v0.1",
            "authorization": "pii-authorization-v0.1",
        },
    )


def compose_durable(
    *,
    database: Database,
    model: ModelPort,
    authorization: AuthorizationPort,
    versions: VersionEnvelope,
    telemetry: TelemetryPort | None = None,
    input_token_price_usd: float = 0,
    output_token_price_usd: float = 0,
    dapr_host: str = "127.0.0.1",
    dapr_port: str = "50001",
    personalization: PersonalizationPort | None = None,
    personalization_task: Callable[[Principal, str], Awaitable[str | None]] | None = None,
    specialization: SpecializationPolicy | None = None,
) -> DurableApplication:
    from pib.bootstrap.developer_auth import identity_versions
    from pib.bootstrap.execution_trace import configure_execution_trace

    configure_execution_trace(database)
    versions = identity_versions(versions, authorization)
    if specialization is not None:
        versions = specialization.versions(versions)
    repository = PostgresRuntimeRepository(database, versions)
    from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget
    from pib.adapters.model.provider_control import DatabaseControlledModel
    from pib.bootstrap.model_selection import demo_model_selection_scope, selected_versions

    raw = model.provider if isinstance(model, LocalAcceptanceBudget) else model
    if isinstance(raw, DatabaseControlledModel) and raw.expected_model is None:
        demo_tariff = (
            (input_token_price_usd, output_token_price_usd)
            if demo_model_selection_scope()
            else None
        )

        async def resolve_versions() -> VersionEnvelope:
            return await selected_versions(database, versions, demo_tariff=demo_tariff)

        repository.version_resolver = resolve_versions
    canonical_repository = PostgresCanonicalIntentRepository(database)
    telemetry = telemetry or PostgresTelemetry(database.dsn)
    conversations = PostgresConversationRepository(database)
    metadata = PostgresEvidenceMetadata(database)

    def canonical_factory(run_id: str) -> CanonicalizationService:
        return CanonicalizationService(
            validator=CanonicalizationValidator(conversations=conversations, evidence=metadata),
            repository=PostgresCanonicalIntentRepository(database, runtime_run_id=run_id),
            authorization=authorization,
            telemetry=telemetry,
        )

    execution = IntentExecution(
        model=model,
        memory_factory=lambda conversation: PostgresMemory(database, conversation),
        canonical_factory=canonical_factory,
        canonical_repository=canonical_repository,
        operations=repository,
        runtime_state=repository,
        authorization=authorization,
        telemetry=telemetry,
        input_token_price_usd=input_token_price_usd,
        output_token_price_usd=output_token_price_usd,
        allow_paid_repair=os.environ.get("PIB_COMPANION_E001_SNAPSHOT_ONLY") != "1",
        personalization=personalization,
        personalization_task=personalization_task,
        specialization_session=(
            specialization.resolver(repository, authorization)
            if specialization is not None
            else None
        ),
    )
    service = RuntimeService(
        trace_service=execution_trace_service(database),
        repository=repository,
        execution=execution,
        authorization=authorization,
        telemetry=telemetry,
    )
    runtime = DaprAgentRuntimeAdapter(
        service=service, deliveries=repository, host=dapr_host, port=dapr_port
    )
    return DurableApplication(
        runtime=runtime,
        service=service,
        repository=repository,
        database=database,
        model=model,
        telemetry=telemetry,
        input_token_price_usd=input_token_price_usd,
        output_token_price_usd=output_token_price_usd,
        specialization=specialization,
    )


def production_application(
    *,
    dsn: str,
    model: ModelPort,
    model_name: str,
    provider_name: str = "openai",
    iam_base_url: str,
    aws_region: str,
    input_token_price_usd: float,
    output_token_price_usd: float,
    dapr_host: str = "127.0.0.1",
    dapr_port: str = "50001",
) -> DurableApplication:
    from pib.bootstrap.developer_runtime import validate_local_mode

    validate_local_mode(dedicated=False)
    if input_token_price_usd <= 0 or output_token_price_usd <= 0:
        raise ValueError("production model pricing must be explicitly configured")
    versions = deployed_versions(
        provider_name,
        model_name,
        configuration=fingerprint(
            {
                "input_token_price_usd": input_token_price_usd,
                "output_token_price_usd": output_token_price_usd,
            }
        ),
    )
    return compose_durable(
        database=Database(dsn, pool_settings=PoolSettings.from_environment()),
        model=model,
        authorization=PlatformIAM(iam_base_url, aws_region),
        versions=versions,
        input_token_price_usd=input_token_price_usd,
        output_token_price_usd=output_token_price_usd,
        dapr_host=dapr_host,
        dapr_port=dapr_port,
    )
