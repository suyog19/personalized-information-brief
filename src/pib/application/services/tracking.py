from pib.application.models import (
    AnswerTracking,
    CreateTracking,
    ProductError,
    ResponseCommand,
    TrackingRecord,
    TrackingView,
)
from pib.application.orchestration.service import ApplicationOrchestrator
from pib.application.ports import FormationProjectionPort, TrackingRepository
from pib.core.errors import ErrorCategory, PortError
from pib.identity.models import Principal
from pib.runtime.models import HumanInputResponse, ResumeRequest
from pib.runtime.policy import fingerprint


class TrackingService:
    def __init__(
        self,
        repository: TrackingRepository,
        orchestrator: ApplicationOrchestrator,
        projection: FormationProjectionPort,
    ) -> None:
        self.repository = repository
        self.orchestrator = orchestrator
        self.projection = projection

    async def owned(self, principal: Principal, identity: str) -> TrackingRecord:
        record = await self.repository.get(principal, identity)
        if record is None:
            raise ProductError("NOT_FOUND")
        return record

    async def create(self, principal: Principal, command: CreateTracking) -> TrackingView:
        record = self.orchestrator.create_record(principal, command.message)
        # Persist the immutable admission before external dispatch. GET safely
        # reconciles lost acknowledgements through existing Runtime idempotency.
        await self.repository.create(record)
        try:
            await self.orchestrator.start(record)
            await self.repository.admitted(principal, record.id)
        except PortError as error:
            if error.error.category != ErrorCategory.PERSISTENCE_UNAVAILABLE:
                raise
            # Admission may already have succeeded. Preserve the resource ID so
            # polling can replay this exact immutable command after recovery.
        return TrackingView(id=record.id, state="working")

    async def current(self, principal: Principal, identity: str) -> TrackingView:
        record = await self.owned(principal, identity)
        if not record.admitted:
            await self.orchestrator.start(record)
            await self.repository.admitted(principal, identity)
        for command in await self.repository.pending(principal, identity):
            await self.orchestrator.resume(command.request)
            await self.repository.dispatched(command)
        snapshot = await self.orchestrator.status(record)
        view = await self.projection.view(record, snapshot)
        ref, version = None, None
        if view.state == "saved" and snapshot.result_ref:
            ref, raw_version = snapshot.result_ref.rsplit("@", 1)
            version = int(raw_version)
        await self.repository.project(principal, identity, view, ref, version, snapshot.revision)
        return view

    async def respond(
        self,
        principal: Principal,
        identity: str,
        answer: AnswerTracking,
    ) -> TrackingView:
        record = await self.owned(principal, identity)
        digest = fingerprint(answer.model_dump(mode="json"))
        prior = await self.repository.response(principal, identity, answer.question_id)
        if prior is not None:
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
