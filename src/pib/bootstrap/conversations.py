"""Opt-in, fail-closed Cluster 6 composition inside the existing application."""

import os
from typing import Any

from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget
from pib.adapters.model.local_knowledge_privacy import LocalKnowledgePrivacy
from pib.adapters.model.provider_control import DatabaseControlledModel
from pib.adapters.model.scoped import ScopedModel
from pib.adapters.postgres.canonical_intents import PostgresCanonicalIntentRepository
from pib.adapters.postgres.capabilities import PostgresCapabilities
from pib.adapters.postgres.research_content import PostgresResearchRuntimeRepository
from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.application.brief_evidence import BriefEvidenceAccess
from pib.bootstrap.conversation_budget import ConversationAllowance, ConversationFinancialBinding
from pib.bootstrap.conversation_execution import (
    ConversationExecution,
    ConversationRuntimeDispatcher,
    conversation_versions,
)
from pib.bootstrap.conversation_feedback import ConversationFeedback
from pib.bootstrap.execution_trace import execution_trace_service
from pib.bootstrap.focused_investigations import FocusedInvestigations, focused_versions
from pib.bootstrap.research import AuthorizedResearchTools
from pib.bootstrap.research_execution import ResearchExecution, research_versions
from pib.runtime.execution import RuntimeService
from pib.source_directory import configured_source_directory


def configure_conversations(api: Any, privacy: Any, binding: ConversationFinancialBinding) -> None:
    from pib.bootstrap.private_cloud import private_cloud_live

    if private_cloud_live():
        raise ValueError("Private basic capture does not enable brief-conversation funding")
    app, product = api.application, api.product
    specialization = getattr(app, "specialization", None)
    if product is None or product.conversations is None or product.research is None:
        raise ValueError("Conversation requires supported briefing and knowledge composition")
    model = app.model
    if not isinstance(model, LocalAcceptanceBudget) or not isinstance(
        privacy, LocalKnowledgePrivacy
    ):
        raise ValueError("Conversation requires one shared inclusive allowance and privacy policy")
    provider = model.provider
    if (
        not isinstance(provider, (DatabaseControlledModel, ScopedModel))
        or not provider.standard_pricing
        or not provider.disable_cache_writes
        or provider.model != binding.model
        or (
            isinstance(provider, DatabaseControlledModel)
            and provider.expected_provider != binding.provider
        )
    ):
        raise ValueError("Conversation requires explicitly bound Standard no-cache provider")
    research, service = product.research, product.conversations
    tools = research.rights
    if (
        not isinstance(tools, AuthorizedResearchTools)
        or tools.configuration.discovery_mode != "DISABLED"
        or not research.program.execution_supported
        or research.program.program_ref != binding.programme_ref
        or research.program.approval_ref != binding.approval_ref
        or research.program.model != binding.model
        or research.program.model_provider != binding.provider
        or research.program.input_token_price_usd != binding.input_price_usd
        or research.program.output_token_price_usd != binding.output_price_usd
        or research.program.stage != binding.stage
        or binding.expires_at > research.program.expires_at
    ):
        raise ValueError("Conversation requires exact supported programme and zero-paid-tool scope")
    if api.feedback and (
        api.feedback.configuration.approval_ref != binding.approval_ref
        or api.feedback.configuration.owner != binding.owner
        or api.feedback.configuration.ceiling_usd != binding.total_ceiling_usd
    ):
        raise ValueError("Feedback requires same explicit inclusive Cluster 6 authorization")
    output_bounds = [research.program.limits.max_output_tokens, 800]
    capacity_policy = binding.output_capacity_policy
    if research.program.limits.output_capacity_policy != capacity_policy:
        raise ValueError("Runtime and financial output capacity policies differ")
    if capacity_policy is not None:
        if binding.continuation is not None or binding.operating_limits is None:
            raise ValueError("Profile accounting requires fresh bounded admission")
        if model.output_capacity_policy not in (None, capacity_policy):
            raise ValueError("Shared model output capacity policy differs")
        model.output_capacity_policy = capacity_policy
    if api.feedback:
        if any(
            limits.output_capacity_policy != capacity_policy
            for limits in (
                api.feedback.configuration.interpretation_limits,
                api.feedback.configuration.learning_limits,
            )
        ):
            raise ValueError("Feedback Runtime and financial output capacity policies differ")
        output_bounds.extend(
            [
                api.feedback.configuration.interpretation_limits.max_output_tokens,
                api.feedback.configuration.learning_limits.max_output_tokens,
            ]
        )
    if capacity_policy is None and binding.max_output_tokens_per_call < max(output_bounds):
        raise ValueError("Bound output tariff envelope is smaller than admitted Runtime limits")
    # Schema maxima and existing Runtime limits bound the entire chain, including
    # independent privacy checks and final reviews; component allowances add no money.
    question_bound = 4 + 2 * 12
    child_bound = (
        question_bound
        + 2 * research.program.limits.max_model_calls
        + 2 * research.program.limits.max_steps
        + 4
    )
    feedback_bound = question_bound
    if api.feedback:
        feedback_bound += (
            2 * api.feedback.configuration.interpretation_limits.max_model_calls
            + 2
            + 12
            * (2 * api.feedback.configuration.learning_limits.max_model_calls + 400 + 4 * 20 + 4)
        )
    if binding.operating_limits:
        if api.feedback and (
            api.feedback.runtime.execution.model is not model
            or api.feedback.runtime.execution.privacy is not privacy
            or api.feedback.effects.learning.runtime.execution.model is not model
            or api.feedback.effects.learning.runtime.execution.privacy is not privacy
        ):
            raise ValueError(
                "Bounded study requires the same funded model/privacy in every C5 stage"
            )
        if type(privacy) is not LocalKnowledgePrivacy or (
            api.feedback
            and (
                type(api.feedback.sources.sanitizer) is not LocalKnowledgePrivacy
                or api.feedback.sources.sanitizer.model is not model
            )
        ):
            raise ValueError("Bounded study requires exact shared verbatim context privacy policy")
        if binding.provider == "openai" and (
            os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
            != "https://api.openai.com/v1"
        ):
            raise ValueError(
                "Bounded conversation study requires the quoted default OpenAI endpoint"
            )
        admitted_limits = [research.program.limits]
        if api.feedback:
            admitted_limits.extend(
                [
                    api.feedback.configuration.interpretation_limits,
                    api.feedback.configuration.learning_limits,
                ]
            )
        if any(limits.max_attempts != 1 for limits in admitted_limits):
            raise ValueError("Bounded conversation study requires single-attempt Runtime limits")
        question_bound, child_bound, feedback_bound = binding.operating_limits.call_bounds(
            research.program.limits.max_model_calls,
            research.program.limits.max_steps,
            api.feedback.configuration.interpretation_limits.max_model_calls
            if api.feedback
            else None,
            api.feedback.configuration.learning_limits.max_model_calls if api.feedback else 2,
        )
    if (
        binding.calls_per_question < question_bound
        or binding.calls_per_investigation < child_bound
        or binding.calls_per_feedback < feedback_bound
    ):
        raise ValueError("Allowance does not cover enforced full-chain schema and Runtime maxima")
    research.external_activity_only = True
    service.evidence = BriefEvidenceAccess(research.sessions, tools, app.service.authorization)
    capacity_plans = None
    if capacity_policy:
        assert binding.operating_limits is not None
        capacity_plans = binding.operating_limits.capacity_plans(
            research.program.limits.max_model_calls,
            research.program.limits.max_steps,
            api.feedback.configuration.interpretation_limits.max_model_calls
            if api.feedback
            else None,
            api.feedback.configuration.learning_limits.max_model_calls if api.feedback else 2,
        )
    finance = ConversationAllowance(model, privacy, binding, capacity_plans=capacity_plans)

    async def raw_dispatch_check(turn_ref: str) -> None:
        await service.revalidate(binding.owner, turn_ref)
        await finance.check(binding.owner, turn_ref)

    model._conversation_pre_dispatch = raw_dispatch_check
    versions = conversation_versions(app.repository.deployed_versions)
    child_versions = focused_versions(research_versions(research.program))
    if specialization is not None:
        versions = specialization.versions(versions)
        child_versions = specialization.versions(child_versions)
    children = FocusedInvestigations(
        app.database, service, research, app.runtime, child_versions, finance
    )
    feedback = ConversationFeedback(service, api.feedback, finance)
    children.feedback = feedback
    service.investigations, service.feedback = children, feedback
    if api.feedback:
        api.feedback.sources.conversation_sponsor = feedback.sponsor
        api.feedback.sources.conversation_source_check = feedback.source_check
        api.feedback.effects.learning.conversation_dispatch_guard = True
        learning = api.feedback.effects.learning.runtime.execution

        learning.conversation_dispatch_guard = feedback.learning_guard
        if binding.operating_limits:
            learning.feedback_context_check = api.feedback.sources.check_contexts
    children.sessions.source_storage_check = tools.check_stored_source
    child_operations = PostgresResearchRuntimeRepository(app.database, child_versions)
    child_operations.source_check = tools.check_stored_source
    child_execution = ResearchExecution(
        model=model,
        capabilities=PostgresCapabilities(app.database),
        operations=child_operations,
        sessions=children.sessions,
        artifacts=children.sessions.artifacts,
        canonical=PostgresCanonicalIntentRepository(app.database),
        authorization=app.service.authorization,
        tools=tools,
        source_directory=configured_source_directory(),
        telemetry=app.telemetry,
        privacy=privacy,
        focused_check=children.check,
        specialization_catalog=specialization.catalog if specialization is not None else None,
        specialization_session=(
            specialization.resolver(child_operations, app.service.authorization)
            if specialization is not None
            else None
        ),
    )
    app.runtime.register_execution_service(
        child_versions.agent_definition,
        RuntimeService(
            trace_service=execution_trace_service(app.database),
            repository=child_operations,
            execution=child_execution,
            authorization=app.service.authorization,
            telemetry=app.telemetry,
        ),
    )
    operations = PostgresRuntimeRepository(app.database, versions)
    execution = ConversationExecution(
        service,
        model,
        app.telemetry,
        operations,
        privacy,
        finance,
        input_price=binding.input_price_usd,
        output_price=binding.output_price_usd,
        handoffs=children,
        specialization_session=(
            specialization.resolver(operations, app.service.authorization)
            if specialization is not None
            else None
        ),
    )
    execution.max_outcomes = (
        binding.operating_limits.max_outcomes if binding.operating_limits else 12
    )
    execution.max_handoffs = (
        binding.operating_limits.max_handoffs if binding.operating_limits else 12
    )
    app.runtime.register_execution_service(
        versions.agent_definition,
        RuntimeService(
            trace_service=execution_trace_service(app.database),
            repository=operations,
            execution=execution,
            authorization=app.service.authorization,
            telemetry=app.telemetry,
        ),
    )
    service.dispatcher = ConversationRuntimeDispatcher(
        service, app.runtime, versions, research.program.limits, finance
    )
