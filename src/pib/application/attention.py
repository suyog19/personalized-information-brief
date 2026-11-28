"""One attention application capability; no scheduler, learner or publication authority."""

from __future__ import annotations

import json
from collections.abc import Awaitable, Callable
from datetime import datetime
from typing import TYPE_CHECKING, Protocol

from pib.agents.research.attention import COMMITMENT_AUTHORITY_SUFFIX, assess_attention
from pib.application.capabilities import CapabilityReader, DisabledCapabilities
from pib.application.models import TrackingRecord
from pib.core.attention import (
    AttentionCommitment,
    AttentionContext,
    AttentionDecision,
    AttentionFeedback,
    AttentionNeed,
    Exposure,
    fingerprint,
)
from pib.core.errors import ErrorCategory
from pib.core.fulfilment import HistoricalResearchContext
from pib.core.research import CanonicalIntentLink
from pib.core.world import WorldRevision
from pib.identity.models import AuthorizationRequest, Principal
from pib.identity.ports import AuthorizationPort
from pib.memory.personalization import AdvisoryContext, PersonalizationPort
from pib.model.ports import ModelPort
from pib.persistence.research_execution import utc_now
from pib.runtime.policy import fail

if TYPE_CHECKING:
    from pib.application.research_history import ResearchHistoryPort
    from pib.specialization.consumption import SpecializationSession


class AttentionRepository(Protocol):
    async def pending_records(self, after: str) -> tuple[TrackingRecord, ...]: ...
    async def reconcile(
        self, principal: Principal, tracking_ref: str, *, permitted: bool = True
    ) -> None: ...
    async def private(
        self, principal: Principal, decision_ref: str
    ) -> tuple[AttentionDecision, tuple[tuple[str, str], ...]] | None: ...
    async def deadline(self, principal: Principal, run_ref: str) -> datetime: ...
    async def epoch(self, principal: Principal) -> int: ...
    async def replay(
        self, principal: Principal, decision_ref: str, request_fingerprint: str
    ) -> AttentionDecision | None: ...
    async def history(
        self,
        principal: Principal,
        tracking_refs: tuple[str, ...],
        *,
        comparison_intent: CanonicalIntentLink | None = None,
    ) -> tuple[
        tuple[Exposure, ...], tuple[AttentionCommitment, ...], tuple[AttentionFeedback, ...]
    ]: ...
    async def prepare(
        self,
        principal: Principal,
        context: AttentionContext,
        decision_ref: str,
        request_fingerprint: str,
        runtime_run_ref: str,
    ) -> None: ...
    async def revalidate(self, principal: Principal, decision_ref: str) -> None: ...
    async def commit(
        self, principal: Principal, context: AttentionContext, decision: AttentionDecision
    ) -> None: ...
    async def feedback(self, principal: Principal, feedback: AttentionFeedback) -> None: ...


class AttentionRights(Protocol):
    async def revalidate_evidence(self, principal: Principal, run_ref: str) -> None: ...


class AuthorizedWorldContext(Protocol):
    async def revalidate(
        self, principal: Principal, context: tuple[WorldRevision, ...]
    ) -> None: ...


class AttentionIntelligence:
    def __init__(
        self,
        repository: AttentionRepository,
        authorization: AuthorizationPort,
        rights: AttentionRights,
        *,
        personalization: PersonalizationPort | None = None,
        world: AuthorizedWorldContext | None = None,
        history: ResearchHistoryPort | None = None,
        now: Callable[[], datetime] = utc_now,
        capabilities: CapabilityReader | None = None,
    ) -> None:
        self.capabilities = capabilities or DisabledCapabilities()
        self.repository, self.authorization, self.rights = repository, authorization, rights
        self.personalization, self.world, self.now = personalization, world, now
        self.history = history
        self.cursor = ""

    async def review_categories(
        self, principal: Principal, tracking_ref: str, run_ref: str
    ) -> list[str] | None:
        """Only structured findings from this already-authorized owner's decision."""
        decision_ref = "atd_" + fingerprint([principal.model_dump(), run_ref + ":attention"])[:32]
        private = await self.repository.private(principal, decision_ref)
        if private is None or private[1] != ((tracking_ref, run_ref),):
            return None
        return sorted({item.category for item in private[0].review.objections})

    async def sweep(self) -> None:
        """Bounded unpaid maintenance on the existing lifespan sweep; never admits model work."""
        records = await self.repository.pending_records(self.cursor)
        if not records and self.cursor:
            records = await self.repository.pending_records("")
        self.cursor = records[-1].id if records else ""
        for record in records:
            decision = await self.authorization.authorize(
                AuthorizationRequest(
                    principal=record.start.principal,
                    action="pii.context.read",
                    resource_ref=record.id,
                )
            )
            await self.repository.reconcile(
                record.start.principal, record.id, permitted=decision.allowed
            )

    async def explain(
        self, principal: Principal, tracking_ref: str, decision_ref: str
    ) -> dict[str, str] | None:
        private = await self.repository.private(principal, decision_ref)
        if private is None:
            return None
        decision, dependencies = private
        if tracking_ref not in {t for t, _ in dependencies}:
            raise ValueError("attention explanation task differs")
        for task, run in dependencies:
            permitted = await self.authorization.authorize(
                AuthorizationRequest(
                    principal=principal,
                    action="pii.context.read",
                    resource_ref=task,
                )
            )
            if not permitted.allowed:
                return None
            await self.rights.revalidate_evidence(principal, run)
            if decision.personalized:
                if self.personalization is None:
                    return None
                current = await self.personalization.retrieve(principal, task, "relevance")
                if current.outcome not in {
                    "AVAILABLE",
                    "EMPTY",
                } or not await self.personalization.revalidate(principal, current):
                    return None
        await self.repository.revalidate(principal, decision_ref)
        need_refs = {
            "atn_" + fingerprint([run, task])[:32]
            for task, run in dependencies
            if task == tracking_ref
        }
        judgment = next(n for n in decision.proposal.needs if n.need_ref in need_refs)
        return {
            "importance": judgment.importance,
            "urgency": judgment.urgency,
            "priority": judgment.priority,
            "rationale": judgment.rationale,
            "personalization_influence": judgment.personalization_influence,
        }

    async def _authorize(self, principal: Principal, needs: tuple[AttentionNeed, ...]) -> None:
        for need in needs:
            allowed = await self.authorization.authorize(
                AuthorizationRequest(
                    principal=principal,
                    action="pii.context.read",
                    resource_ref=need.tracking_ref,
                )
            )
            if not allowed.allowed:
                raise ValueError("attention context authorization denied")
            await self.rights.revalidate_evidence(principal, need.brief.outcome.run_ref)

    async def evaluate(
        self,
        principal: Principal,
        needs: tuple[AttentionNeed, ...],
        *,
        model: ModelPort,
        operation_key: str,
        runtime_run_ref: str,
        expires_at: datetime,
        committed_world: tuple[WorldRevision, ...] = (),
        max_output_tokens: int = 4096,
        qualifications: bool = False,
        qualification_shared_scope: bool = False,
        qualification_partitions: bool = False,
        incremental_communication: bool = False,
        qualification_source_scopes: bool = False,
        qualification_mechanical_coverage: bool = False,
        semantic_meaning: bool = False,
        commitment_authority: bool = False,
        specialization: SpecializationSession | None = None,
        correction: bool = False,
        correction_admission: Callable[[], Awaitable[None]] | None = None,
        correction_event: Callable[[str, dict[str, object]], Awaitable[None]] | None = None,
    ) -> AttentionDecision:
        """Trusted orchestration only. Model must be the existing budgeted durable gateway."""
        settings = await self.capabilities.current()
        if not settings.enable_attention_intelligence:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "ATTENTION_INTELLIGENCE_DISABLED")
        if committed_world and not settings.enable_world_knowledge:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "WORLD_KNOWLEDGE_DISABLED")
        if any(n.advisory is not None for n in needs):
            raise ValueError("personal context must originate in the authorized port")
        if qualification_shared_scope and not qualifications:
            raise ValueError("shared qualification policy requires qualification coverage")
        if qualification_source_scopes and not qualification_partitions:
            raise ValueError("source-scope catalog requires qualification partitions")
        if qualification_partitions and not qualifications:
            raise ValueError("qualification partitions require qualification coverage")
        if incremental_communication and (not qualification_source_scopes or len(needs) != 1):
            raise ValueError(
                "incremental communication requires one need with source-scoped qualifications"
            )
        await self._authorize(principal, needs)
        request_digest = fingerprint(
            [
                [n.model_dump(mode="json") for n in needs],
                [w.model_dump(mode="json") for w in committed_world],
                expires_at.isoformat(),
            ]
        )
        if semantic_meaning:
            request_digest = fingerprint(
                [
                    request_digest,
                    "attention-meaning-v0.1",
                    "attention-review-v0.6",
                    "attention-reference-ownership-v0.1",
                    *(["attention-history-v0.1"] if self.history else []),
                ]
            )
        if qualifications:
            request_digest = fingerprint([request_digest, "attention-qualifications-v0.1"])
        if qualification_shared_scope:
            request_digest = fingerprint([request_digest, "attention-qualification-shared-v0.1"])
        if qualification_partitions:
            request_digest = fingerprint(
                [request_digest, "attention-qualification-partitions-v0.1"]
            )
        if qualification_source_scopes:
            request_digest = fingerprint([request_digest, "qualification-catalog-v0.3"])
        if qualification_mechanical_coverage:
            request_digest = fingerprint([request_digest, "qualification-mechanical-coverage-v0.1"])
        if incremental_communication:
            request_digest = fingerprint([request_digest, "attention-incremental-v0.2"])
        if correction:
            request_digest = fingerprint([request_digest, "attention-correction-v0.1"])
        if commitment_authority:
            request_digest = fingerprint(
                [request_digest, "attention" + COMMITMENT_AUTHORITY_SUFFIX]
            )
        decision_ref = "atd_" + fingerprint([principal.model_dump(), operation_key])[:32]
        replay = await self.repository.replay(principal, decision_ref, request_digest)
        if replay is not None:
            if semantic_meaning and self.history:
                private = await self.repository.private(principal, decision_ref)
                if private is None:
                    raise ValueError("attention historical dependencies unavailable")
                for task, run in private[1]:
                    allowed = await self.authorization.authorize(
                        AuthorizationRequest(
                            principal=principal, action="pii.context.read", resource_ref=task
                        )
                    )
                    if not allowed.allowed:
                        raise ValueError("attention historical authorization denied")
                    await self.rights.revalidate_evidence(principal, run)
            if committed_world:
                if self.world is None:
                    raise ValueError("attention committed world capability unavailable")
                await self.world.revalidate(principal, committed_world)
            if replay.personalized:
                if not settings.enable_personalized_research:
                    raise fail(ErrorCategory.AUTHORIZATION_DENIED, "PERSONALIZED_RESEARCH_DISABLED")
                if self.personalization is None:
                    raise ValueError("personalization capability unavailable for private replay")
                for need in needs:
                    current = await self.personalization.retrieve(
                        principal, need.tracking_ref, "relevance"
                    )
                    if current.outcome not in {
                        "AVAILABLE",
                        "EMPTY",
                    } or not await self.personalization.revalidate(principal, current):
                        raise ValueError("private attention replay authorization unavailable")
            await self.repository.revalidate(principal, decision_ref)
            return replay
        for need in needs:
            await self.repository.reconcile(principal, need.tracking_ref)
        personal: list[AdvisoryContext] = []
        admitted = []
        for need in needs:
            advisory_context = (
                await self.personalization.retrieve(principal, need.tracking_ref, "relevance")
                if self.personalization and settings.enable_personalized_research
                else None
            )
            if advisory_context and (
                advisory_context.outcome != "AVAILABLE" or not advisory_context.narratives
            ):
                advisory_context = None
            if advisory_context:
                personal.append(advisory_context)
            admitted.append(
                AttentionNeed.model_validate(
                    {
                        **need.model_dump(),
                        "advisory": json.loads(json.dumps(advisory_context.model_payload()))
                        if advisory_context
                        else None,
                    }
                )
            )
        history_epoch = await self.repository.epoch(principal)
        tracking_refs = tuple(n.tracking_ref for n in needs)
        exposures, commitments, feedback = await self.repository.history(
            principal,
            tracking_refs,
            **({"comparison_intent": needs[0].brief.intent} if incremental_communication else {}),
        )
        if not settings.enable_feedback_adaptation:
            feedback = ()
        historical: list[HistoricalResearchContext] = []
        history_requests = []
        if semantic_meaning and self.history:
            for need in needs:
                refs = await self.history.select(
                    principal, need.tracking_ref, need.brief.outcome.run_ref
                )
                items = await self.history.assemble(principal, need.tracking_ref, refs)
                if {h.run_ref for h in items} != set(refs):
                    raise ValueError("attention historical meaning unavailable")
                historical.extend(items)
                history_requests.append((need.tracking_ref, refs, items))
                for item in items:
                    expires_at = min(
                        expires_at, await self.repository.deadline(principal, item.run_ref)
                    )
        if await self.repository.epoch(principal) != history_epoch:
            raise ValueError("attention history changed during assembly")
        # No silent clipping: model construction rejects exhausted bounds.
        context = AttentionContext(
            qualification_catalog_version="qualification-catalog-v0.3"
            if qualification_source_scopes or semantic_meaning
            else None,
            needs=tuple(admitted),
            committed_world=committed_world,
            exposures=exposures,
            commitments=commitments,
            feedback=feedback,
            historical_context=tuple(historical),
            epoch=history_epoch,
            assembled_at=max(n.brief.outcome.evaluated_at for n in needs),
            expires_at=expires_at,
            # Publication is known, completeness of what the user knows is not.
            exposure_complete=False,
        )
        await self.repository.prepare(
            principal, context, decision_ref, request_digest, runtime_run_ref
        )

        async def revalidate() -> None:
            current = await self.capabilities.current()
            if not current.enable_attention_intelligence:
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "ATTENTION_INTELLIGENCE_DISABLED")
            if personal and not current.enable_personalized_research:
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "PERSONALIZED_RESEARCH_DISABLED")
            if feedback and not current.enable_feedback_adaptation:
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "FEEDBACK_ADAPTATION_DISABLED")
            if committed_world and not current.enable_world_knowledge:
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "WORLD_KNOWLEDGE_DISABLED")
            await self._authorize(principal, context.needs)
            for tracking, refs, original in history_requests:
                assert self.history is not None
                current_history = await self.history.assemble(principal, tracking, refs)
                if current_history != original:
                    raise ValueError("attention historical meaning changed or unavailable")
            if self.personalization:
                for item in personal:
                    if not await self.personalization.revalidate(principal, item):
                        raise ValueError("attention personalization snapshot stale")
            if committed_world:
                if self.world is None:
                    raise ValueError("attention committed world capability unavailable")
                await self.world.revalidate(principal, committed_world)
            await self.repository.revalidate(principal, decision_ref)

        decision = await assess_attention(
            model,
            context,
            decision_ref=decision_ref,
            revalidate=revalidate,
            now=self.now,
            max_output_tokens=max_output_tokens,
            qualifications=qualifications,
            qualification_shared_scope=qualification_shared_scope,
            qualification_partitions=qualification_partitions,
            incremental_communication=incremental_communication,
            qualification_mechanical_coverage=qualification_mechanical_coverage,
            semantic_meaning=semantic_meaning,
            commitment_authority=commitment_authority,
            requirement_semantics=semantic_meaning,
            obligation_consistency=semantic_meaning,
            reference_ownership=semantic_meaning,
            specialization=specialization,
            correction=correction,
            correction_admission=correction_admission,
            correction_event=correction_event,
        )
        await revalidate()
        await self.repository.commit(principal, context, decision)
        return decision
