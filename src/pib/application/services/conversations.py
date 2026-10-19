"""Brief-anchored conversation admission, authorized context and product projection."""

import json
from datetime import datetime, timedelta
from typing import Any, Literal, Protocol

from pydantic import Field, StrictBool

from pib.agents.conversation.semantic import (
    MAX_CONTEXT_PACKAGE_BYTES,
    STRUCTURED_CONTEXT_CLASSES,
    SelectedContext,
)
from pib.application.brief_evidence import BriefEvidenceAccess, OriginalEvidenceUnavailable
from pib.application.knowledge_capability import RestoreFence
from pib.application.models import ProductError
from pib.application.services.briefs import BriefApplicationService
from pib.core.conversation import (
    SAFE_RESPONSES,
    ContextEntry,
    ContextManifest,
    ConversationCompletion,
    ConversationFence,
)
from pib.core.conversation_context import canonical_conversation_view
from pib.core.errors import PortError
from pib.core.types import Contract
from pib.identity.models import Principal
from pib.memory.task_privacy import (
    Path,
    TaskPrivacyBoundary,
    TaskPrivacyBuilder,
    admitted_evidence_bindings,
    canonical_bindings,
    public_research_boundary,
    published_content_bindings,
)
from pib.memory.technical_privacy import contains_obvious_secret_or_payment_data
from pib.persistence.conversations import ConversationRepository, ConversationThread
from pib.persistence.final_briefs import PublishedBrief
from pib.persistence.ports import CanonicalIntentRepository
from pib.persistence.research_execution import utc_now
from pib.runtime.policy import fingerprint


class OpenConversation(Contract):
    idempotency_key: str = Field(pattern=r"^[a-zA-Z0-9-]{1,128}$")


class SubmitConversation(OpenConversation):
    expected_revision: int = Field(ge=0, strict=True)
    expression: str = Field(min_length=1, max_length=8000, pattern=r"\S")
    mode: Literal["QUESTION", "INVESTIGATE", "FEEDBACK"] = "QUESTION"
    historical_authorized: StrictBool = False


class ConversationDispatcher(Protocol):
    async def submit(
        self,
        principal: Principal,
        thread: ConversationThread,
        command: SubmitConversation,
    ) -> None: ...
    async def reconcile(self, principal: Principal, turn_ref: str) -> None: ...
    async def cancel(self, principal: Principal, turn_ref: str) -> None: ...


class ConversationApplicationService:
    def __init__(
        self,
        repository: ConversationRepository,
        briefs: BriefApplicationService,
        restore: RestoreFence,
        canonical: CanonicalIntentRepository | None = None,
    ) -> None:
        self.repository, self.briefs, self.restore = repository, briefs, restore
        self.canonical = canonical
        self.dispatcher: ConversationDispatcher | None = None
        self.investigations: Any = None
        self.feedback: Any = None
        self.evidence: BriefEvidenceAccess | None = None

    async def parent(
        self,
        principal: Principal,
        tracking_ref: str,
        brief_ref: str,
    ) -> tuple[PublishedBrief, ConversationFence]:
        if not await self.restore.verify():
            raise ProductError("UNAVAILABLE")
        record = await self.briefs._owned(principal, tracking_ref)
        brief = await self.briefs.repository.get(principal, tracking_ref, brief_ref)
        if (
            brief is None
            or not await self.briefs._live(principal, brief)
            or record.canonical_ref is None
            or record.canonical_version is None
        ):
            raise ProductError("NOT_FOUND")
        # Owner identity is authenticated local repository attribution; no model
        # or browser-supplied owner. Reuse the established tagged owner derivation.
        scope = fingerprint([principal.tenant_id, principal.user_id])
        fence = ConversationFence(
            owner_scope=scope,
            tracking_ref=tracking_ref,
            brief_ref=brief_ref,
            parent_intent=brief.intent,
            current_intent={
                "canonical_ref": record.canonical_ref,
                "canonical_version": record.canonical_version,
            },
            edit_token=record.edit_token,
        )
        return brief, fence

    async def revalidate(self, principal: Principal, turn_ref: str) -> None:
        work = await self.repository.execution(principal, turn_ref)
        thread, _ = await self.repository.read(
            principal,
            work["request"]["input"]["tracking_ref"],
            work["request"]["input"]["brief_ref"],
            work["thread_ref"],
        )
        brief, fence = await self.parent(
            principal, thread.fence.tracking_ref, thread.fence.brief_ref
        )
        if fence != thread.fence or thread.expires_at <= utc_now():
            raise ProductError("NOT_FOUND")
        saved = await self.repository.artifact(principal, turn_ref, "CONTEXT")
        parent_sources = {o.observation_ref for o in brief.observations}
        if saved and any(
            e["information_class"] == "RESEARCH_EVIDENCE" and e["source_ref"] in parent_sources
            for e in saved["manifest"]["entries"]
        ):
            if self.evidence is None:
                raise ProductError("UNAVAILABLE")
            try:
                await self.evidence.load(principal, brief)
            except OriginalEvidenceUnavailable:
                raise ProductError("UNAVAILABLE") from None
        if self.investigations:
            await self.investigations.validate_dependencies(principal, turn_ref)

    @staticmethod
    def header(thread: ConversationThread) -> dict[str, Any]:
        return {
            "id": thread.thread_ref,
            "state": thread.state,
            "revision": thread.revision,
            "created_at": thread.created_at.isoformat(),
            "expires_at": thread.expires_at.isoformat(),
        }

    async def list(self, principal: Principal, tracking_ref: str, brief_ref: str) -> dict[str, Any]:
        _, fence = await self.parent(principal, tracking_ref, brief_ref)
        threads = await self.repository.list_threads(principal, tracking_ref, brief_ref)
        await self.parent(principal, tracking_ref, brief_ref)
        return {
            "threads": [self.header(t) for t in threads if t.fence == fence],
            "execution_available": self.dispatcher is not None,
        }

    async def create(
        self,
        principal: Principal,
        tracking_ref: str,
        brief_ref: str,
        command: OpenConversation,
    ) -> dict[str, Any]:
        _, fence = await self.parent(principal, tracking_ref, brief_ref)
        value = await self.repository.create(principal, fence, command.idempotency_key)
        await self.parent(principal, tracking_ref, brief_ref)
        return await self.read(principal, tracking_ref, brief_ref, value.thread_ref)

    async def read(
        self,
        principal: Principal,
        tracking_ref: str,
        brief_ref: str,
        thread_ref: str,
    ) -> dict[str, Any]:
        brief, fence = await self.parent(principal, tracking_ref, brief_ref)
        thread, turns = await self.repository.read(principal, tracking_ref, brief_ref, thread_ref)
        if thread.fence != fence:
            raise ProductError("NOT_FOUND")
        values: list[dict[str, Any]] = []
        deadline = min(
            thread.expires_at,
            brief.expires_at,
            utc_now() + timedelta(seconds=15),
            *(permit.expires_at for permit in brief.permits),
        )
        for turn in turns:
            completion = None
            investigation = (
                await self.investigations.project(principal, turn.turn_ref)
                if self.investigations
                else None
            )
            if investigation and investigation.get("valid_until"):
                deadline = min(deadline, datetime.fromisoformat(investigation["valid_until"]))
            unavailable_response = False
            try:
                if turn.state in {"ADMITTED", "RUNNING", "WAITING_FOR_USER", "COMPLETED"}:
                    await self.revalidate(principal, turn.turn_ref)
                    if self.dispatcher:
                        await self.dispatcher.reconcile(principal, turn.turn_ref)
                    body = await self.repository.artifact(principal, turn.turn_ref, "RESPONSE")
                    completion = ConversationCompletion.model_validate(body) if body else None
            except (ProductError, PortError):
                unavailable_response = True
            responses = []
            if completion:
                deadline = min(deadline, completion.manifest.deadline)
                for outcome in completion.visible_outcomes():
                    responses.append(
                        {
                            "kind": outcome.kind,
                            "text": outcome.text,
                            "claims": [c.model_dump(mode="json") for c in outcome.claims],
                        }
                    )
            values.append(
                {
                    "id": turn.turn_ref,
                    "submission_key": turn.submission_key,
                    "expression": turn.expression,
                    "state": "COMPLETED" if completion else turn.state,
                    "responses": responses,
                    "investigation": investigation,
                    "feedback": await self.feedback.project(principal, turn.turn_ref)
                    if self.feedback
                    else None,
                    "effects": [
                        {
                            "capability": e.capability,
                            "status": e.status,
                            "reason_code": e.reason_code,
                        }
                        for e in completion.effects
                    ]
                    if completion
                    else [],
                    "message": SAFE_RESPONSES["UNAVAILABLE"]
                    if turn.state == "FAILED" or unavailable_response
                    else SAFE_RESPONSES["WITHHELD"]
                    if completion and not responses and completion.reviews
                    else None,
                }
            )
        # Repeat relevant rights checks at final release, after all asynchronous
        # assembly. No protected child bytes leave with an already-expired lease.
        for value in values:
            if value["responses"]:
                try:
                    await self.revalidate(principal, value["id"])
                except (ProductError, PortError):
                    value["responses"] = []
                    value["message"] = SAFE_RESPONSES["UNAVAILABLE"]
            if value["investigation"] and value["investigation"].get("valid_until"):
                value["investigation"] = await self.investigations.project(principal, value["id"])
                if value["investigation"] and value["investigation"].get("valid_until"):
                    deadline = min(
                        deadline, datetime.fromisoformat(value["investigation"]["valid_until"])
                    )
        await self.parent(principal, tracking_ref, brief_ref)
        if deadline <= utc_now():
            raise ProductError("NOT_FOUND")
        return {
            **self.header(thread),
            "turns": values,
            "sources": [
                {
                    "id": source.observation_ref,
                    "url": str(source.source_url),
                    "title": source.source_title or "Inspected source",
                }
                for source in brief.observations
            ]
            + [
                source
                for value in values
                if value["investigation"]
                for source in value["investigation"].get("sources", [])
            ],
            "valid_until": deadline.isoformat(),
            "valid_for_seconds": max(0, (deadline - utc_now()).total_seconds()),
            "execution_available": self.dispatcher is not None,
            "historical": fence.parent_intent != fence.current_intent,
        }

    async def submit(
        self,
        principal: Principal,
        tracking_ref: str,
        brief_ref: str,
        thread_ref: str,
        command: SubmitConversation,
    ) -> dict[str, Any]:
        if (
            command.mode == "FEEDBACK" and len(command.expression) > 2000
        ) or contains_obvious_secret_or_payment_data(command.expression):
            raise ProductError("INVALID_REQUEST")
        _, fence = await self.parent(principal, tracking_ref, brief_ref)
        thread, _ = await self.repository.read(principal, tracking_ref, brief_ref, thread_ref)
        if thread.fence != fence:
            raise ProductError("NOT_FOUND")
        if self.dispatcher is None:
            raise ProductError("UNAVAILABLE")
        await self.dispatcher.submit(principal, thread, command)
        return await self.read(principal, tracking_ref, brief_ref, thread_ref)

    async def context(self, principal: Principal, turn_ref: str) -> SelectedContext:
        await self.revalidate(principal, turn_ref)
        work = await self.repository.execution(principal, turn_ref)
        request = work["request"]["input"]
        brief, fence = await self.parent(principal, request["tracking_ref"], request["brief_ref"])
        if self.evidence is None:
            raise ProductError("UNAVAILABLE")
        try:
            originals, evidence_deadline = await self.evidence.load(principal, brief)
        except OriginalEvidenceUnavailable:
            # A historical brief can remain readable after its acquired source
            # run is revoked/purged. Keep summaries distinct from original facts;
            # an explicit newly admitted child may still inspect licensed sources.
            originals, evidence_deadline = (), brief.expires_at
        thread, turns = await self.repository.read(
            principal, request["tracking_ref"], request["brief_ref"], work["thread_ref"]
        )
        now, entries, content = utc_now(), [], {}
        privacy_builder = TaskPrivacyBuilder()

        def add(
            ref: str,
            kind: str,
            text: str,
            *,
            source: str,
            version: str,
            until: Any,
            rights: str,
            origins: tuple[str, ...],
            dependencies: tuple[str, ...] = (),
            privacy_body: Any = None,
            privacy_bindings: Any = None,
            privacy_boundary: TaskPrivacyBoundary | None = None,
        ) -> None:
            if (kind not in STRUCTURED_CONTEXT_CLASSES and len(text) > 8000) or len(
                text.encode("utf-8")
            ) > MAX_CONTEXT_PACKAGE_BYTES:
                raise ProductError("UNAVAILABLE")
            entries.append(
                ContextEntry(
                    entry_ref=ref,
                    information_class=kind,
                    source_ref=source,
                    source_version=version,
                    origin_refs=origins,
                    dependency_refs=tuple(dict.fromkeys((brief.brief_ref, *dependencies))),
                    authorization_resource=fence.tracking_ref,
                    policy_ref=thread.policy_ref,
                    rights_ref=rights,
                    attribution_ref=rights,
                    use_restriction=(
                        "Task-local authorized context; history is not factual evidence"
                    ),
                    effective_at=None,
                    observed_at=now,
                    retention_until=until,
                    consent_generation=None,
                    content_sha256=fingerprint(text),
                )
            )
            content[ref] = text
            privacy_builder.add(
                kind,
                text if privacy_body is None else privacy_body,
                privacy_bindings,
                boundary=privacy_boundary,
            )

        add(
            brief.brief_ref,
            "PUBLISHED_BRIEF",
            brief.content.model_dump_json(),
            source=brief.brief_ref,
            version=brief.research_review_fingerprint,
            until=brief.expires_at,
            rights=brief.research_review_ref,
            origins=(brief.run_ref,),
            privacy_body=brief.content.model_dump(mode="json"),
            privacy_bindings=published_content_bindings(brief),
        )
        if self.canonical is not None:
            record = await self.briefs._owned(principal, fence.tracking_ref)
            accepted = await self.canonical.get_version(
                principal,
                str(record.start.input["conversation_id"]),
                fence.parent_intent.canonical_version,
            )
            if accepted is None or accepted.canonical_ref != fence.parent_intent.canonical_ref:
                raise ProductError("NOT_FOUND")
            add(
                accepted.canonical_ref,
                "CANONICAL_INTENT",
                json.dumps(canonical_conversation_view(accepted)),
                source=accepted.canonical_ref,
                version=str(accepted.version),
                until=thread.expires_at,
                rights=thread.policy_ref,
                origins=(brief.brief_ref,),
                privacy_body=canonical_conversation_view(accepted),
                privacy_bindings=canonical_bindings(accepted),
                privacy_boundary=TaskPrivacyBoundary("OWNER_PRIVATE_TASK", "OWNED_TASK_RECORD"),
            )
        for permit in brief.permits if originals else ():
            observation = next(o for o in originals if o.observation_ref == permit.observation_ref)
            assessments = [
                a.model_dump(mode="json")
                for a in brief.assessments
                if a.observation_ref == permit.observation_ref
            ]
            add(
                observation.observation_ref,
                "RESEARCH_EVIDENCE",
                json.dumps(
                    {
                        "observation": observation.model_dump(mode="json"),
                        "assessments": assessments,
                        "attribution": permit.model_dump(mode="json"),
                    },
                    ensure_ascii=False,
                ),
                source=observation.observation_ref,
                version=observation.content_sha256 or "unknown",
                until=min(thread.expires_at, evidence_deadline, permit.expires_at),
                rights=permit.rights_ref,
                origins=(observation.tool_operation_ref,),
                dependencies=(brief.run_ref,),
                privacy_body={
                    "observation": observation.model_dump(mode="json"),
                    "assessments": assessments,
                    "attribution": permit.model_dump(mode="json"),
                },
                privacy_boundary=public_research_boundary(observation, permit),
                privacy_bindings=admitted_evidence_bindings(
                    observation,
                    permit,
                    tuple(
                        a
                        for a in brief.assessments
                        if a.observation_ref == observation.observation_ref
                    ),
                    {o.observation_ref for o in originals},
                ),
            )
        for turn in turns:
            add(
                turn.turn_ref,
                "USER_EXPRESSION",
                turn.expression,
                privacy_boundary=TaskPrivacyBoundary("OWNER_PRIVATE_TASK", "OWNED_TASK_RECORD"),
                source=turn.turn_ref,
                version="conversation-turn-v0.1",
                until=thread.expires_at,
                rights=thread.policy_ref,
                origins=(turn.turn_ref,),
            )
            if turn.turn_ref == turn_ref:
                break
            if self.investigations:
                child_sources = await self.investigations.context_sources(principal, turn.turn_ref)
                for (
                    observed,
                    permit,
                    assessments,
                    expiry,
                    child_ref,
                ) in child_sources:
                    add(
                        observed.observation_ref,
                        "RESEARCH_EVIDENCE",
                        json.dumps(
                            {
                                "observation": observed.model_dump(mode="json"),
                                "assessments": [
                                    a.model_dump(mode="json")
                                    for a in assessments
                                    if a.observation_ref == observed.observation_ref
                                ],
                                "attribution": permit.model_dump(mode="json"),
                                "child_investigation": child_ref,
                            }
                        ),
                        source=observed.observation_ref,
                        version=observed.content_sha256 or "unknown",
                        until=min(expiry, permit.expires_at, thread.expires_at),
                        rights=permit.rights_ref,
                        origins=(observed.tool_operation_ref,),
                        dependencies=(child_ref,),
                        privacy_body={
                            "observation": observed.model_dump(mode="json"),
                            "assessments": [
                                a.model_dump(mode="json")
                                for a in assessments
                                if a.observation_ref == observed.observation_ref
                            ],
                            "attribution": permit.model_dump(mode="json"),
                            "child_investigation": child_ref,
                        },
                        privacy_boundary=public_research_boundary(observed, permit),
                        privacy_bindings={
                            **admitted_evidence_bindings(
                                observed,
                                permit,
                                tuple(
                                    a
                                    for a in assessments
                                    if a.observation_ref == observed.observation_ref
                                ),
                                {source[0].observation_ref for source in child_sources},
                            ),
                            ("child_investigation",): child_ref,
                        },
                    )
            prior = None
            if turn.state == "COMPLETED":
                try:
                    await self.revalidate(principal, turn.turn_ref)
                    prior = await self.repository.artifact(principal, turn.turn_ref, "RESPONSE")
                except (ProductError, PortError):
                    pass  # Protected derivatives are unavailable, never historical evidence.
            if prior:
                completion = ConversationCompletion.model_validate(prior)
                for outcome in completion.visible_outcomes():
                    add(
                        "prior-answer:" + fingerprint([turn.turn_ref, outcome.outcome_ref])[:32],
                        "CONVERSATION",
                        outcome.text or "",
                        source=turn.turn_ref,
                        version=fingerprint(prior),
                        until=completion.manifest.deadline,
                        rights=thread.policy_ref,
                        origins=(turn.turn_ref,),
                        dependencies=tuple(
                            dict.fromkeys(
                                ref
                                for entry in completion.manifest.entries
                                for ref in entry.dependency_refs
                            )
                        ),
                    )
        add(
            turn_ref + ":authorization",
            "OWNER_RECEIPT",
            work["mode"],
            source=turn_ref,
            version="conversation-explicit-mode-v0.1",
            until=thread.expires_at,
            rights=thread.policy_ref,
            origins=(turn_ref,),
        )
        manifest = ContextManifest(
            thread_ref=thread.thread_ref,
            turn_ref=turn_ref,
            fence=fence,
            purpose="UNDERSTANDING",
            question_time_scope="UNRESOLVED",
            assembled_at=now,
            thread_policy_ref=thread.policy_ref,
            thread_deadline=thread.expires_at,
            brief_deadline=brief.expires_at,
            entries=tuple(entries),
            completeness="PARTIAL",
            omissions=(
                "Only this briefing's retained evidence and this thread; no "
                "wider history or current-truth assumption.",
            )
            + (
                (
                    "Original inspected passages unavailable; summaries and assessment "
                    "quotes are not independent evidence.",
                )
                if not originals
                else ()
            ),
        )
        await self.revalidate(principal, turn_ref)
        selected = SelectedContext(manifest=manifest, content=content)
        # Every disclosed manifest value is either explicitly resolved structural
        # metadata or remains screened narrative; no field-name trust promotion.
        metadata = manifest.model_dump(mode="json")
        metadata_bindings: dict[Path, str] = {
            ("thread_ref",): thread.thread_ref,
            ("turn_ref",): turn_ref,
            ("thread_policy_ref",): thread.policy_ref,
        }
        for field in ("owner_scope", "tracking_ref", "brief_ref", "edit_token"):
            metadata_bindings[("fence", field)] = getattr(fence, field)
        for field in ("parent_intent", "current_intent"):
            metadata_bindings[("fence", field, "canonical_ref")] = getattr(
                fence, field
            ).canonical_ref
        for index, entry in enumerate(entries):
            for field in (
                "entry_ref",
                "source_ref",
                "source_version",
                "authorization_resource",
                "policy_ref",
                "rights_ref",
                "attribution_ref",
                "content_sha256",
            ):
                metadata_bindings[("entries", index, field)] = getattr(entry, field)
            for field in ("origin_refs", "dependency_refs"):
                for j, ref in enumerate(getattr(entry, field)):
                    metadata_bindings[("entries", index, field, j)] = ref
        privacy_builder.add("CONTEXT_MANIFEST", metadata, metadata_bindings)
        selected._privacy_document = privacy_builder.build(
            "CONVERSATION_CONTEXT", fingerprint(selected.model_dump(mode="json"))
        )
        return selected

    async def attest_context(
        self, principal: Principal, turn_ref: str, saved: SelectedContext
    ) -> SelectedContext:
        fresh = await self.context(principal, turn_ref)
        if (
            saved.content != fresh.content
            or saved.manifest.model_dump(exclude={"assembled_at", "entries"})
            != fresh.manifest.model_dump(exclude={"assembled_at", "entries"})
            or [e.model_dump(exclude={"observed_at"}) for e in saved.manifest.entries]
            != [e.model_dump(exclude={"observed_at"}) for e in fresh.manifest.entries]
        ):
            raise ProductError("UNAVAILABLE")
        assert fresh._privacy_document is not None
        from dataclasses import replace

        # Reconstruct the original projection exactly, including its persisted
        # operational timestamps. Fresh assembly time must not mint a new paid
        # privacy operation after restart when the admitted package is unchanged.
        projection = json.loads(fresh._privacy_document.projected_json)
        original_metadata = saved.manifest.model_dump(mode="json")
        for part in projection["parts"]:
            if part["role"] == "CONTEXT_MANIFEST":
                part["content"]["assembled_at"] = original_metadata["assembled_at"]
                for i, entry in enumerate(original_metadata["entries"]):
                    part["content"]["entries"][i]["observed_at"] = entry["observed_at"]
        saved._privacy_document = replace(
            fresh._privacy_document,
            source_fingerprint=fingerprint(saved.model_dump(mode="json")),
            projected_json=json.dumps(projection, ensure_ascii=False, separators=(",", ":")),
        )
        return saved
