"""Application-owned recurring lifecycle. Semantic proposals never mutate intent."""

from datetime import datetime
from typing import Any, Literal, Protocol

from pydantic import AwareDatetime

from pib.application.capabilities import CapabilityReader, DisabledCapabilities
from pib.application.models import ProductError, TrackingRecord
from pib.application.ports import TrackingRepository
from pib.application.services.research import ResearchApplicationService, research_start_fingerprint
from pib.core.errors import ErrorCategory, PortError
from pib.core.fulfilment import (
    DEMO_FULFILMENT_VERSION,
    FULFILMENT_VERSION,
    AcceptedFulfilmentPlan,
    ExecutableRecurrence,
    fulfilment_capabilities,
    fulfilment_proposal_type,
)
from pib.core.intent_semantics import Authority, Lifecycle
from pib.core.types import Contract
from pib.identity.models import AuthorizationRequest, Principal
from pib.identity.ports import AuthorizationPort
from pib.persistence.ports import CanonicalIntentRepository
from pib.persistence.research_execution import utc_now
from pib.runtime.policy import fingerprint


class MonitoringSchedule(Contract):
    schedule_ref: str
    configuration_ref: str | None = None
    tracking_ref: str
    edit_token: str
    canonical_ref: str
    canonical_version: int
    version: str = FULFILMENT_VERSION
    status: Literal[
        "ASSESSING",
        "ACTIVE",
        "PAUSED",
        "BLOCKED",
        "UNSUPPORTED",
        "EXPIRED",
        "COMPLETED",
        "SUPERSEDED",
    ]
    reason: str
    plan_run_ref: str | None = None
    plan_fingerprint: str | None = None
    plan_ref: str | None = None
    assessment_generation: int = 0
    recurrence: ExecutableRecurrence | None = None
    next_due: AwareDatetime | None = None
    created_at: AwareDatetime


class MonitoringRepository(Protocol):
    async def accept_plan(
        self, principal: Principal, schedule: MonitoringSchedule, plan: AcceptedFulfilmentPlan
    ) -> MonitoringSchedule: ...
    async def accepted_plan(
        self, principal: Principal, schedule: MonitoringSchedule
    ) -> AcceptedFulfilmentPlan | None: ...
    async def records(self, after: str) -> tuple[TrackingRecord, ...]: ...
    async def current(self, principal: Principal, identity: str) -> MonitoringSchedule | None: ...
    async def save(
        self, principal: Principal, schedule: MonitoringSchedule
    ) -> MonitoringSchedule: ...
    async def transition(
        self, principal: Principal, schedule: MonitoringSchedule, status: str, reason: str
    ) -> MonitoringSchedule: ...
    async def due(
        self, principal: Principal, schedule: MonitoringSchedule, now: datetime
    ) -> dict[str, Any] | None: ...
    async def outcome(
        self,
        principal: Principal,
        occurrence: str,
        status: str,
        decision: str,
        run_ref: str | None = None,
    ) -> None: ...

    async def attempt(
        self,
        principal: Principal,
        occurrence: str,
        expected_run_ref: str | None = None,
        expected_runtime_ref: str | None = None,
    ) -> bool: ...
    async def history(
        self, principal: Principal, identity: str, *, before: str | None = None
    ) -> dict[str, Any]: ...


class FulfilmentService:
    def __init__(
        self,
        repository: MonitoringRepository,
        tracking: TrackingRepository,
        canonical: CanonicalIntentRepository,
        authorization: AuthorizationPort,
        research: ResearchApplicationService | None,
        capabilities: CapabilityReader | None = None,
        *,
        demo_cadence: bool = False,
        assessment_only: bool = False,
    ) -> None:
        self.capabilities = capabilities or DisabledCapabilities()
        self.demo_cadence = demo_cadence
        self.assessment_only = assessment_only
        self.repository, self.tracking, self.canonical = repository, tracking, canonical
        self.authorization, self.research = authorization, research
        self.cursor = ""

    async def executable_plan(
        self, principal: Principal, schedule: MonitoringSchedule
    ) -> AcceptedFulfilmentPlan | None:
        plan = await self.repository.accepted_plan(principal, schedule)
        research = self.research
        if plan is None or research is None:
            return None
        if (
            plan.valid_until <= utc_now()
            or schedule.version == DEMO_FULFILMENT_VERSION
            and not self.demo_cadence
            or plan.program_fingerprint != fingerprint(research.program.model_dump(mode="json"))
            or not set(plan.required_capabilities).issubset(
                fulfilment_capabilities(
                    brief_composition=(await self.capabilities.current()).enable_brief_composition
                ).available_capabilities
            )
            or not await research.available(principal, schedule.tracking_ref)
        ):
            return None
        try:
            versions = await research.current_versions()
        except PortError as error:
            if error.error.category == ErrorCategory.VERSION_INCOMPATIBLE:
                return None
            raise
        if plan.research_versions_fingerprint != fingerprint(versions.model_dump(mode="json")):
            return None
        return plan

    async def owned(self, principal: Principal, identity: str) -> TrackingRecord:
        record = await self.tracking.get(principal, identity)
        allowed = await self.authorization.authorize(
            AuthorizationRequest(
                principal=principal, action="pii.context.read", resource_ref=identity
            )
        )
        if record is None or not allowed.allowed:
            raise ProductError("NOT_FOUND")
        return record

    async def reconcile(self, record: TrackingRecord) -> None:
        principal, identity = record.start.principal, record.id
        record = await self.owned(principal, identity)
        if record.state != "saved" or record.canonical_version is None:
            return
        intent = await self.canonical.get_version(
            principal, str(record.start.input["conversation_id"]), record.canonical_version
        )
        if intent is None or intent.canonical_ref != record.canonical_ref:
            raise ProductError("CONFLICT")
        payload = intent.semantic_payload
        if payload.lifecycle not in {Lifecycle.RECURRING, Lifecycle.BOUNDED}:
            return
        if (
            not self.assessment_only
            and not (await self.capabilities.current()).enable_recurring_monitoring
        ):
            return
        research = self.research
        programme = research.program.model_dump(mode="json") if research else None
        key = (
            "sch_"
            + fingerprint(
                [
                    principal.model_dump(mode="json"),
                    identity,
                    record.edit_token,
                    intent.canonical_ref,
                    intent.version,
                    programme,
                    research.versions.model_dump(mode="json") if research else None,
                    FULFILMENT_VERSION,
                ]
            )[:32]
        )
        schedule = await self.repository.current(principal, identity)
        if (
            schedule is not None
            and schedule.recurrence
            and schedule.recurrence.expires_at
            and schedule.recurrence.expires_at <= utc_now()
            and schedule.status not in {"COMPLETED", "SUPERSEDED"}
        ):
            if schedule.status != "EXPIRED":
                schedule = await self.repository.transition(
                    principal, schedule, "EXPIRED", "The accepted monitoring period has ended."
                )
            # Expiry cancels live work first; bounded sweeps still record all
            # older missed occurrences without dispatching a backlog.
            await self.repository.due(principal, schedule, utc_now())
            return
        configuration_ref = key
        if schedule is None or (schedule.configuration_ref or schedule.schedule_ref) != key:
            if schedule is not None:
                key = "sch_" + fingerprint([configuration_ref, schedule.schedule_ref])[:32]
            inherited_status = (
                schedule.status
                if schedule
                and schedule.edit_token == record.edit_token
                and schedule.status in {"PAUSED", "COMPLETED"}
                else None
            )
            explicit = (
                payload.lifecycle_basis is not None
                and payload.lifecycle_basis.authority
                in {
                    Authority.CURRENT_USER,
                    Authority.CURRENT_STRUCTURED_RESPONSE,
                    Authority.EARLIER_USER,
                }
            )
            schedule = await self.repository.save(
                principal,
                MonitoringSchedule(
                    schedule_ref=key,
                    configuration_ref=configuration_ref,
                    tracking_ref=identity,
                    edit_token=record.edit_token,
                    canonical_ref=intent.canonical_ref,
                    canonical_version=intent.version,
                    version=DEMO_FULFILMENT_VERSION if self.demo_cadence else FULFILMENT_VERSION,
                    status=inherited_status or ("ASSESSING" if explicit else "BLOCKED"),
                    reason="Assessing how to fulfil this need."
                    if explicit
                    else "Explicit recurrence authorization is required.",
                    created_at=utc_now(),
                ),
            )
        key = schedule.schedule_ref
        if payload.lifecycle_basis is None or payload.lifecycle_basis.authority not in {
            Authority.CURRENT_USER,
            Authority.CURRENT_STRUCTURED_RESPONSE,
            Authority.EARLIER_USER,
        }:
            return
        if schedule.status in {"PAUSED", "COMPLETED", "SUPERSEDED", "UNSUPPORTED", "EXPIRED"}:
            return
        if research is None:
            await self.repository.transition(
                principal,
                schedule,
                "BLOCKED",
                "Recurring research has no approved operating budget.",
            )
            return
        if not await research.available(principal, identity):
            await self.repository.transition(
                principal,
                schedule,
                "BLOCKED",
                "Research permissions, source rights or operating approval are unavailable.",
            )
            return
        if (
            schedule.recurrence is not None
            and await self.executable_plan(principal, schedule) is None
        ):
            await self.repository.transition(
                principal,
                schedule,
                "BLOCKED",
                "The accepted execution plan is unavailable or no longer valid. "
                "Explicit reassessment is required.",
            )
            return
        if schedule.status == "BLOCKED" and schedule.recurrence is not None:
            schedule = await self.repository.transition(
                principal, schedule, "ACTIVE", "Operating permissions are available again."
            )
        if schedule.status in {"ASSESSING", "BLOCKED"}:
            # Stable identity recovers lost admission acknowledgements without new spend.
            assessment = await research.start(
                principal,
                identity,
                record.edit_token,
                execution_key=key + ":plan:" + str(schedule.assessment_generation),
                purpose="fulfilment",
                fulfilment_version=(
                    DEMO_FULFILMENT_VERSION if schedule.version == DEMO_FULFILMENT_VERSION else None
                ),
            )
            run_ref = str(assessment["run_id"])
            events = await research.sessions.events(principal, run_ref)
            plan_event = next((e for e in events if e["kind"] == "fulfilment.assessed"), None)
            if plan_event is None:
                status = (
                    "BLOCKED"
                    if assessment["status"] in {"FAILED", "CANCELLED", "REVOKED", "SUPERSEDED"}
                    else "ASSESSING"
                )
                await self.repository.save(
                    principal,
                    schedule.model_copy(
                        update={
                            "plan_run_ref": run_ref,
                            "status": status,
                            "reason": "Feasibility assessment " + status.lower() + ".",
                        }
                    ),
                )
                return
            proposal = fulfilment_proposal_type(schedule.version).model_validate(
                plan_event["data"].get("proposal")
            )
            if proposal.assessment != "FEASIBLE":
                await self.repository.save(
                    principal,
                    schedule.model_copy(
                        update={
                            "plan_run_ref": run_ref,
                            "status": proposal.assessment,
                            "reason": "The accepted requirements cannot currently be scheduled.",
                            "plan_fingerprint": fingerprint(proposal.model_dump(mode="json")),
                        }
                    ),
                )
                return
            capabilities = fulfilment_capabilities(
                brief_composition=(await self.capabilities.current()).enable_brief_composition
            ).available_capabilities
            if not set(proposal.required_capabilities).issubset(capabilities):
                await self.repository.transition(
                    principal,
                    schedule,
                    "UNSUPPORTED",
                    "The plan requires unavailable capabilities.",
                )
                return
            recurrence = proposal.recurrence
            assert recurrence is not None
            if payload.lifecycle == Lifecycle.BOUNDED and recurrence.expires_at is None:
                await self.repository.transition(
                    principal,
                    schedule,
                    "BLOCKED",
                    "The accepted monitoring end condition cannot currently be scheduled.",
                )
                return
            # Programme expiry is an operating block, never a rewrite of requested expiry.
            next_due = recurrence.next_after(schedule.created_at, inclusive=True)
            adopted = schedule.model_copy(
                update={
                    "status": "ACTIVE" if next_due else "EXPIRED",
                    "reason": "Monitoring is active."
                    if next_due
                    else "The accepted monitoring period has ended.",
                    "plan_run_ref": run_ref,
                    "plan_fingerprint": fingerprint(proposal.model_dump(mode="json")),
                    "recurrence": recurrence,
                    "next_due": next_due,
                }
            )
            if next_due is None:
                await self.repository.save(principal, adopted)
                return
            plan_ref = "pln_" + fingerprint([schedule.schedule_ref, adopted.plan_fingerprint])[:32]
            plan = AcceptedFulfilmentPlan(
                plan_ref=plan_ref,
                schedule_ref=schedule.schedule_ref,
                configuration_ref=schedule.configuration_ref or schedule.schedule_ref,
                tracking_ref=identity,
                canonical_ref=intent.canonical_ref,
                canonical_version=intent.version,
                edit_token=record.edit_token,
                planning_run_ref=run_ref,
                proposal_fingerprint=adopted.plan_fingerprint or "",
                program_ref=research.program.program_ref,
                program_fingerprint=fingerprint(research.program.model_dump(mode="json")),
                research_versions_fingerprint=fingerprint(assessment["versions"]),
                recurrence=recurrence,
                required_capabilities=proposal.required_capabilities,
                basis_refs=proposal.basis_refs,
                accepted_at=utc_now(),
                valid_until=min(research.program.expires_at, recurrence.expires_at)
                if recurrence.expires_at
                else research.program.expires_at,
            )
            schedule = await self.repository.accept_plan(
                principal, adopted.model_copy(update={"plan_ref": plan_ref}), plan
            )
        if schedule.status == "ACTIVE":
            active_plan = await self.executable_plan(principal, schedule)
            if active_plan is None:
                await self.repository.transition(
                    principal,
                    schedule,
                    "BLOCKED",
                    "The accepted execution plan is unavailable or no longer valid.",
                )
                return
            if self.assessment_only:
                return
            occurrence = await self.repository.due(principal, schedule, utc_now())
            if occurrence:
                await self.dispatch(principal, schedule, occurrence, active_plan)

    async def dispatch(
        self,
        principal: Principal,
        schedule: MonitoringSchedule,
        occurrence: dict[str, Any],
        plan: AcceptedFulfilmentPlan,
    ) -> None:
        assert self.research is not None
        if (
            self.assessment_only
            or not (await self.capabilities.current()).enable_recurring_monitoring
        ):
            return
        ref = str(occurrence["occurrence_ref"])
        stable = research_start_fingerprint(
            principal,
            schedule.tracking_ref,
            schedule.canonical_ref,
            schedule.canonical_version,
            schedule.edit_token,
            self.research.versions,
            execution_key=ref,
        )
        if not occurrence.get("run_ref") and occurrence.get("expected_run_ref"):
            expected = str(occurrence["expected_run_ref"])
            existing = await self.research.sessions.launch(principal, expected)
            if existing is not None and await self.research.sessions.runtime_record(
                principal, expected
            ):
                if (
                    existing.admission.tracking_ref != schedule.tracking_ref
                    or existing.start.input.get("execution_key") != ref
                ):
                    raise ProductError("CONFLICT")
                occurrence = {**occurrence, "run_ref": expected}
        if occurrence.get("run_ref"):
            result = await self.research.read(
                principal, schedule.tracking_ref, occurrence["run_ref"]
            )
        elif await self.repository.attempt(
            principal, ref, "res_" + stable[:32], "research-runtime:" + stable
        ):
            result = await self.research.start(
                principal,
                schedule.tracking_ref,
                schedule.edit_token,
                execution_key=ref,
                expected_versions_fingerprint=plan.research_versions_fingerprint,
            )
        else:
            if (
                occurrence.get("attempts", 0) >= 3
                and (utc_now() - occurrence["updated_at"]).total_seconds() >= 60
            ):
                await self.repository.outcome(
                    principal,
                    ref,
                    "BLOCKED",
                    "Dispatch acknowledgement recovery exhausted; "
                    "inspect retained Runtime and accounting records.",
                )
            return
        runtime_status = result["status"]
        status = {
            "COMPLETED": "COMPLETED",
            "FAILED": "FAILED",
            "CANCELLED": "CANCELLED",
            "SUPERSEDED": "CANCELLED",
            "REVOKED": "BLOCKED",
        }.get(runtime_status, "RUNNING")
        await self.repository.outcome(
            principal, ref, status, str(runtime_status), str(result["run_id"])
        )

    async def sweep(self) -> None:
        records = await self.repository.records(self.cursor)
        if not records and self.cursor:
            records = await self.repository.records("")
        self.cursor = records[-1].id if records else ""

        for record in records:
            try:
                await self.reconcile(record)
            except (ProductError, PortError, ValueError) as error:
                code = (
                    error.error.code
                    if isinstance(error, PortError)
                    else getattr(error, "code", None)
                )
                if code == "RECURRING_MONITORING_DISABLED":
                    # An operator stop is not a failed plan or a user state transition.
                    continue
                if isinstance(error, ProductError) and error.code in {"NOT_FOUND", "CONFLICT"}:
                    continue
                current = await self.repository.current(record.start.principal, record.id)
                if current and current.status in {"ACTIVE", "ASSESSING", "BLOCKED"}:
                    await self.repository.transition(
                        record.start.principal,
                        current,
                        "BLOCKED",
                        "Monitoring could not proceed safely. "
                        "Check permissions, operating limits and retained execution records.",
                    )
                continue

        if self.research and self.research.attention:
            await self.research.attention.sweep()

    async def read(
        self,
        principal: Principal,
        identity: str,
        *,
        diagnostics: bool = False,
        before: str | None = None,
    ) -> dict[str, Any]:
        record = await self.owned(principal, identity)
        schedule = await self.repository.current(principal, identity)
        history = await self.repository.history(principal, identity, before=before)
        plan = await self.repository.accepted_plan(principal, schedule) if schedule else None
        explanation = (
            "A monitoring plan has been accepted. Investigations remain subject "
            "to current permissions and operating limits."
            if plan
            else None
        )
        brief_refs: dict[str, list[str]] = {}
        if self.research and self.research.briefs:
            for occurrence in history["occurrences"]:
                candidate = occurrence.get("brief_ref")
                if not candidate:
                    continue
                brief = await self.research.briefs.repository.get(principal, identity, candidate)
                if brief is not None and await self.research.briefs._live(principal, brief):
                    brief_refs.setdefault(brief.run_ref, []).append(brief.brief_ref)
        view: dict[str, Any] = {
            "operator_enabled": (await self.capabilities.current()).enable_recurring_monitoring,
            "status": schedule.status if schedule else "NOT_MONITORED",
            "reason": schedule.reason if schedule else "This need is not currently monitored.",
            "assessment": explanation,
            "accepted_plan": plan.model_dump(mode="json") if diagnostics and plan else None,
            "next_cursor": history["next_cursor"],
            "next_investigation": schedule.next_due.isoformat()
            if schedule and schedule.status == "ACTIVE" and schedule.next_due
            else None,
            "history": [
                {
                    "investigation_id": row["occurrence_ref"],
                    "due_at": row["due_at"],
                    "status": row["status"],
                    "decision": row["decision"],
                    "brief_ids": brief_refs.get(row.get("run_ref", ""), []),
                }
                for row in history["occurrences"]
            ],
        }
        if diagnostics:
            view.update(
                schedule=schedule.model_dump(mode="json") if schedule else None,
                versions=history["versions"],
                transitions=history["transitions"],
                history=history["occurrences"],
                plans=history["plans"],
            )
            executions = []
            if self.research:
                for occurrence in history["occurrences"][:20]:
                    # Admission can persist research_runs before its launch is durable.
                    # Keep the occurrence visible while executable diagnostics wait.
                    if (
                        occurrence.get("run_ref")
                        and await self.research.sessions.launch(principal, occurrence["run_ref"])
                        is not None
                    ):
                        executions.append(
                            await self.research.read(
                                principal, identity, occurrence["run_ref"], diagnostics=True
                            )
                        )
            view["executions"] = executions
            if schedule and schedule.plan_run_ref and self.research:
                try:
                    await self.research.rights.revalidate_evidence(principal, schedule.plan_run_ref)
                    view["plan"] = list(
                        await self.research.sessions.events(principal, schedule.plan_run_ref)
                    )
                except (ProductError, PortError, ValueError):
                    view["plan"] = []
        if (await self.owned(principal, identity)).edit_token != record.edit_token:
            raise ProductError("CONFLICT")
        return view

    async def control(
        self, principal: Principal, identity: str, token: str, action: str
    ) -> dict[str, Any]:
        record = await self.owned(principal, identity)
        schedule = await self.repository.current(principal, identity)
        if (
            action in {"resume", "reactivate"}
            and not (await self.capabilities.current()).enable_recurring_monitoring
        ):
            raise ProductError("RECURRING_MONITORING_DISABLED")
        if record.edit_token != token or schedule is None or schedule.edit_token != token:
            raise ProductError("CONFLICT")
        if (action, schedule.status) in {
            ("pause", "PAUSED"),
            ("resume", "ACTIVE"),
            ("complete", "COMPLETED"),
            ("reactivate", "ACTIVE"),
        }:
            if (
                action in {"resume", "reactivate"}
                and await self.executable_plan(principal, schedule) is None
            ):
                raise ProductError("CONFLICT")
            return await self.read(principal, identity)
        if action == "pause" and schedule.status in {"ACTIVE", "ASSESSING", "BLOCKED"}:
            await self.repository.transition(principal, schedule, "PAUSED", "Paused by you.")
        elif action == "complete":
            await self.repository.transition(
                principal, schedule, "COMPLETED", "Monitoring completed by you."
            )
        elif action in {"resume", "reactivate"} and schedule.status in {
            "PAUSED",
            "COMPLETED",
            "BLOCKED",
            "EXPIRED",
        }:
            if (
                schedule.recurrence
                and schedule.recurrence.expires_at
                and schedule.recurrence.expires_at <= utc_now()
            ):
                raise ProductError("CONFLICT")
            if schedule.recurrence and await self.executable_plan(principal, schedule) is None:
                raise ProductError("CONFLICT")
            await self.repository.transition(
                principal,
                schedule,
                "ACTIVE" if schedule.recurrence else "ASSESSING",
                "Monitoring resumed by you.",
            )
        else:
            raise ProductError("CONFLICT")
        return await self.read(principal, identity)
