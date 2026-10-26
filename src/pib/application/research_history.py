"""Bounded authorized historical context, kept outside current evidence."""

import json
from typing import Protocol

from pib.application.models import ProductError
from pib.application.services.research import ResearchApplicationService
from pib.core.errors import ErrorCategory, PortError
from pib.core.fulfilment import HistoricalEvidenceReference, HistoricalResearchContext
from pib.identity.models import Principal
from pib.memory.source_passages import brief_narrative, passage_safe_projection, restricted_passages
from pib.persistence.final_briefs import PublishedBrief


def brief_context(brief: PublishedBrief) -> HistoricalResearchContext:
    permits = {p.observation_ref: p for p in brief.permits}
    item = HistoricalResearchContext(
        run_ref=brief.run_ref,
        canonical_ref=brief.intent.canonical_ref,
        canonical_version=brief.intent.canonical_version,
        observed_at=brief.observed_through,
        findings=brief.outcome.findings[:20],
        unresolved_questions=brief.outcome.unmet_requirements,
        limitations=tuple((*brief.outcome.limitations, *brief.outcome.unmet_requirements))[:40],
        evidence_refs=tuple(s.observation_ref for s in brief.observations),
        observation_times=tuple(s.retrieved_at for s in brief.observations),
        source_attribution=tuple(
            HistoricalEvidenceReference(
                observation_ref=s.observation_ref,
                source_url=s.source_url,
                observed_at=s.retrieved_at,
                attribution_notice=permits[s.observation_ref].attribution_notice,
                license_url=permits[s.observation_ref].license_url,
            )
            for s in brief.observations
        ),
        brief_refs=(brief.brief_ref,),
        published_briefs=(brief.content.model_dump_json(),),
        status=str(brief.outcome.assessment) + ":PUBLISHED",
    )
    return HistoricalResearchContext.model_validate(
        passage_safe_projection(
            item.model_dump(mode="json"),
            restricted_passages(brief.observations, brief.permits, brief.assessments),
            narrative=tuple(f.claim for f in item.findings)
            + tuple(f.uncertainty for f in item.findings if f.uncertainty)
            + item.limitations
            + item.unresolved_questions
            + brief_narrative(brief.content),
        )
        | {"source_attribution": [a.model_dump(mode="json") for a in item.source_attribution]}
    )


class ResearchHistoryPort(Protocol):
    async def select(
        self, principal: Principal, identity: str, excluding: str
    ) -> tuple[str, ...]: ...
    async def assemble(
        self, principal: Principal, identity: str, refs: tuple[str, ...]
    ) -> tuple[HistoricalResearchContext, ...]: ...


class ResearchHistoryCandidates(Protocol):
    async def history_candidates(
        self, principal: Principal, identity: str, excluding: str
    ) -> tuple[str, ...]: ...


class ResearchHistory:
    def __init__(self, research: ResearchApplicationService, candidates: ResearchHistoryCandidates):
        self.research, self.candidates = research, candidates

    async def select(self, principal: Principal, identity: str, excluding: str) -> tuple[str, ...]:
        return await self.candidates.history_candidates(principal, identity, excluding)

    async def assemble(
        self, principal: Principal, identity: str, refs: tuple[str, ...]
    ) -> tuple[HistoricalResearchContext, ...]:
        if len(refs) > 3:
            raise ValueError("historical context exceeds run bound")
        await self.research._owned(principal, identity)
        if not await self.research._allowed(principal, "pii.context.read", identity):
            raise ProductError("NOT_FOUND")
        result = []
        prior_briefs = (
            await self.research.briefs.repository.list(principal, identity)
            if self.research.briefs
            else ()
        )
        for ref in refs:
            try:
                historical_brief = next((b for b in prior_briefs if b.run_ref == ref), None)
                if historical_brief is not None and self.research.briefs is not None:
                    if await self.research.briefs._live(principal, historical_brief):
                        item = brief_context(historical_brief)
                        if len(item.model_dump_json().encode()) <= 24000:
                            result.append(item)
                        continue
                launch = await self.research.sessions.launch(principal, ref)
                if (
                    launch is None
                    or launch.admission.tracking_ref != identity
                    or launch.focused_scope is not None
                ):
                    continue
                await self.research.sessions.retained_record(principal, ref)
                await self.research.rights.revalidate_evidence(principal, ref)
                completion = await self.research.sessions.completion(principal, ref)
                if completion is None:
                    continue
                sources = await self.research.sessions.observations(principal, ref)
                permits = {
                    p.observation_ref: p
                    for p in await self.research.sessions.permits(principal, ref)
                }
                outcome = completion.proposal.outcome
                world_conflict = (
                    completion.proposal.world_knowledge is not None
                    and await self.research.sessions.world_commit_status(principal, ref)
                    != "COMMITTED"
                )
                briefs = []
                if self.research.briefs is not None:
                    values = await self.research.briefs.repository.list(principal, identity)
                    for brief in values[:20]:
                        if brief.run_ref == ref and await self.research.briefs._live(
                            principal, brief
                        ):
                            briefs.append(brief)
                item = HistoricalResearchContext(
                    run_ref=ref,
                    canonical_ref=launch.admission.intent.canonical_ref,
                    canonical_version=launch.admission.intent.canonical_version,
                    observed_at=outcome.evaluated_at,
                    findings=outcome.findings[:20],
                    unresolved_questions=outcome.unmet_requirements,
                    limitations=tuple(
                        (
                            *(
                                (
                                    "Historical uncommitted interpretation: "
                                    "World reconciliation failed; "
                                    "not authoritative current understanding.",
                                )
                                if world_conflict
                                else ()
                            ),
                            *outcome.limitations,
                            *outcome.unmet_requirements,
                        )
                    )[:40],
                    evidence_refs=tuple(s.observation_ref for s in sources),
                    observation_times=tuple(s.retrieved_at for s in sources),
                    source_attribution=tuple(
                        HistoricalEvidenceReference(
                            observation_ref=s.observation_ref,
                            source_url=s.source_url,
                            observed_at=s.retrieved_at,
                            attribution_notice=permits[s.observation_ref].attribution_notice,
                            license_url=permits[s.observation_ref].license_url,
                        )
                        for s in sources
                        if s.observation_ref in permits
                    ),
                    brief_refs=tuple(b.brief_ref for b in briefs),
                    published_briefs=tuple(
                        json.dumps(b.content.model_dump(mode="json")) for b in briefs
                    ),
                    status=str(outcome.assessment)
                    + ":"
                    + ("UNCOMMITTED_WORLD_CONFLICT" if world_conflict else completion.disposition),
                )
                attribution = item.source_attribution
                item = HistoricalResearchContext.model_validate(
                    passage_safe_projection(
                        item.model_dump(mode="json"),
                        restricted_passages(sources, permits.values()),
                        narrative=tuple(f.claim for f in item.findings)
                        + tuple(f.uncertainty for f in item.findings if f.uncertainty)
                        + item.limitations
                        + item.unresolved_questions,
                    )
                    | {"source_attribution": [a.model_dump(mode="json") for a in attribution]}
                )
                if len(item.model_dump_json().encode()) <= 24000:
                    result.append(item)
            except (ProductError, PortError) as error:
                if (
                    isinstance(error, PortError)
                    and error.error.category == ErrorCategory.PERSISTENCE_UNAVAILABLE
                ):
                    raise
                continue
        return tuple(result)
