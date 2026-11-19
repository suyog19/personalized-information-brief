from pib.application.knowledge_capability import AuthorizedKnowledgeCapability
from pib.application.models import (
    AnswerTracking,
    ChangeCommand,
    CreateTracking,
    ProductError,
    ResponseCommand,
    TrackingList,
    TrackingRecord,
    TrackingSummary,
    TrackingView,
)
from pib.application.orchestration.service import ApplicationOrchestrator
from pib.application.ports import FormationProjectionPort, TrackingRepository
from pib.application.presentation.service import IntentPresentationService
from pib.core.errors import ErrorCategory, PortError
from pib.identity.models import Principal
from pib.memory.technical_privacy import contains_obvious_secret_or_payment_data
from pib.memory.user_knowledge import KnowledgeDenied
from pib.runtime.models import HumanInputResponse, ResumeRequest
from pib.runtime.policy import fingerprint


class TrackingService:
    def __init__(
        self,
        repository: TrackingRepository,
        orchestrator: ApplicationOrchestrator,
        projection: FormationProjectionPort,
        presentation: IntentPresentationService,
        knowledge: AuthorizedKnowledgeCapability | None = None,
    ) -> None:
        self.knowledge = knowledge
        self.repository = repository
        self.orchestrator = orchestrator
        self.projection = projection
        self.presentation = presentation
        self.presentation_cursor: str | None = None

    async def owned(self, principal: Principal, identity: str) -> TrackingRecord:
        record = await self.repository.get(principal, identity)
        if record is None:
            raise ProductError("NOT_FOUND")
        return record

    async def learning_generation(self, principal: Principal) -> int | None:
        """Optional learning never blocks the primary task during policy outages.

        Consent and authorization come from the owner, never the task payload.
        Persist a current generation; dispatch and commit revalidate it later.
        """
        if self.knowledge is None:
            return None
        try:
            await self.knowledge._authorize(principal, "pii.knowledge.learn", "knowledge:owner")
            repo = self.knowledge.service.repository
            before = await repo.generation(principal)
            if not (await repo.controls(principal)).learning_enabled:
                return None
            return before if before == await repo.generation(principal) else None
        except (PortError, KnowledgeDenied):
            return None

    async def create(self, principal: Principal, command: CreateTracking) -> TrackingView:
        record = self.orchestrator.create_record(
            principal, command.message, versions=await self.orchestrator.current_versions()
        )
        record = record.model_copy(
            update={"learning_generation": await self.learning_generation(principal)}
        )
        # Persist the immutable admission before external dispatch. GET safely
        # reconciles lost acknowledgements through existing Runtime idempotency.
        await self.repository.create(record)
        try:
            await self.orchestrator.start(record)
            await self.repository.admitted(principal, record.id, record.start.agent_run_id)
        except PortError as error:
            if error.error.category != ErrorCategory.PERSISTENCE_UNAVAILABLE:
                raise
            # Admission may already have succeeded. Preserve the resource ID so
            # polling can replay this exact immutable command after recovery.
        return TrackingView(id=record.id, state="working")

    async def current(self, principal: Principal, identity: str) -> TrackingView:
        record = await self.owned(principal, identity)
        if record.state == "saved" and record.canonical_ref and record.canonical_version:
            view = await self.projection.saved(
                record, record.canonical_ref, record.canonical_version
            )
            latest = await self.owned(principal, identity)
            if latest.edit_token != record.edit_token:
                raise ProductError("CONFLICT")
            return view
        if not record.admitted:
            await self.orchestrator.start(record)
            await self.repository.admitted(principal, identity, record.start.agent_run_id)
        for command in await self.repository.pending(principal, identity):
            await self.orchestrator.resume(command.request)
            await self.repository.dispatched(command)
        snapshot = await self.orchestrator.status(record)
        view = await self.projection.view(record, snapshot)
        ref, version = None, None
        if snapshot.status == "COMPLETED" and snapshot.result_ref:
            ref, raw_version = snapshot.result_ref.rsplit("@", 1)
            version = int(raw_version)
        await self.repository.project(
            principal,
            identity,
            TrackingView(id=identity, state="saved") if ref else view,
            ref,
            version,
            snapshot.revision,
            run_id=record.start.agent_run_id,
        )
        latest = await self.owned(principal, identity)
        if latest.start.agent_run_id != record.start.agent_run_id:
            raise ProductError("CONFLICT")
        return view

    async def list(self, principal: Principal) -> TrackingList:
        items = []
        for record in await self.repository.list(principal):
            try:
                view = await self.current(principal, record.id)
                items.append(
                    TrackingSummary(
                        id=view.id,
                        state=view.state,
                        title=view.title,
                        summary=view.description,
                        message=view.message,
                        recovery=view.recovery,
                        frequency_label=view.frequency_label,
                        details=view.details,
                        unresolved_information=view.unresolved_information,
                    )
                )
            except ProductError as error:
                if error.code != "NOT_FOUND":
                    raise
        return TrackingList(items=tuple(items))

    async def read(self, principal: Principal, identity: str) -> tuple[TrackingView, str]:
        record = await self.owned(principal, identity)
        view = await self.current(principal, identity)
        latest = await self.owned(principal, identity)
        if record.edit_token != latest.edit_token:
            raise ProductError("CONFLICT")
        return view, record.edit_token

    async def change(
        self, principal: Principal, identity: str, message: CreateTracking, expected_token: str
    ) -> TrackingView:
        record = await self.owned(principal, identity)
        if record.state == "error":
            snapshot = await self.orchestrator.status(record)
            view = await self.projection.view(record, snapshot)
            if view.recovery is None or "edit_request" not in view.recovery.actions:
                raise ProductError("CONFLICT")
            if snapshot.usage.reserved_tokens or snapshot.usage.reserved_cost_usd:
                raise ProductError("CONFLICT")
        changed = self.orchestrator.change_record(
            record, message.message, versions=await self.orchestrator.current_versions()
        )
        if record.state == "error":
            refs = await self.projection.continuation_refs(record)
            changed = changed.model_copy(
                update={
                    "start": changed.start.model_copy(
                        update={
                            "input": {
                                **changed.start.input,
                                "conversation_evidence_refs": list(refs),
                            },
                        }
                    )
                }
            )
        changed = changed.model_copy(
            update={"learning_generation": await self.learning_generation(principal)}
        )
        command = ChangeCommand(
            tracking_id=identity,
            expected_token=expected_token,
            message_fingerprint=fingerprint(message.model_dump(mode="json")),
            record=changed,
        )
        accepted = await self.repository.change(principal, command)
        if not accepted.admitted:
            await self.orchestrator.start(accepted)
            await self.repository.admitted(principal, identity, accepted.start.agent_run_id)
        return await self.current(principal, identity)

    async def remove(self, principal: Principal, identity: str) -> None:
        # Freeze the current execution and close product access before dispatch.
        # The tombstone is also the durable command; incomplete DELETE can replay.
        record = await self.repository.remove(principal, identity)
        await self.orchestrator.cancel(record)
        await self.repository.complete_removal(record)

    async def reconcile_removals(self) -> None:
        for record in await self.repository.pending_removals():
            try:
                await self.orchestrator.cancel(record)
                await self.repository.complete_removal(record)
            except (PortError, ProductError):
                # Keep the command for a later pass, without blocking other owners.
                continue

    async def reconcile_presentations(self) -> None:
        """Reconcile canonical completion and lazily backfill, outside GET/list.

        A paginated sweep avoids starvation by already-presented historical rows.
        Canonical and product acceptance are durable before paid presentation work.
        """
        records = await self.repository.presentation_records(self.presentation_cursor)
        self.presentation_cursor = records[-1].id if records else None
        for record in records:
            principal = record.start.principal
            try:
                await self.current(principal, record.id)
                latest = await self.owned(principal, record.id)
                if latest.state == "saved" and latest.canonical_ref and latest.canonical_version:
                    await self.presentation.ensure(
                        principal,
                        str(latest.start.input["conversation_id"]),
                        latest.canonical_ref,
                        latest.canonical_version,
                        tracking_ref=latest.id,
                    )
            except (PortError, ProductError, ValueError):
                # Acceptance survives presentation outages/removal/edit races.
                continue

    async def respond(
        self,
        principal: Principal,
        identity: str,
        answer: AnswerTracking,
    ) -> TrackingView:
        if answer.message is not None and contains_obvious_secret_or_payment_data(answer.message):
            raise ProductError("INVALID_REQUEST")
        record = await self.owned(principal, identity)
        digest = fingerprint(answer.model_dump(mode="json"))
        prior = await self.repository.response(principal, identity, answer.question_id)
        if prior is not None:
            if prior.request.agent_run_id != record.start.agent_run_id:
                raise ProductError("CONFLICT")
            if prior.answer_fingerprint != digest:
                raise ProductError("CONFLICT")
            if not prior.dispatched:
                await self.orchestrator.resume(prior.request)
                await self.repository.dispatched(prior)
            return await self.current(principal, identity)
        snapshot = await self.orchestrator.status(record)
        view = await self.projection.view(record, snapshot)
        question, pending = view.question, snapshot.pending_input
        if question is None or pending is None or question.id != answer.question_id:
            raise ProductError("CONFLICT")
        selected = (answer.option_id,) if answer.option_id else answer.option_ids
        labels = {option.id: option.label for option in question.options}
        if (
            not set(selected).issubset(labels)
            or (len(selected) > 1 and not question.multiple)
            or (answer.message is not None and not question.allow_text)
            or (answer.skip and not question.allow_skip)
        ):
            raise ProductError("INVALID_REQUEST")
        # Option IDs are scoped to this question and generated in the same order
        # as the exact candidate refs. No semantic answer is invented here.
        candidates = pending.payload.get("candidate_refs", [])
        if not isinstance(candidates, list) or len(candidates) != len(question.options):
            raise ProductError("UNAVAILABLE")
        mapping = dict(zip(labels, candidates, strict=True))
        evidence_ref = "response:" + fingerprint([identity, question.id, digest])
        request = ResumeRequest(
            agent_run_id=record.start.agent_run_id,
            principal=principal,
            idempotency_key="answer:" + question.id,
            expected_revision=snapshot.revision,
            expected_versions=snapshot.versions,
            response=HumanInputResponse(
                interaction_ref=pending.interaction_ref,
                evidence_ref=evidence_ref,
                input_schema_version=pending.input_schema_version,
                payload={
                    "kind": "STRUCTURED_RESPONSE",
                    "evidence_ref": evidence_ref,
                    "original_expression": answer.message
                    or ("Skip" if answer.skip else "; ".join(labels[key] for key in selected)),
                    "selected_candidate_refs": [mapping[key] for key in selected],
                    "skipped": answer.skip,
                },
            ),
        )
        command = await self.repository.reserve_response(
            ResponseCommand(
                tracking_id=identity,
                question_id=question.id,
                answer_fingerprint=digest,
                request=request,
            )
        )
        await self.orchestrator.resume(command.request)
        await self.repository.dispatched(command)
        return TrackingView(id=identity, state="working")
