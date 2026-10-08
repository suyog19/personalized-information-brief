"""Explicit, provider-free composition for the Phase 3 learning Runtime."""

from pib.adapters.dapr.runtime import DaprAgentRuntimeAdapter
from pib.adapters.postgres.database import Database
from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.application.knowledge_capability import RestoreFence
from pib.application.user_knowledge_learning import SemanticLearningPort
from pib.application.user_understanding import PrivacyReview
from pib.bootstrap.knowledge_execution import KnowledgeLearningExecution
from pib.core.types import VersionEnvelope
from pib.identity.ports import AuthorizationPort
from pib.observability.ports import TelemetryPort
from pib.runtime.execution import RuntimeService


def learning_versions() -> VersionEnvelope:
    """Phase 3 attribution explicitly records the absence of production prompts."""
    return VersionEnvelope(
        agent_definition="knowledge-learning-v0.1",
        agent_contract="uup-v0.1",
        prompt="phase3-injected-no-prompts",
        schema_version="uup-v0.1",
        semantic_policy="uup-pilot-v0.1",
        model_provider="injected",
        model="mock",
        runtime="pii-runtime-v0.1",
        runtime_configuration="phase3-offline",
        capability_versions={"knowledge": "uup-v0.1", "authorization": "pii-authorization-v0.1"},
    )


def compose_learning_runtime(
    *,
    database: Database,
    semantics: SemanticLearningPort,
    privacy: PrivacyReview,
    authorization: AuthorizationPort,
    telemetry: TelemetryPort,
    versions: VersionEnvelope,
    restore_fence: RestoreFence,
    dapr_host: str = "127.0.0.1",
    dapr_port: str = "50001",
) -> DaprAgentRuntimeAdapter:
    repository = PostgresRuntimeRepository(database, versions)
    service = RuntimeService(
        repository=repository,
        execution=KnowledgeLearningExecution(
            database, semantics, privacy, restore_fence, authorization, telemetry
        ),
        authorization=authorization,
        telemetry=telemetry,
    )
    return DaprAgentRuntimeAdapter(
        service=service, deliveries=repository, host=dapr_host, port=dapr_port
    )
