"""Standard product capability composition with required independent policies."""

from pib.adapters.postgres.database import Database
from pib.adapters.postgres.evidence_lifecycle import PostgresEvidenceLifecycle
from pib.adapters.postgres.research_lifecycle import PostgresResearchLifecycle
from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.adapters.postgres.tracking import PostgresTrackingRepository
from pib.adapters.postgres.user_knowledge import PostgresUserKnowledgeRepository
from pib.api.product_api import Authentication
from pib.application.knowledge_capability import (
    AuthorizedKnowledgeCapability,
    RestoreFence,
    TrackingTaskScope,
)
from pib.application.knowledge_product import KnowledgeProduct
from pib.application.personalization import AuthorizedPersonalization
from pib.application.user_knowledge_learning import SemanticLearningPort
from pib.application.user_understanding import PrivacyReview, UserUnderstandingService
from pib.bootstrap.conversation_learning import ConversationLearningDispatcher, LearningSanitizer
from pib.bootstrap.durable_runtime import compose_durable, deployed_versions
from pib.bootstrap.knowledge_execution import KnowledgeLearningExecution
from pib.bootstrap.retention import RetentionHousekeeper
from pib.bootstrap.runtime_server import RuntimeAPI, product_api
from pib.bootstrap.user_understanding import learning_versions, semantic_learning_versions
from pib.identity.ports import AuthorizationPort
from pib.model.ports import ModelPort
from pib.observability.ports import TelemetryPort
from pib.runtime.execution import RuntimeService
from pib.runtime.models import ResourceLimits


def compose_product_runtime(
    *,
    database: Database,
    model: ModelPort,
    authentication: Authentication,
    authorization: AuthorizationPort,
    privacy: PrivacyReview,
    sanitizer: LearningSanitizer,
    restore_fence: RestoreFence,
    telemetry: TelemetryPort,
    provider_name: str,
    model_name: str,
    input_token_price_usd: float,
    output_token_price_usd: float,
    learning_limits: ResourceLimits,
    semantics: SemanticLearningPort | None = None,
    dapr_host: str = "127.0.0.1",
    dapr_port: str = "50001",
) -> RuntimeAPI:
    """Required policy injections fail closed; no generic raw-chat fallback.

    One Dapr worker dispatches persisted agent definitions to separate Runtime
    services, retaining each agent's exact version envelope and existing outbox.
    Fixed-output semantics is only for unpaid infrastructure tests.
    """
    tracking = PostgresTrackingRepository(database)
    capability = AuthorizedKnowledgeCapability(
        UserUnderstandingService(PostgresUserKnowledgeRepository(database), privacy),
        authorization,
        restore_fence,
        TrackingTaskScope(tracking),
    )
    app = compose_durable(
        database=database,
        model=model,
        authorization=authorization,
        versions=deployed_versions(provider_name, model_name),
        telemetry=telemetry,
        input_token_price_usd=input_token_price_usd,
        output_token_price_usd=output_token_price_usd,
        dapr_host=dapr_host,
        dapr_port=dapr_port,
        personalization=AuthorizedPersonalization(capability),
        personalization_task=tracking.task_for_run,
    )
    versions = (
        learning_versions() if semantics else semantic_learning_versions(provider_name, model_name)
    )
    learning = RuntimeService(
        repository=PostgresRuntimeRepository(database, versions),
        execution=KnowledgeLearningExecution(
            database,
            semantics,
            privacy,
            restore_fence,
            authorization,
            telemetry,
            model if semantics is None else None,
            input_token_price_usd,
            output_token_price_usd,
        ),
        authorization=authorization,
        telemetry=telemetry,
    )
    app.runtime.register_execution_service("knowledge-learning-v0.1", learning)
    # RuntimeService supplies durable START/STATUS; the shared Dapr reconciler
    # delivers its admitted outbox alongside Agent #1's accepted commands.
    product = KnowledgeProduct(capability, learning, versions, learning_limits)
    return RuntimeAPI(
        app,
        authentication,
        product=product_api(app, authentication, product),
        retention=RetentionHousekeeper(
            database,
            PostgresEvidenceLifecycle(database, app.runtime, authorization),
            telemetry,
            research=PostgresResearchLifecycle(database, app.runtime, authorization),
        ),
        learning=ConversationLearningDispatcher(
            database,
            learning,
            versions,
            authorization,
            restore_fence,
            sanitizer,
            telemetry,
            learning_limits,
        ),
    )
