"""Conversation execution on the existing Runtime, with reference-only durable state."""

import json
from collections.abc import Awaitable, Callable
from typing import TYPE_CHECKING, Any, Protocol

from pydantic import BaseModel

from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget
from pib.adapters.model.local_model_lock import LocalModelLock
from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.agents.conversation.semantic import (
    UNDERSTANDING_VERSION,
    SelectedContext,
    conversation_output_document,
    propose,
    review_answer,
    understanding_request,
)
from pib.application.models import ProductError
from pib.application.services.conversations import (
    ConversationApplicationService,
    SubmitConversation,
)
from pib.application.user_understanding import TaskPrivacyReview
from pib.core.conversation import (
    SAFE_RESPONSES,
    AnswerReview,
    AnswerReviewInput,
    ConversationCompletion,
    ConversationEffectReceipt,
    ConversationProposal,
)
from pib.core.errors import ErrorCategory, PortError
from pib.core.types import VersionEnvelope
from pib.identity.models import Principal
from pib.memory.research_privacy import contains_research_secret_or_payment_data
from pib.memory.task_privacy import TypedTaskPrivacyReview
from pib.model.guarded import RevalidatingModel
from pib.model.models import ModelRequest, ModelResponse
from pib.model.ports import ModelPort
from pib.observability.ports import TelemetryPort
from pib.persistence.conversations import ConversationThread
from pib.persistence.models import ConversationEvidence
from pib.runtime.execution import Intake, StepResult
from pib.runtime.model import DurableModelGateway
from pib.runtime.models import (
    CancelRequest,
    ResourceLimits,
    ResumeRequest,
    RunRequest,
    StartRequest,
)
from pib.runtime.policy import fail, fingerprint
from pib.runtime.ports import AgentRuntimePort
from pib.runtime.records import AgentRunRecord
from pib.specialization.consumption import selection_privacy_document

if TYPE_CHECKING:
    from pib.specialization.consumption import SpecializationSession


class ConversationFinancialAdmission(Protocol):
    async def admit(self, principal: Principal, turn_ref: str, mode: str) -> None: ...
    async def check(self, principal: Principal, turn_ref: str) -> None: ...
    async def complete(self, principal: Principal, turn_ref: str) -> None: ...


class ConversationHandoffs(Protocol):
    async def execute(
        self,
        principal: Principal,
        turn_ref: str,
        proposal: Any,
        context: SelectedContext,
    ) -> tuple[ConversationEffectReceipt, ...]: ...


def conversation_versions(base: VersionEnvelope) -> VersionEnvelope:
    return VersionEnvelope.model_validate(
        {
            **base.model_dump(),
            "agent_definition": "conversation-intelligence-v0.1",
            "agent_contract": "conversation-outcome-v0.1",
            "prompt": UNDERSTANDING_VERSION,
            "schema_version": "conversation-completion-v0.2",
            "semantic_policy": "conversation-answer-review-v0.1",
            "capability_versions": {
                "conversation-context": "v0.1",
                "answer-review": "v0.1",
                "task-privacy": "v0.2",
            },
        }
    )


class ConversationExecution:
    def __init__(
        self,
        service: ConversationApplicationService,
        model: ModelPort,
        telemetry: TelemetryPort,
        operations: PostgresRuntimeRepository,
        privacy: TaskPrivacyReview,
        finance: ConversationFinancialAdmission,
        *,
        input_price: float,
        output_price: float,
        handoffs: ConversationHandoffs | None = None,
        max_outcomes: int = 12,
        max_handoffs: int = 12,
        specialization_session: (
            Callable[[Principal, str], Awaitable["SpecializationSession | None"]] | None
        ) = None,
    ) -> None:
        self.service, self.model, self.operations = service, model, operations
        self.telemetry, self.privacy, self.finance = telemetry, privacy, finance
        self.input_price, self.output_price = input_price, output_price
        self.handoffs = handoffs
        self.max_outcomes, self.max_handoffs = max_outcomes, max_handoffs
        self.specialization_session = specialization_session

    async def prepare_start(self, request: StartRequest) -> Intake:
        turn_ref = request.input.get("turn_ref")
        if not isinstance(turn_ref, str):
            raise fail(ErrorCategory.INVALID_OPERATION, "CONVERSATION_REFERENCE_REQUIRED")
        work = await self.service.repository.execution(request.principal, turn_ref)
        if StartRequest.model_validate(work["request"]) != request:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "CONVERSATION_ADMISSION_REQUIRED")
        await self.service.revalidate(request.principal, turn_ref)
        if work["state"] != "COMPLETED":
            await self.finance.check(request.principal, turn_ref)
        return Intake(
            conversation_id="conversation:" + work["thread_ref"],
            evidence=ConversationEvidence(
                evidence_ref="conversation-command:" + turn_ref,
                conversation_id="conversation:" + work["thread_ref"],
                original_expression="Admitted conversation references only",
                role="system",
            ),
            working_state={"turn_ref": turn_ref},
        )

    async def prepare_resume(self, record: AgentRunRecord, request: ResumeRequest) -> Intake:
        raise fail(ErrorCategory.INVALID_OPERATION, "CONVERSATION_NEW_TURN_REQUIRED")

    def step_identity(self, record: AgentRunRecord) -> str:
        return "conversation:" + str(record.working_state["turn_ref"])

    async def step(self, record: AgentRunRecord) -> StepResult:
        from pib.model.guarded import model_dispatch_scope

        async def guard() -> None:
            ref = str(record.working_state["turn_ref"])
            await self.service.revalidate(record.principal, ref)
            await self.finance.check(record.principal, ref)

        async with model_dispatch_scope(guard):
            return await self._step(record)

    async def _step(self, record: AgentRunRecord) -> StepResult:
        principal, ref = record.principal, str(record.working_state["turn_ref"])

        async def check() -> None:
            await self.service.revalidate(principal, ref)
            await self.finance.check(principal, ref)

        try:
            await self.service.revalidate(principal, ref)
            existing = await self.service.repository.artifact(principal, ref, "RESPONSE")
            if existing:
                recovered = ConversationCompletion.model_validate(existing)
                await self.service.repository.set_state(principal, ref, "COMPLETED")
                if not any(e.status == "PENDING" for e in recovered.effects):
                    await self.finance.complete(principal, ref)
                return StepResult(working_state={"turn_ref": ref}, result_ref="conversation:" + ref)
            await check()
            await self.service.repository.set_state(principal, ref, "RUNNING")
            work = await self.service.repository.execution(principal, ref)
            saved = await self.service.repository.artifact(principal, ref, "CONTEXT")
            context = (
                SelectedContext.model_validate(saved)
                if saved
                else await self.service.context(principal, ref)
            )
            if saved:
                context = await self.service.attest_context(principal, ref, context)
            if not saved:
                await self.service.repository.store_artifact(
                    principal, ref, "CONTEXT", context.model_dump(mode="json"), context.manifest
                )
            # Original expression is never replaced by a model-generated summary.
            question = work["expression"]
            if isinstance(self.model, LocalAcceptanceBudget):
                self.model.preflight_bounds(
                    understanding_request(
                        question,
                        context,
                        operation_ref=self.step_identity(record),
                        max_output_tokens=record.limits.max_output_tokens,
                        max_outcomes=self.max_outcomes,
                        max_handoffs=self.max_handoffs,
                    ),
                    ConversationProposal,
                )
            if not await self.privacy.permit_task_output(principal, question):
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "CONVERSATION_INGRESS_DENIED")
            if not (
                await self.privacy.permit_task_context(principal, context._privacy_document)
                if isinstance(self.privacy, TypedTaskPrivacyReview)
                and context._privacy_document is not None
                else await self.privacy.permit_task_output(principal, context.model_dump_json())
            ):
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "CONVERSATION_CONTEXT_DENIED")

            async def screen_typed(
                request: ModelRequest, response: ModelResponse, output_type: type[BaseModel]
            ) -> None:
                selection = selection_privacy_document(request, response, output_type)
                if selection is not None:
                    permitted = (
                        await self.privacy.permit_task_context(principal, selection)
                        if isinstance(self.privacy, TypedTaskPrivacyReview)
                        else await self.privacy.permit_task_output(
                            principal, selection.projected_json
                        )
                    )
                elif isinstance(self.privacy, TypedTaskPrivacyReview):
                    target_hash = None
                    if output_type is AnswerReview:
                        target = AnswerReviewInput.model_validate(
                            json.loads(request.input_json)["target"]
                        )
                        target_hash = target.digest
                    document = conversation_output_document(
                        output_type, response.output, context, target_hash
                    )
                    permitted = await self.privacy.permit_task_context(principal, document)
                else:
                    permitted = not contains_research_secret_or_payment_data(
                        response.output
                    ) and await self.privacy.permit_task_output(
                        principal, json.dumps(response.output)
                    )
                if not permitted:
                    raise fail(ErrorCategory.AUTHORIZATION_DENIED, "CONVERSATION_OUTPUT_DENIED")

            model = DurableModelGateway(
                provider=RevalidatingModel(self.model, check, typed_screen=screen_typed),
                repository=self.operations,
                principal=principal,
                agent_run_id=record.snapshot.agent_run_id,
                conversation_id=record.conversation_id,
                versions=record.snapshot.versions,
                telemetry=self.telemetry,
                timeout_seconds=record.limits.operation_timeout_seconds,
                output_capacity_policy=record.limits.output_capacity_policy,
                input_token_price_usd=self.input_price,
                output_token_price_usd=self.output_price,
            )
            specialization = (
                await self.specialization_session(principal, record.snapshot.agent_run_id)
                if self.specialization_session is not None
                else None
            )
            author_model = (
                specialization.model(
                    model, responsibility="understand-need", task_scope="conversation"
                )
                if specialization is not None
                else model
            )
            evaluator_model = (
                specialization.model(
                    model,
                    responsibility="understand-need",
                    task_scope="conversation-evaluation",
                    evaluator=True,
                )
                if specialization is not None
                else model
            )
            proposal = await propose(
                author_model,
                question,
                context,
                operation_ref=self.step_identity(record),
                revalidate=check,
                max_output_tokens=record.limits.max_output_tokens,
                max_outcomes=self.max_outcomes,
                max_handoffs=self.max_handoffs,
            )
            review_context = SelectedContext(
                manifest=context.manifest.model_copy(update={"purpose": "ANSWER_REVIEW"}),
                content=context.content,
            )
            if context._privacy_document is not None:
                from dataclasses import replace

                review_context._privacy_document = replace(
                    context._privacy_document,
                    source_fingerprint=fingerprint(review_context.model_dump(mode="json")),
                )
            reviews, fixed = {}, {}
            receipt_hashes = tuple(
                e.content_sha256
                for e in context.manifest.entries
                if e.information_class == "OWNER_RECEIPT"
            )
            for outcome in proposal.outcomes:
                if outcome.text is None:
                    continue
                if (
                    outcome.kind == "ACKNOWLEDGMENT"
                    and not outcome.claims
                    and outcome.text == SAFE_RESPONSES["ACKNOWLEDGED"]
                ):
                    fixed[outcome.outcome_ref] = "ACKNOWLEDGED"
                    continue
                target = AnswerReviewInput(
                    original_question=question,
                    manifest=review_context.manifest,
                    outcome=outcome,
                    receipt_fingerprints=receipt_hashes,
                )
                reviews[outcome.outcome_ref] = await review_answer(
                    evaluator_model,
                    target,
                    review_context,
                    operation_ref=self.step_identity(record),
                    revalidate=check,
                    max_output_tokens=record.limits.max_output_tokens,
                )
                if isinstance(self.model, LocalAcceptanceBudget) and not target.accepted(
                    reviews[outcome.outcome_ref]
                ):
                    if await self.model.stop_campaign("SEMANTIC_VETO"):
                        raise fail(ErrorCategory.INVALID_OPERATION, "CONVERSATION_REVIEW_VETO")
            effects = (
                await self.handoffs.execute(principal, ref, proposal, context)
                if self.handoffs
                else tuple(
                    ConversationEffectReceipt(
                        proposal_ref=p.proposal_ref,
                        capability=p.capability,
                        status="UNSUPPORTED",
                        owner_operation_ref=None,
                        result_ref=None,
                        reason_code="OWNER_INTEGRATION_UNAVAILABLE",
                    )
                    for p in proposal.handoffs
                )
            )
            completion = ConversationCompletion(
                original_question=question,
                manifest=context.manifest,
                proposal=proposal,
                review_manifest=review_context.manifest if reviews else None,
                reviews=reviews,
                fixed_codes=fixed,
                effects=effects,
            )
            await check()
            await self.service.repository.store_artifact(
                principal, ref, "RESPONSE", completion.model_dump(mode="json"), context.manifest
            )
            await self.service.repository.set_state(principal, ref, "COMPLETED")
            if not any(e.status == "PENDING" for e in effects):
                await self.finance.complete(principal, ref)
            return StepResult(working_state={"turn_ref": ref}, result_ref="conversation:" + ref)
        except (ProductError, ValueError) as error:
            if isinstance(self.model, LocalAcceptanceBudget):
                await self.model.stop_campaign("EXECUTION_FAILED")
            await self.service.repository.set_state(principal, ref, "FAILED")
            raise fail(ErrorCategory.INVALID_OPERATION, "CONVERSATION_UNAVAILABLE") from error
        except PortError:
            if isinstance(self.model, LocalAcceptanceBudget):
                await self.model.stop_campaign("EXECUTION_FAILED")
            await self.service.repository.set_state(principal, ref, "FAILED")
            raise


async def settle_activity(
    service: ConversationApplicationService, finance: Any, principal: Principal, turn_ref: str
) -> None:
    """A child cannot close its sponsor while the originating Runtime still runs."""
    database = getattr(service.repository, "database", None)
    if database is None:
        return
    from pib.adapters.postgres.database import owner_scope

    async with database.transaction() as cx:
        terminal = await (
            await cx.execute(
                "SELECT 1 FROM pii.conversation_executions e JOIN pii.runs r "
                "ON r.owner_scope=e.owner_scope AND r.run_id=e.run_ref "
                "WHERE e.owner_scope=%s AND e.turn_ref=%s "
                "AND r.status IN ('COMPLETED','FAILED','CANCELLED')",
                (owner_scope(principal), turn_ref),
            )
        ).fetchone()
    if terminal:
        await finance.complete(principal, turn_ref)


class ConversationRuntimeDispatcher:
    def __init__(
        self,
        service: ConversationApplicationService,
        runtime: AgentRuntimePort,
        versions: VersionEnvelope,
        limits: ResourceLimits,
        finance: ConversationFinancialAdmission,
    ) -> None:
        self.service, self.runtime, self.versions, self.limits = service, runtime, versions, limits
        self.finance = finance
        self._submission_lock = LocalModelLock()

    async def submit(
        self, principal: Principal, thread: ConversationThread, command: SubmitConversation
    ) -> None:
        async with self._submission_lock:
            await self._submit_locked(principal, thread, command)

    async def _submit_locked(
        self, principal: Principal, thread: ConversationThread, command: SubmitConversation
    ) -> None:
        ref = (
            "ctn_"
            + fingerprint([thread.fence.owner_scope, thread.thread_ref, command.idempotency_key])[
                :32
            ]
        )
        request = StartRequest(
            agent_run_id="conversation-runtime:" + ref,
            principal=principal,
            agent_definition=self.versions.agent_definition,
            idempotency_key="conversation:" + ref,
            versions=self.versions,
            limits=self.limits,
            input={
                "turn_ref": ref,
                "thread_ref": thread.thread_ref,
                "tracking_ref": thread.fence.tracking_ref,
                "brief_ref": thread.fence.brief_ref,
            },
        )
        # Inclusive financial admission precedes any potential privacy/model dispatch.
        await self.finance.admit(principal, ref, command.mode)
        try:
            await self.service.repository.append(
                principal,
                thread.fence.tracking_ref,
                thread.fence.brief_ref,
                thread.thread_ref,
                command.idempotency_key,
                command.expected_revision,
                command.expression,
                request=request,
                mode=command.mode,
                historical_authorized=command.historical_authorized,
            )
        except ProductError:
            # A failed CAS can reject an unpaid activity. Never clear an admitted
            # run or a provider reservation whose execution outcome is uncertain.
            database = getattr(self.service.repository, "database", None)
            if database is not None and hasattr(self.finance, "abandon_unstarted"):
                async with database.transaction() as cx:
                    admitted = await (
                        await cx.execute(
                            "SELECT 1 FROM pii.conversation_executions WHERE "
                            "owner_scope=%s AND turn_ref=%s",
                            (thread.fence.owner_scope, ref),
                        )
                    ).fetchone()
                if admitted is None:
                    await self.finance.abandon_unstarted(principal, ref)
            raise
        await self.reconcile(principal, ref)

    async def reconcile(self, principal: Principal, turn_ref: str) -> None:
        work = await self.service.repository.execution(principal, turn_ref)
        if work["state"] in {"ADMITTED", "RUNNING"}:
            await self.service.revalidate(principal, turn_ref)
            snapshot = await self.runtime.start(StartRequest.model_validate(work["request"]))
            if snapshot.status in {"FAILED", "CANCELLED"}:
                await self.service.repository.set_state(principal, turn_ref, snapshot.status)

    async def cancel(self, principal: Principal, turn_ref: str) -> None:
        if self.service.investigations and await self.service.investigations.cancel(
            principal, turn_ref
        ):
            return
        work = await self.service.repository.execution(principal, turn_ref)
        snapshot = await self.runtime.status(
            RunRequest(principal=principal, agent_run_id=work["run_ref"])
        )
        # Local fence precedes external cancellation; loss of acknowledgment cannot
        # permit another paid action or release, while accounting receipts survive.
        await self.service.repository.set_state(principal, turn_ref, "CANCELLED")
        await self.runtime.cancel(
            CancelRequest(
                principal=principal,
                agent_run_id=work["run_ref"],
                expected_revision=snapshot.revision,
                idempotency_key="conversation-cancel:" + turn_ref,
            )
        )
