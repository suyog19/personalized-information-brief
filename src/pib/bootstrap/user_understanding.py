"""Explicit pilot composition for injected or model-backed learning."""

from pib.adapters.dapr.runtime import DaprAgentRuntimeAdapter
from pib.adapters.postgres.database import Database
from pib.adapters.postgres.feedback_runtime import PostgresFeedbackRuntimeRepository
from pib.agents.knowledge_learning.agent import (
    CORRECTION_PROMPT_VERSION,
    PROMPT_VERSION,
    REFLECTIVE_PROMPT_VERSION,
    SCHEMA_VERSION,
)
from pib.application.knowledge_capability import RestoreFence
from pib.application.user_knowledge_learning import SemanticLearningPort
from pib.application.user_understanding import PrivacyReview
from pib.bootstrap.execution_trace import execution_trace_service
from pib.bootstrap.knowledge_execution import KnowledgeLearningExecution
from pib.core.types import VersionEnvelope
from pib.identity.ports import AuthorizationPort
from pib.model.ports import ModelPort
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
    semantics: SemanticLearningPort | None,
    privacy: PrivacyReview,
    authorization: AuthorizationPort,
    telemetry: TelemetryPort,
    versions: VersionEnvelope,
    restore_fence: RestoreFence,
    dapr_host: str = "127.0.0.1",
    dapr_port: str = "50001",
    model: ModelPort | None = None,
    input_token_price_usd: float = 0,
    output_token_price_usd: float = 0,
) -> DaprAgentRuntimeAdapter:
    repository = PostgresFeedbackRuntimeRepository(database, versions)
    service = RuntimeService(
        trace_service=execution_trace_service(database),
        repository=repository,
        execution=KnowledgeLearningExecution(
            database,
            semantics,
            privacy,
            restore_fence,
            authorization,
            telemetry,
            model,
            input_token_price_usd,
            output_token_price_usd,
        ),
        authorization=authorization,
        telemetry=telemetry,
    )
    return DaprAgentRuntimeAdapter(
        service=service, deliveries=repository, host=dapr_host, port=dapr_port
    )


def semantic_learning_versions(provider: str, model: str) -> VersionEnvelope:
    return learning_versions().model_copy(
        update={
            "schema_version": SCHEMA_VERSION,
            "model_provider": provider,
            "model": model,
            "prompt": PROMPT_VERSION
            + "+"
            + REFLECTIVE_PROMPT_VERSION
            + "+"
            + CORRECTION_PROMPT_VERSION,
            "runtime_configuration": "phase5-immediate-reflective",
        }
    )


def compose_model_learning_runtime(
    *,
    database: Database,
    model: ModelPort,
    provider_name: str,
    model_name: str,
    privacy: PrivacyReview,
    authorization: AuthorizationPort,
    telemetry: TelemetryPort,
    restore_fence: RestoreFence,
    input_token_price_usd: float,
    output_token_price_usd: float,
    dapr_host: str = "127.0.0.1",
    dapr_port: str = "50001",
) -> DaprAgentRuntimeAdapter:
    """Opt-in pilot composition. No environment reads or automatic production rollout.

    Privacy remains a required independent platform policy injection; integrated
    model review supplements it and requires no separate critic/provider call.
    """
    import math

    if not all(math.isfinite(p) and p > 0 for p in (input_token_price_usd, output_token_price_usd)):
        raise ValueError("Explicit positive finite token prices required")
    return compose_learning_runtime(
        database=database,
        semantics=None,
        model=model,
        privacy=privacy,
        authorization=authorization,
        telemetry=telemetry,
        restore_fence=restore_fence,
        versions=semantic_learning_versions(provider_name, model_name),
        input_token_price_usd=input_token_price_usd,
        output_token_price_usd=output_token_price_usd,
        dapr_host=dapr_host,
        dapr_port=dapr_port,
    )
