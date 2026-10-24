"""Application-admitted focused research; existing researcher, evaluator and Runtime."""

from typing import Any

from pib.adapters.postgres.canonical_intents import PostgresCanonicalIntentRepository
from pib.adapters.postgres.database import Database, owner_scope
from pib.adapters.postgres.research_execution import PostgresResearchSessions
from pib.agents.conversation.semantic import SelectedContext
from pib.application.models import ProductError
from pib.application.services.conversations import ConversationApplicationService
from pib.application.services.research import ResearchApplicationService
from pib.bootstrap.conversation_execution import settle_activity
from pib.core.conversation import (
    ConversationEffectReceipt,
    ConversationProposal,
    FocusedInvestigationScope,
)
from pib.core.types import VersionEnvelope
from pib.identity.models import Principal
from pib.persistence.research import ResearchAdmission
from pib.persistence.research_execution import ResearchLaunch, utc_now
from pib.runtime.models import StartRequest
from pib.runtime.policy import fingerprint


def focused_versions(base: VersionEnvelope) -> VersionEnvelope:
    return VersionEnvelope.model_validate(
        {
            **base.model_dump(),
            "agent_definition": "focused-research-agent-v0.1",
            "agent_contract": "focused-investigation-v0.1",
            "prompt": base.prompt + "+focused-investigation-v0.1",
            "semantic_policy": "independent-focused-research-review-v0.1",
            "capability_versions": {
                "focused-investigation": "v0.1",
                "model": "durable-v0.1",
                "task-privacy": "v0.2",
                **(
                    {"evidence-sufficiency": base.capability_versions["evidence-sufficiency"]}
                    if "evidence-sufficiency" in base.capability_versions
                    else {}
                ),
            },
        }
    )


class FocusedInvestigations:
    def __init__(
        self,
        database: Database,
        conversation: ConversationApplicationService,
        research: ResearchApplicationService,
        runtime: Any,
        versions: VersionEnvelope,
        finance: Any,
    ) -> None:
        self.database, self.conversation, self.research = database, conversation, research
        self.runtime, self.versions, self.finance = runtime, versions, finance
        self.sessions = PostgresResearchSessions(database)
        self.canonical = PostgresCanonicalIntentRepository(database)
        self.feedback: Any = None

    async def check(self, principal: Principal, launch: ResearchLaunch) -> None:
        scope = launch.focused_scope
        if (
            scope is None
            or scope.evaluator_fingerprint != launch.admission.focused_scope_fingerprint
        ):
            raise ProductError("UNAVAILABLE")
        await self.conversation.revalidate(principal, scope.turn_ref)
        await self.finance.check(principal, scope.turn_ref)
        if not await self.research.available(principal, scope.fence.tracking_ref):
            raise ProductError("UNAVAILABLE")

    async def execute(
        self,
        principal: Principal,
        turn_ref: str,
        proposal: ConversationProposal,
        context: SelectedContext,
    ) -> tuple[ConversationEffectReceipt, ...]:
        work = await self.conversation.repository.execution(principal, turn_ref)
        results: list[ConversationEffectReceipt] = []
        statuses: dict[str, str] = {}
        admitted_child = False
        for action in proposal.handoffs:
            status, reason, ref = "UNSUPPORTED", "OWNER_INTEGRATION_UNAVAILABLE", None
            if any(
                statuses.get(dep) not in {"COMMITTED", "NO_CHANGE"} for dep in action.depends_on
            ):
                status, reason = "BLOCKED_DEPENDENCY", "DEPENDENCY_NOT_COMMITTED"
            elif action.capability == "FOCUSED_INVESTIGATION":
                if work["mode"] != "INVESTIGATE":
                    status, reason = "DENIED", "EXPLICIT_INVESTIGATION_AUTHORIZATION_REQUIRED"
                elif admitted_child:
                    status, reason = "DENIED", "ONE_CHILD_PER_AUTHORIZED_ACTIVITY"
                elif action.uncertainty or action.question_time_scope not in {
                    "HISTORICAL",
                    "CURRENT",
                }:
                    status, reason = "CLARIFICATION_REQUIRED", "EXACT_SCOPE_REQUIRED"
                elif (
                    context.manifest.fence.parent_intent != context.manifest.fence.current_intent
                    and not work["historical_authorized"]
                ):
                    status, reason = "DENIED", "HISTORICAL_AUTHORIZATION_REQUIRED"
                elif not await self.research.available(
                    principal, context.manifest.fence.tracking_ref
                ):
                    status, reason = "DENIED", "RESEARCH_PREREQUISITES_UNAVAILABLE"
                else:
                    ref = await self.start(principal, turn_ref, action, context, work)
                    admitted_child = True
                    status, reason = "PENDING", "FOCUSED_INVESTIGATION_ADMITTED"
            elif action.capability == "FEEDBACK":
                if self.feedback:
                    status, ref = await self.feedback.admit(principal, turn_ref)
                    reason = "EXISTING_FEEDBACK_OWNER_HANDOFF"
                else:
                    status, reason = "UNSUPPORTED", "USE_EXISTING_BRIEF_FEEDBACK_CONTROL"
            statuses[action.proposal_ref] = status
            results.append(
                ConversationEffectReceipt(
                    proposal_ref=action.proposal_ref,
                    capability=action.capability,
                    status=status,
                    owner_operation_ref=ref,
                    result_ref=None,
                    reason_code=reason,
                )
            )
        return tuple(results)

    async def start(
        self,
        principal: Principal,
        turn_ref: str,
        action: Any,
        context: SelectedContext,
        work: dict[str, Any],
    ) -> str:
        await self.conversation.revalidate(principal, turn_ref)
        fence = context.manifest.fence
        record = await self.research._owned(principal, fence.tracking_ref)
        dialogue_ref = str(record.start.input["conversation_id"])
        intent = await self.canonical.get_version(
            principal, dialogue_ref, fence.parent_intent.canonical_version
        )
        if intent is None or intent.canonical_ref != fence.parent_intent.canonical_ref:
            raise ProductError("NOT_FOUND")
        ref = "child_" + fingerprint([fence.owner_scope, turn_ref])[:32]
        deadline = min(context.manifest.deadline, self.research.program.expires_at)
        payload = intent.semantic_payload
        inherited = tuple(
            r.model_dump_json() for r in (*payload.requirements, *payload.source_requirements)
        ) + tuple(
            item.model_dump_json()
            for item in (payload.geography, payload.temporal_scope)
            if item is not None
        )
        scope = FocusedInvestigationScope(
            child_ref=ref,
            thread_ref=work["thread_ref"],
            turn_ref=turn_ref,
            fence=fence,
            original_expression=work["expression"],
            exact_question=action.objective,
            objective=action.objective,
            time_scope=action.question_time_scope,
            as_of=action.as_of,
            inherited_constraints=inherited,
            permitted_differences=(
                "Exact child question and explicit temporal scope only; no parent mutation.",
            ),
            interpretation_basis_refs=(turn_ref, fence.brief_ref),
            authorization_mode="EXPLICIT_HISTORICAL_BRIEF"
            if work["historical_authorized"]
            else "CURRENT_BRIEF",
            context_fingerprint=context.manifest.digest,
            deadline=deadline,
        )
        admission = ResearchAdmission(
            run_ref=ref,
            tracking_ref=fence.tracking_ref,
            intent=fence.parent_intent,
            expected_edit_token=fence.edit_token,
            runtime_run_ref="focused-runtime:" + ref,
            idempotency_key="focused:" + turn_ref,
            focused_scope_ref=ref,
            focused_scope_fingerprint=scope.evaluator_fingerprint,
        )
        request = StartRequest(
            agent_run_id=admission.runtime_run_ref,
            principal=principal,
            agent_definition=self.versions.agent_definition,
            idempotency_key=admission.idempotency_key,
            versions=self.versions,
            limits=self.research.program.limits,
            input={
                "run_ref": ref,
                "tracking_ref": fence.tracking_ref,
                "conversation_id": dialogue_ref,
            },
        )
        async with self.database.transaction() as cx:
            await cx.execute(
                "SELECT pg_advisory_xact_lock(hashtextextended(%s,0))",
                (fence.owner_scope + ":retention",),
            )
            prior = await (
                await cx.execute(
                    "SELECT scope_fingerprint FROM pii.focused_research_bindings "
                    "WHERE owner_scope=%s AND run_ref=%s",
                    (fence.owner_scope, ref),
                )
            ).fetchone()
            if prior:
                if prior["scope_fingerprint"] != scope.evaluator_fingerprint:
                    raise ProductError("CONFLICT")
            else:
                await cx.execute(
                    "INSERT INTO pii.focused_research_bindings "
                    "VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                    (
                        fence.owner_scope,
                        ref,
                        work["thread_ref"],
                        turn_ref,
                        fence.brief_ref,
                        fence.parent_intent.canonical_ref,
                        fence.parent_intent.canonical_version,
                        fence.current_intent.canonical_ref,
                        fence.current_intent.canonical_version,
                        fence.edit_token,
                        scope.evaluator_fingerprint,
                        deadline,
                    ),
                )
        launch = await self.sessions.admit(
            principal,
            ResearchLaunch(
                admission=admission,
                start=request,
                program=self.research.program,
                focused_scope=scope,
            ),
        )
        await self.runtime.start(launch.start)
        return ref

    async def validate_dependencies(self, principal: Principal, turn_ref: str) -> None:
        async with self.database.transaction() as cx:
            rows = await (
                await cx.execute(
                    "SELECT DISTINCT f.run_ref FROM pii.focused_research_bindings f "
                    "JOIN pii.conversation_artifacts a ON a.owner_scope=f.owner_scope "
                    "AND a.turn_ref=%s CROSS JOIN LATERAL "
                    "jsonb_array_elements(a.body->'manifest'->'entries') entry "
                    "WHERE f.owner_scope=%s AND entry->'dependency_refs' ? f.run_ref",
                    (turn_ref, owner_scope(principal)),
                )
            ).fetchall()
        from pib.core.errors import ErrorCategory, PortError

        for row in rows:
            try:
                await self.research.rights.revalidate_evidence(principal, row["run_ref"])
            except PortError as error:
                if error.error.category == ErrorCategory.AUTHORIZATION_DENIED:
                    await self.conversation.repository.invalidate_response(principal, turn_ref)
                raise

    async def cancel(self, principal: Principal, turn_ref: str) -> bool:
        from pib.runtime.models import CancelRequest, RunRequest

        async with self.database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT f.run_ref,r.runtime_run_ref FROM pii.focused_research_bindings f "
                    "JOIN pii.research_runs r USING(owner_scope,run_ref) "
                    "WHERE f.owner_scope=%s AND f.turn_ref=%s",
                    (owner_scope(principal), turn_ref),
                )
            ).fetchone()
        if not row:
            return False
        snapshot = await self.runtime.status(
            RunRequest(principal=principal, agent_run_id=row["runtime_run_ref"])
        )
        if snapshot.status in {"COMPLETED", "FAILED", "CANCELLED"}:
            return True
        async with self.database.transaction() as cx:
            await cx.execute(
                "SELECT pg_advisory_xact_lock(hashtextextended(%s,0))",
                (owner_scope(principal) + ":retention",),
            )
            await cx.execute(
                "INSERT INTO pii.focused_research_cancellations(owner_scope,r"
                "un_ref) VALUES(%s,%s) ON CONFLICT DO NOTHING",
                (owner_scope(principal), row["run_ref"]),
            )
        await self.runtime.cancel(
            CancelRequest(
                principal=principal,
                agent_run_id=row["runtime_run_ref"],
                expected_revision=snapshot.revision,
                idempotency_key="focused-cancel:" + turn_ref,
            )
        )
        await settle_activity(self.conversation, self.finance, principal, turn_ref)
        return True

    async def context_sources(self, principal: Principal, turn_ref: str) -> tuple[Any, ...]:
        result = await self.project(principal, turn_ref)
        if result is None or result["state"] != "COMPLETED":
            return ()
        ref = result["id"]
        completion = await self.sessions.completion(principal, ref)
        storage = await self.sessions.retained_record(principal, ref)
        if completion is None:
            return ()
        permits = {p.observation_ref: p for p in await self.sessions.permits(principal, ref)}
        return tuple(
            (
                source,
                permits[source.observation_ref],
                completion.proposal.assessments,
                storage.expires_at,
                ref,
            )
            for source in await self.sessions.observations(principal, ref)
        )

    async def project(self, principal: Principal, turn_ref: str) -> dict[str, Any] | None:
        from pib.core.errors import PortError

        try:
            return await self._project(principal, turn_ref)
        except (ProductError, PortError):
            return {"state": "UNAVAILABLE", "findings": [], "limitations": [], "sources": []}

    async def _project(self, principal: Principal, turn_ref: str) -> dict[str, Any] | None:
        async with self.database.transaction() as cx:
            binding = await (
                await cx.execute(
                    "SELECT run_ref FROM pii.focused_research_bindings WHERE "
                    "owner_scope=%s AND turn_ref=%s",
                    (owner_scope(principal), turn_ref),
                )
            ).fetchone()
        if not binding:
            return None
        ref = binding["run_ref"]
        async with self.database.transaction() as cx:
            cancelled = await (
                await cx.execute(
                    "SELECT 1 FROM pii.focused_research_cancellations WHERE "
                    "owner_scope=%s AND run_ref=%s",
                    (owner_scope(principal), ref),
                )
            ).fetchone()
        if cancelled:
            return {
                "id": ref,
                "state": "CANCELLED",
                "findings": [],
                "limitations": [],
                "sources": [],
            }
        launch = await self.sessions.launch(principal, ref)
        if launch is None or launch.focused_scope is None:
            raise ProductError("UNAVAILABLE")
        await self.research.rights.revalidate_evidence(principal, ref)
        storage = await self.sessions.retained_record(principal, ref)
        permits_for_lifetime = await self.sessions.permits(principal, ref)
        deadline = (
            min(storage.expires_at, *(p.expires_at for p in permits_for_lifetime))
            if permits_for_lifetime
            else storage.expires_at
        )
        runtime = await self.sessions.runtime_record(principal, ref)
        # Reuse the exact immutable start if delivery acknowledgment was lost.
        if runtime is None:
            await self.runtime.start(launch.start)
        completion = await self.sessions.completion(principal, ref)
        state = runtime.snapshot.status if runtime else "PENDING"
        result: dict[str, Any] = {
            "id": ref,
            "valid_until": deadline.isoformat(),
            "state": state,
            "question": launch.focused_scope.exact_question,
            "time_scope": launch.focused_scope.time_scope,
            "as_of": launch.focused_scope.as_of.isoformat() if launch.focused_scope.as_of else None,
            "findings": [],
            "limitations": [],
            "sources": [],
        }
        if completion:
            from pib.core.research_review import validate_publication_review

            intent = await self.canonical.get_version(
                principal,
                str(launch.start.input["conversation_id"]),
                launch.admission.intent.canonical_version,
            )
            if intent is None:
                raise ProductError("NOT_FOUND")
            sources = await self.sessions.observations(principal, ref)
            disposition = validate_publication_review(
                intent,
                completion.proposal,
                sources,
                completion.review,
                focused_scope=launch.focused_scope,
            )
            result["state"] = "WITHHELD" if disposition == "WITHHELD" else "COMPLETED"
            result["disposition"] = disposition
            if disposition != "WITHHELD":
                result.update(
                    completion.proposal.briefing.model_dump(
                        mode="json",
                        include={"title", "summary", "findings", "limitations", "observed_through"},
                    )
                )
                permits = {
                    p.observation_ref: p for p in await self.sessions.permits(principal, ref)
                }
                # Completion may have appeared after the initial pending-state
                # read. Bind delivered findings to the permits actually used.
                deadline = (
                    min(storage.expires_at, *(p.expires_at for p in permits.values()))
                    if permits
                    else storage.expires_at
                )
                result["valid_until"] = deadline.isoformat()
                result["sources"] = [
                    {
                        "id": source.observation_ref,
                        "url": str(source.source_url),
                        "title": source.source_title or "Inspected source",
                        "observed_at": source.retrieved_at.isoformat(),
                        "attribution_notice": permits[source.observation_ref].attribution_notice,
                        "license_url": str(permits[source.observation_ref].license_url)
                        if permits[source.observation_ref].license_url
                        else None,
                    }
                    for source in sources
                ]
            await settle_activity(self.conversation, self.finance, principal, turn_ref)
        elif state in {"FAILED", "CANCELLED"}:
            # Known settled work can close the admission; unknown charges keep it blocked.
            await settle_activity(self.conversation, self.finance, principal, turn_ref)
        await self.research.rights.revalidate_evidence(principal, ref)
        if deadline <= utc_now():
            raise ProductError("UNAVAILABLE")
        if completion and result.get("sources"):
            from pib.memory.source_passages import (
                passage_safe_projection,
                research_narrative,
                restricted_passages,
            )

            citations = result["sources"]
            result = passage_safe_projection(
                result,
                restricted_passages(sources, permits.values()),
                narrative=research_narrative(completion.proposal),
            )
            result["sources"] = citations
        return result
