"""Authenticated final brief inbox; historical content grants no research authority."""

from typing import Any, Protocol, cast

from pib.application.attention import AttentionIntelligence
from pib.application.models import ProductError, TrackingRecord
from pib.application.ports import TrackingRepository
from pib.application.world import WorldKnowledge
from pib.core.attention import AttentionFeedback
from pib.core.errors import ErrorCategory, PortError
from pib.identity.models import AuthorizationRequest, Principal
from pib.identity.ports import AuthorizationPort
from pib.memory.source_passages import brief_narrative, passage_safe_projection, restricted_passages
from pib.persistence.final_briefs import (
    FinalBriefRepository,
    PublishedBrief,
    publication_source_catalog,
)
from pib.persistence.research_execution import utc_now


class BriefReadRights(Protocol):
    async def revalidate_brief(self, brief: PublishedBrief) -> None: ...


def brief_projection(brief: PublishedBrief, record: TrackingRecord) -> dict[str, Any]:
    result = {
        "brief_id": brief.brief_ref,
        "title": brief.content.title,
        "published_at": brief.published_at.isoformat(),
        "evidence_cutoff": brief.observed_through.isoformat(),
        "retention_until": brief.expires_at.isoformat(),
        "need_version": brief.intent.canonical_version,
        "current_need": record.state == "saved"
        and (record.canonical_ref, record.canonical_version)
        == (brief.intent.canonical_ref, brief.intent.canonical_version),
        "assessment": brief.outcome.assessment,
        "content": brief.content.model_dump(mode="json"),
        "sources": [
            {
                "observation_ref": source.observation_ref,
                "source_url": str(source.source_url),
                "source_title": source.source_title,
                **(
                    {"snapshot": source.snapshot.model_dump(mode="json")} if source.snapshot else {}
                ),
                "retrieved_at": source.retrieved_at.isoformat(),
                "attribution_notice": permit.attribution_notice,
                "license_url": str(permit.license_url) if permit.license_url else None,
                "source_mapping_url": str(permit.source_mapping_url)
                if permit.source_mapping_url
                else None,
            }
            for source in brief.observations
            for permit in brief.permits
            if permit.observation_ref == source.observation_ref
        ],
    }
    selection = brief.composition.selection
    if selection is not None and selection.version == "brief-selection-v0.4":
        assessments = {a.assessment_ref: a for a in brief.assessments}
        selected_sources = {
            assessments[r].observation_ref
            for f in brief.outcome.findings
            if f.finding_ref in selection.selected_refs
            for r in f.assessment_refs
            if assessments[r].support == "SUPPORTED"
        }
        catalog = publication_source_catalog(brief.observations, brief.permits)
        result["sources"] = [
            s.model_dump(mode="json")
            for s in sorted(catalog, key=lambda s: s.observation_ref)
            if s.observation_ref in selected_sources
        ]
    citations = result["sources"]
    result = cast(
        dict[str, Any],
        passage_safe_projection(
            result,
            restricted_passages(brief.observations, brief.permits, brief.assessments),
            narrative=brief_narrative(brief.content),
        ),
    )
    result["sources"] = citations  # Exact bound public citation metadata, no passages.
    return result


class BriefApplicationService:
    world_knowledge: WorldKnowledge | None = None
    attention: AttentionIntelligence | None = None

    def __init__(
        self,
        tracking: TrackingRepository,
        repository: FinalBriefRepository,
        authorization: AuthorizationPort,
        rights: BriefReadRights,
    ) -> None:
        self.tracking, self.repository = tracking, repository
        self.authorization, self.rights = authorization, rights

    async def _owned(self, principal: Principal, identity: str) -> TrackingRecord:
        record = await self.tracking.get(principal, identity)
        allowed = await self.authorization.authorize(
            AuthorizationRequest(
                principal=principal,
                action="pii.context.read",
                resource_ref=identity,
            )
        )
        if record is None or not allowed.allowed:
            raise ProductError("NOT_FOUND")
        return record

    async def _live(self, principal: Principal, brief: PublishedBrief) -> bool:
        if brief.expires_at <= utc_now():
            return False
        try:
            await self.rights.revalidate_brief(brief)
            if self.world_knowledge:
                await self.world_knowledge.revalidate_run(principal, brief.run_ref)
        except PortError as error:
            if error.error.category == ErrorCategory.PERSISTENCE_UNAVAILABLE:
                raise
            if error.error.code == "BRIEF_RIGHTS_REVOKED":
                await self.repository.revoke(principal, brief.brief_ref)
            return False
        return brief.expires_at > utc_now()

    async def list(
        self, principal: Principal, identity: str, *, before: str | None = None
    ) -> dict[str, Any]:
        await self._owned(principal, identity)
        values = await self.repository.list(principal, identity, before=before)
        allowed = [brief for brief in values[:20] if await self._live(principal, brief)]
        record = await self._owned(principal, identity)
        items = []
        for brief in allowed:
            if not await self._live(principal, brief):
                continue
            item = brief_projection(brief, record)
            items.append(
                {key: value for key, value in item.items() if key not in {"content", "sources"}}
            )
        return {"briefs": items, "next_cursor": values[19].brief_ref if len(values) > 20 else None}

    async def read(
        self, principal: Principal, identity: str, brief_ref: str, *, sources_only: bool = False
    ) -> dict[str, Any]:
        await self._owned(principal, identity)
        brief = await self.repository.get(principal, identity, brief_ref)
        if brief is None or not await self._live(principal, brief):
            raise ProductError("NOT_FOUND")
        record = await self._owned(principal, identity)
        if not await self._live(principal, brief):
            raise ProductError("NOT_FOUND")
        view = brief_projection(brief, record)
        if self.attention and not sources_only:
            view["feedback_available"] = True
            view["attention"] = (
                await self.attention.explain(
                    principal, identity, brief.composition.selection.decision_ref
                )
                if all(p.display_excerpt for p in brief.permits)
                and brief.composition.selection
                and brief.composition.selection.version != "brief-selection-v0.4"
                else None
            )
        citations = view["sources"]
        view = passage_safe_projection(
            view,
            restricted_passages(brief.observations, brief.permits, brief.assessments),
            narrative=brief_narrative(brief.content),
        )
        view["sources"] = citations
        if not sources_only and brief.composition.attempts[-1].quotations:
            attempt = brief.composition.attempts[-1]
            judgments = {
                judgment.assessment_ref: judgment for judgment in attempt.quotation_judgments
            }
            view["quotations"] = [
                {
                    "finding_ref": quote.finding_ref,
                    "observation_ref": quote.observation_ref,
                    "text": quote.text,
                    "work_title": judgments[quote.assessment_ref].work_title,
                    "author": judgments[quote.assessment_ref].author,
                    "is_code": judgments[quote.assessment_ref].contains_computer_code,
                }
                for quote in attempt.quotations
            ]
        return {"brief_id": brief.brief_ref, "sources": view["sources"]} if sources_only else view

    async def evaluation_record(
        self, principal: Principal, identity: str, brief_ref: str
    ) -> dict[str, Any]:
        """Trusted brief-judge caller only: the owner's brief with its frozen evidence.

        Same ownership and liveness checks as `read`. The published snapshot keeps its
        source list but not page text (`excerpt` is None); the judge reads the text from
        the run's retained observations. Nothing here grants a display right.
        """
        await self._owned(principal, identity)
        brief = await self.repository.get(principal, identity, brief_ref)
        if brief is None or not await self._live(principal, brief):
            raise ProductError("NOT_FOUND")
        record = await self._owned(principal, identity)
        return {
            "brief_id": brief.brief_ref,
            "run_ref": brief.run_ref,
            "intent": brief.intent.model_dump(mode="json"),
            "conversation_id": str(record.start.input["conversation_id"]),
            "published_at": brief.published_at.isoformat(),
            "content": brief.content.model_dump(mode="json"),
            "observations": [
                {
                    "observation_ref": o.observation_ref,
                    "source_url": str(o.source_url),
                    "source_title": o.source_title,
                    "retrieved_at": o.retrieved_at.isoformat(),
                    "excerpt": o.excerpt,
                }
                for o in brief.observations
            ],
        }

    async def feedback(
        self, principal: Principal, identity: str, brief_ref: str, feedback: AttentionFeedback
    ) -> None:
        if self.attention is None or feedback.brief_ref != brief_ref:
            raise ProductError("UNAVAILABLE")
        await self.read(principal, identity, brief_ref)
        await self.attention.repository.feedback(principal, feedback)

    async def diagnostic_history(
        self, principal: Principal, identity: str
    ) -> tuple[dict[str, Any], ...]:
        """Trusted Workbench caller only; never routed as an ordinary-user operation."""
        await self._owned(principal, identity)
        values = await self.repository.list(principal, identity)
        record = await self._owned(principal, identity)
        result = []
        for brief in values[:20]:
            if await self._live(principal, brief):
                result.append(
                    {
                        **brief_projection(brief, record),
                        "run_ref": brief.run_ref,
                        "outcome_ref": brief.outcome.outcome_ref,
                        "intent": brief.intent.model_dump(mode="json"),
                        "research_review_ref": brief.research_review_ref,
                        "research_eligibility": brief.research_eligibility,
                        "composition": brief.composition.model_dump(mode="json")
                        if all(p.display_excerpt for p in brief.permits)
                        else None,
                    }
                )
        await self._owned(principal, identity)
        return tuple(result)
