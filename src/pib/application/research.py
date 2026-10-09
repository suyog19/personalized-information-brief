"""Research resource authorization at a tool boundary; no reasoning or provider selection."""

from pib.application.models import ProductError
from pib.application.ports import TrackingRepository
from pib.application.research_models import ResearchSource, ResearchView, StartResearch
from pib.core.errors import ErrorCategory, PortError
from pib.core.research import CanonicalIntentLink, ResearchAssessment
from pib.core.types import VersionEnvelope
from pib.identity.models import AuthorizationRequest, Principal
from pib.identity.ports import AuthorizationPort
from pib.persistence.ports import CanonicalIntentRepository
from pib.persistence.research import ResearchAdmission, ResearchRepository, ResearchStorageRecord
from pib.runtime.models import CancelRequest, ResourceLimits, RunRequest, RunStatus, StartRequest
from pib.runtime.policy import fail, fingerprint
from pib.runtime.ports import AgentRuntimePort


class ResearchOperationGate:
    def __init__(
        self,
        repository: ResearchRepository,
        authorization: AuthorizationPort,
        principal: Principal,
        run_ref: str,
        runtime_run_ref: str,
    ) -> None:
        self.repository, self.authorization = repository, authorization
        self.principal, self.run_ref, self.runtime_run_ref = principal, run_ref, runtime_run_ref

    async def check(self) -> None:
        decision = await self.authorization.authorize(
            AuthorizationRequest(
                principal=self.principal,
                action="pii.research.execute",
                resource_ref=self.run_ref,
            )
        )
        if not decision.allowed:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_EXECUTION_DENIED")
        await self.repository.require_live(self.principal, self.run_ref, self.runtime_run_ref)


class ResearchApplicationService:
    """Exact saved Intent admission and projection, independent of research reasoning.

    Construction is an explicit composition gate: an execution must be registered,
    and limits/version policy supplied by the server. No default live enablement.
    """

    def __init__(
        self,
        repository: ResearchRepository,
        tracking: TrackingRepository,
        canonical: CanonicalIntentRepository,
        authorization: AuthorizationPort,
        runtime: AgentRuntimePort,
        versions: VersionEnvelope,
        limits: ResourceLimits,
    ) -> None:
        self.repository, self.tracking, self.canonical = repository, tracking, canonical
        self.authorization, self.runtime = authorization, runtime
        self.versions = VersionEnvelope.model_validate_json(versions.model_dump_json())
        self.limits = ResourceLimits.model_validate_json(limits.model_dump_json())

    async def authorize(self, principal: Principal, tracking_id: str) -> None:
        decision = await self.authorization.authorize(
            AuthorizationRequest(
                principal=principal,
                action="pii.research.execute",
                resource_ref=tracking_id,
            )
        )
        if not decision.allowed:
            raise ProductError("NOT_FOUND")

    async def start(
        self,
        principal: Principal,
        tracking_id: str,
        command: StartResearch,
    ) -> ResearchView:
        command = StartResearch.model_validate_json(command.model_dump_json())
        await self.authorize(principal, tracking_id)
        tracking = await self.tracking.get(principal, tracking_id)
        if tracking is None or tracking.removed_at is not None:
            raise ProductError("NOT_FOUND")
        if command.expected_edit_token != tracking.edit_token:
            raise ProductError("CONFLICT")
        if (
            tracking.state != "saved"
            or not tracking.canonical_ref
            or not tracking.canonical_version
        ):
            raise ProductError("CONFLICT")
        conversation = tracking.start.input.get("conversation_id")
        if not isinstance(conversation, str):
            raise ProductError("UNAVAILABLE")
        canonical = await self.canonical.get_version(
            principal, conversation, tracking.canonical_version
        )
        if canonical is None or canonical.canonical_ref != tracking.canonical_ref:
            raise ProductError("CONFLICT")
        identity = fingerprint(
            [principal.model_dump(mode="json"), tracking_id, command.idempotency_key]
        )
        admission = ResearchAdmission(
            run_ref="research:" + identity,
            tracking_ref=tracking_id,
            intent=CanonicalIntentLink(
                canonical_ref=canonical.canonical_ref, canonical_version=canonical.version
            ),
            expected_edit_token=tracking.edit_token,
            runtime_run_ref="research-runtime:" + identity,
            idempotency_key=command.idempotency_key,
        )
        prior = await self.repository.record(principal, admission.run_ref)
        if prior is not None and prior.availability != "live":
            if prior.admission != admission:
                raise ProductError("CONFLICT")
            return await self.read(principal, tracking_id, admission.run_ref)
        # Persist the exact command before dispatch; replay uses this stored policy,
        # even when the application has subsequently changed deployment configuration.
        record = await self.repository.admit(principal, admission)
        request = await self.repository.start_command(principal, admission.run_ref)
        if request is None:
            request = await self.repository.save_start(
                principal,
                StartRequest(
                    agent_run_id=admission.runtime_run_ref,
                    principal=principal,
                    agent_definition=self.versions.agent_definition,
                    idempotency_key="research-start:" + identity,
                    input={
                        "research_run_ref": admission.run_ref,
                        "conversation_id": conversation,
                        "intent": admission.intent.model_dump(mode="json"),
                        "canonical_intent": canonical.model_dump(mode="json"),
                    },
                    versions=self.versions,
                    limits=self.limits,
                ),
            )
        if record.published_at is None:
            await self.dispatch(principal, record, request)
        return await self.read(principal, tracking_id, admission.run_ref)

    async def dispatch(
        self,
        principal: Principal,
        record: ResearchStorageRecord,
        request: StartRequest,
    ) -> None:
        await ResearchOperationGate(
            self.repository,
            self.authorization,
            principal,
            record.admission.run_ref,
            record.admission.runtime_run_ref,
        ).check()
        try:
            await self.runtime.start(request)
        except PortError as error:
            if error.error.category != ErrorCategory.PERSISTENCE_UNAVAILABLE:
                raise
            # Lost acknowledgement retains the admission and immutable command.
            # Runtime's outbox recovers accepted work; read can replay unaccepted work.

    async def read(self, principal: Principal, tracking_id: str, run_ref: str) -> ResearchView:
        await self.authorize(principal, tracking_id)
        record = await self.repository.record(principal, run_ref)
        if record is None or record.admission.tracking_ref != tracking_id:
            raise ProductError("NOT_FOUND")
        base = {"id": run_ref, "tracking_id": tracking_id, "intent": record.admission.intent}
        if record.availability != "live":
            return ResearchView.model_validate({**base, "state": record.availability})
        publication = await self.repository.get(principal, run_ref)
        if publication is not None:
            state = {
                ResearchAssessment.SUFFICIENT: "completed",
                ResearchAssessment.PARTIAL: "partial",
                ResearchAssessment.INCONCLUSIVE: "inconclusive",
            }[publication.outcome.assessment]
            citations = {
                ref
                for finding in publication.briefing.findings
                for ref in finding.citation_observation_refs
            }
            sources = await self.repository.observations(principal, run_ref)
            view = ResearchView.model_validate(
                {
                    **base,
                    "state": state,
                    "briefing": publication.briefing,
                    "sources": tuple(
                        ResearchSource(
                            id=source.observation_ref,
                            url=str(source.source_url),
                            title=source.source_title,
                        )
                        for source in sources
                        if source.observation_ref in citations
                    ),
                }
            )
        else:
            request = await self.repository.start_command(principal, run_ref)
            if request is None:
                return ResearchView.model_validate({**base, "state": "queued"})
            try:
                snapshot = await self.runtime.status(
                    RunRequest(principal=principal, agent_run_id=record.admission.runtime_run_ref)
                )
            except PortError as error:
                if error.error.category == ErrorCategory.PERSISTENCE_UNAVAILABLE:
                    return ResearchView.model_validate({**base, "state": "queued"})
                if error.error.code != "RUN_UNAVAILABLE":
                    raise
                await self.dispatch(principal, record, request)
                try:
                    snapshot = await self.runtime.status(
                        RunRequest(
                            principal=principal, agent_run_id=record.admission.runtime_run_ref
                        )
                    )
                except PortError as pending:
                    if (
                        pending.error.category != ErrorCategory.PERSISTENCE_UNAVAILABLE
                        and pending.error.code != "RUN_UNAVAILABLE"
                    ):
                        raise
                    return ResearchView.model_validate({**base, "state": "queued"})
            state = {
                RunStatus.CREATED: "queued",
                RunStatus.RUNNING: "researching",
                RunStatus.CANCELLED: "cancelled",
                RunStatus.FAILED: "failed",
                RunStatus.WAITING_FOR_USER: "failed",
                RunStatus.COMPLETED: "failed",
            }[snapshot.status]
            # Runtime completion without a validated publication is never a briefing.
            view = ResearchView.model_validate({**base, "state": state})
        latest = await self.repository.record(principal, run_ref)
        if latest is None:
            raise ProductError("NOT_FOUND")
        if latest.availability != "live":
            return ResearchView.model_validate({**base, "state": latest.availability})
        return view

    async def latest(self, principal: Principal, tracking_id: str) -> ResearchView | None:
        await self.authorize(principal, tracking_id)
        tracking = await self.tracking.get(principal, tracking_id)
        if tracking is None or tracking.removed_at is not None:
            raise ProductError("NOT_FOUND")
        record = await self.repository.latest(principal, tracking_id)
        return await self.read(principal, tracking_id, record.admission.run_ref) if record else None

    async def cancel(self, principal: Principal, tracking_id: str, run_ref: str) -> ResearchView:
        await self.authorize(principal, tracking_id)
        record = await self.repository.record(principal, run_ref)
        if record is None or record.admission.tracking_ref != tracking_id:
            raise ProductError("NOT_FOUND")
        await self.repository.cancel(principal, run_ref)
        try:
            snapshot = await self.runtime.status(
                RunRequest(principal=principal, agent_run_id=record.admission.runtime_run_ref)
            )
            if snapshot.status not in {RunStatus.CANCELLED, RunStatus.COMPLETED, RunStatus.FAILED}:
                await self.runtime.cancel(
                    CancelRequest(
                        principal=principal,
                        agent_run_id=snapshot.agent_run_id,
                        expected_revision=snapshot.revision,
                        idempotency_key="research-cancel:"
                        + fingerprint([run_ref, snapshot.revision]),
                    )
                )
        except PortError as error:
            if (
                error.error.category
                not in {ErrorCategory.PERSISTENCE_UNAVAILABLE, ErrorCategory.CONCURRENCY_CONFLICT}
                and error.error.code != "RUN_UNAVAILABLE"
            ):
                raise
            # Durable revocation remains authoritative; existing lifecycle reconciles.
        return await self.read(principal, tracking_id, run_ref)
