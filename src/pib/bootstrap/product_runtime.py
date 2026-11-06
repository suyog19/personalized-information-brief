"""Standard product capability composition with required independent policies."""

from pib.adapters.postgres.database import Database
from pib.adapters.postgres.evidence_lifecycle import PostgresEvidenceLifecycle
from pib.adapters.postgres.feedback_runtime import PostgresFeedbackRuntimeRepository
from pib.adapters.postgres.research_lifecycle import PostgresResearchLifecycle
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
from pib.application.user_understanding import (
    PrivacyReview,
    TaskPrivacyReview,
    UserUnderstandingService,
)
from pib.bootstrap.conversation_budget import ConversationFinancialBinding
from pib.bootstrap.conversation_learning import ConversationLearningDispatcher, LearningSanitizer
from pib.bootstrap.durable_runtime import compose_durable, deployed_versions
from pib.bootstrap.execution_trace import execution_trace_service
from pib.bootstrap.feedback_execution import (
    FeedbackConfiguration,
    FeedbackDispatcher,
    FeedbackExecution,
)
from pib.bootstrap.feedback_learning import FeedbackLearning, FeedbackSanitizer, FeedbackSources
from pib.bootstrap.knowledge_execution import KnowledgeLearningExecution
from pib.bootstrap.personalization_budget import require_personalization_budget
from pib.bootstrap.retention import RetentionHousekeeper
from pib.bootstrap.runtime_server import RuntimeAPI, product_api
from pib.bootstrap.specialization import SpecializationPolicy
from pib.bootstrap.user_understanding import learning_versions, semantic_learning_versions
from pib.core.types import VersionEnvelope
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
    feedback_configuration: FeedbackConfiguration | None = None,
    conversation_binding: ConversationFinancialBinding | None = None,
    specialization: SpecializationPolicy | None = None,
) -> RuntimeAPI:
    """Required policy injections fail closed; no generic raw-chat fallback.

    One Dapr worker dispatches persisted agent definitions to separate Runtime
    services, retaining each agent's exact version envelope and existing outbox.
    Fixed-output semantics is only for unpaid infrastructure tests.
    """
    from pib.bootstrap.private_cloud import private_cloud_live, require_private_composition

    if private_cloud_live():
        require_private_composition(model, authentication)
        require_private_composition(model, authorization)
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
        specialization=specialization,
    )
    versions = (
        learning_versions() if semantics else semantic_learning_versions(provider_name, model_name)
    )
    if specialization is not None:
        versions = specialization.versions(versions)
    if feedback_configuration:
        if semantics is not None:
            raise ValueError("Feedback independent review requires ModelPort composition")
        if not isinstance(privacy, TaskPrivacyReview) or not isinstance(
            sanitizer, FeedbackSanitizer
        ):
            raise ValueError("Feedback requires independent task-purpose privacy policy")
        require_personalization_budget(
            model,
            privacy,
            feedback_configuration.approval_ref,
            feedback_configuration.ceiling_usd,
            input_token_price_usd,
            output_token_price_usd,
            sanitizer,
        )
        feedback_configuration.verify_ceiling()
        versions = versions.model_copy(
            update={
                "runtime_configuration": versions.runtime_configuration + "+feedback-v0.1",
                "capability_versions": {
                    **versions.capability_versions,
                    "feedback-learning-review": "v0.1",
                },
            }
        )
    learning_repository = PostgresFeedbackRuntimeRepository(database, versions)
    if app.repository.version_resolver is not None:
        from pib.bootstrap.model_selection import selected_versions

        async def learning_selection() -> VersionEnvelope:
            return await selected_versions(database, versions)

        learning_repository.version_resolver = learning_selection
    execution = KnowledgeLearningExecution(
        database,
        semantics,
        privacy,
        restore_fence,
        authorization,
        telemetry,
        model if semantics is None else None,
        input_token_price_usd,
        output_token_price_usd,
        specialization_session=(
            specialization.resolver(learning_repository, authorization)
            if specialization is not None
            else None
        ),
    )
    learning = RuntimeService(
        trace_service=execution_trace_service(database),
        repository=learning_repository,
        execution=execution,
        authorization=authorization,
        telemetry=telemetry,
    )
    app.runtime.register_execution_service("knowledge-learning-v0.1", learning)
    # RuntimeService supplies durable START/STATUS; the shared Dapr reconciler
    # delivers its admitted outbox alongside Agent #1's accepted commands.
    product = KnowledgeProduct(capability, learning, versions, learning_limits)
    product.version_resolver = learning_repository.version_resolver
    api = RuntimeAPI(
        app,
        authentication,
        product=product_api(
            app, authentication, product, conversation_funded=conversation_binding is not None
        ),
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
    research = api.product.research if api.product else None
    if api.learning is not None:
        api.learning.version_resolver = learning_repository.version_resolver
    sources = None
    if research is not None and research.briefs is not None:
        sources = FeedbackSources(
            database, research.briefs, sanitizer, restore_fence, authorization
        )
        execution.feedback_source_check = sources.check_evidence
        execution.feedback_contexts = sources.learning_contexts
        capability.source_access = sources
    if feedback_configuration:
        if sources is None:
            raise ValueError("Feedback requires supported authorized briefing composition")
        feedback_versions = versions.model_copy(
            update={
                "agent_definition": "feedback-understanding-v0.1",
                "agent_contract": "feedback-understanding-v0.1",
                "prompt": "feedback-understanding-v0.1+feedback-understanding-review-v0.1",
                "schema_version": "feedback-understanding-v0.1",
                "capability_versions": {**versions.capability_versions, "task-privacy": "v0.2"},
            }
        )
        if specialization is not None:
            feedback_versions = specialization.versions(feedback_versions)
        feedback_repository = PostgresFeedbackRuntimeRepository(database, feedback_versions)
        if app.repository.version_resolver is not None:

            async def feedback_selection() -> VersionEnvelope:
                return await selected_versions(database, feedback_versions)

            feedback_repository.version_resolver = feedback_selection
        feedback_runtime = RuntimeService(
            trace_service=execution_trace_service(database),
            repository=feedback_repository,
            execution=FeedbackExecution(
                sources,
                FeedbackLearning(
                    sources,
                    learning,
                    versions,
                    feedback_configuration.learning_limits,
                ),
                model,
                telemetry,
                input_token_price_usd,
                output_token_price_usd,
                privacy,
                specialization_session=(
                    specialization.resolver(feedback_repository, authorization)
                    if specialization is not None
                    else None
                ),
            ),
            authorization=authorization,
            telemetry=telemetry,
        )
        app.runtime.register_execution_service(feedback_versions.agent_definition, feedback_runtime)
        api.feedback = FeedbackDispatcher(
            sources,
            feedback_runtime,
            feedback_versions,
            feedback_configuration,
        )
        api.feedback.version_resolver = feedback_repository.version_resolver
        api.feedback.effects.learning.version_resolver = learning_repository.version_resolver
    if conversation_binding is not None:
        from pib.bootstrap.conversations import configure_conversations

        configure_conversations(api, privacy, conversation_binding)
    return api
