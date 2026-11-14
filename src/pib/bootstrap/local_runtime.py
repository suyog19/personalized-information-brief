"""Normal local product composition. Missing policy never grants authority.

Deployment code supplies independent privacy, minimization and restore policies.
The CLI uses a trusted deployment module, not configuration from a user request.
Production continues to use its existing disabled composition.
"""

from pib.adapters.postgres.database import Database
from pib.api.product_api import Authentication
from pib.application.knowledge_capability import RestoreFence
from pib.application.user_knowledge_learning import SemanticLearningPort
from pib.application.user_understanding import PrivacyReview
from pib.bootstrap.conversation_budget import ConversationFinancialBinding
from pib.bootstrap.conversation_learning import LearningSanitizer
from pib.bootstrap.feedback_execution import FeedbackConfiguration
from pib.bootstrap.product_runtime import compose_product_runtime
from pib.bootstrap.runtime_server import RuntimeAPI
from pib.identity.models import Principal
from pib.identity.ports import AuthorizationPort
from pib.memory.user_knowledge import KnowledgeDenied
from pib.model.ports import ModelPort
from pib.observability.ports import TelemetryPort
from pib.persistence.models import ConversationEvidence
from pib.runtime.models import ResourceLimits


class MissingKnowledgePolicy:
    async def verify(self) -> bool:
        return False

    async def permit_narrative(self, principal: Principal, prose: str) -> bool:
        raise KnowledgeDenied("Independent privacy policy unavailable")

    async def sanitize(self, principal: Principal, evidence: ConversationEvidence) -> str | None:
        raise KnowledgeDenied("Independent sanitization policy unavailable")


def compose_local_runtime(
    *,
    database: Database,
    model: ModelPort,
    authentication: Authentication,
    authorization: AuthorizationPort,
    telemetry: TelemetryPort,
    provider_name: str,
    model_name: str,
    input_token_price_usd: float,
    output_token_price_usd: float,
    privacy: PrivacyReview | None = None,
    sanitizer: LearningSanitizer | None = None,
    restore_fence: RestoreFence | None = None,
    semantics: SemanticLearningPort | None = None,
    feedback_configuration: FeedbackConfiguration | None = None,
    conversation_binding: ConversationFinancialBinding | None = None,
    learning_limits: ResourceLimits | None = None,
    dapr_host: str = "127.0.0.1",
    dapr_port: str = "50001",
) -> RuntimeAPI:
    missing = MissingKnowledgePolicy()
    # All three policies are mandatory for serving knowledge. Incomplete setup
    # keeps the capability present, with its APIs and worker, but unavailable.
    ready = privacy is not None and sanitizer is not None and restore_fence is not None
    return compose_product_runtime(
        database=database,
        model=model,
        authentication=authentication,
        authorization=authorization,
        telemetry=telemetry,
        provider_name=provider_name,
        model_name=model_name,
        input_token_price_usd=input_token_price_usd,
        output_token_price_usd=output_token_price_usd,
        privacy=privacy or missing,
        sanitizer=sanitizer or missing,
        restore_fence=restore_fence if ready and restore_fence is not None else missing,
        semantics=semantics,
        feedback_configuration=feedback_configuration,
        conversation_binding=conversation_binding,
        learning_limits=feedback_configuration.learning_limits
        if feedback_configuration
        else learning_limits
        or ResourceLimits(
            max_model_calls=1,
            max_attempts=1,
            max_output_tokens=2500,
            max_total_tokens=20000,
            max_cost_usd=0.05,
        ),
        dapr_host=dapr_host,
        dapr_port=dapr_port,
    )
