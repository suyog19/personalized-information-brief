"""Resolve original retained passages, never reconstruct published snapshots.

This is a bounded reader over existing storage and rights, not new publication
storage. Historical parent invalidation/purge remains an authoritative denial.
"""

from datetime import datetime
from typing import Protocol

from pib.core.errors import PortError
from pib.core.research import SourceObservation
from pib.identity.models import AuthorizationRequest, Principal
from pib.identity.ports import AuthorizationPort
from pib.persistence.final_briefs import PublishedBrief
from pib.persistence.research import ResearchStorageRecord
from pib.persistence.research_execution import SourcePermit, utc_now


class EvidenceSessions(Protocol):
    async def retained_record(
        self, principal: Principal, run_ref: str
    ) -> ResearchStorageRecord: ...
    async def observations(
        self, principal: Principal, run_ref: str
    ) -> tuple[SourceObservation, ...]: ...
    async def permits(self, principal: Principal, run_ref: str) -> tuple[SourcePermit, ...]: ...


class EvidenceRights(Protocol):
    async def revalidate_brief(self, brief: PublishedBrief) -> None: ...
    async def revalidate_evidence(self, principal: Principal, run_ref: str) -> None: ...


class OriginalEvidenceUnavailable(Exception):
    """The brief may still be readable; its original run grants no source access."""


class BriefEvidenceAccess:
    def __init__(
        self, sessions: EvidenceSessions, rights: EvidenceRights, authorization: AuthorizationPort
    ):
        self.sessions, self.rights, self.authorization = sessions, rights, authorization

    async def load(
        self, principal: Principal, brief: PublishedBrief
    ) -> tuple[tuple[SourceObservation, ...], datetime]:
        from pib.application.models import ProductError

        decision = await self.authorization.authorize(
            AuthorizationRequest(
                principal=principal,
                action="pii.context.read",
                resource_ref=brief.tracking_ref,
            )
        )
        if not decision.allowed:
            raise ProductError("NOT_FOUND")
        await self.rights.revalidate_brief(brief)
        try:
            storage = await self.sessions.retained_record(principal, brief.run_ref)
        except PortError as error:
            if error.error.code == "RESEARCH_UNAVAILABLE":
                raise OriginalEvidenceUnavailable() from None
            raise
        if (
            storage.admission.run_ref != brief.run_ref
            or storage.admission.tracking_ref != brief.tracking_ref
            or storage.admission.intent != brief.intent
        ):
            raise ProductError("UNAVAILABLE")
        await self.rights.revalidate_evidence(principal, brief.run_ref)
        originals = await self.sessions.observations(principal, brief.run_ref)
        permits = await self.sessions.permits(principal, brief.run_ref)
        source_map = {o.observation_ref: o for o in originals}
        permit_map = {p.observation_ref: p for p in permits}
        refs = {o.observation_ref for o in brief.observations}
        if (
            len(source_map) != len(originals)
            or len(permit_map) != len(permits)
            or len(refs) != len(brief.observations)
            or {p.observation_ref for p in brief.permits} != refs
            or len(brief.permits) != len(refs)
        ):
            raise ProductError("UNAVAILABLE")
        selected = []
        for snapshot in brief.observations:
            source = source_map.get(snapshot.observation_ref)
            permit = permit_map.get(snapshot.observation_ref)
            expected_permit = next(
                p for p in brief.permits if p.observation_ref == snapshot.observation_ref
            )
            if (
                source is None
                or not source.excerpt
                or permit != expected_permit
                or source.model_dump(exclude={"excerpt"})
                != snapshot.model_dump(exclude={"excerpt"})
            ):
                raise ProductError("UNAVAILABLE")
            selected.append(source)
        if not selected:
            raise ProductError("UNAVAILABLE")
        deadline = min(brief.expires_at, storage.expires_at, *(p.expires_at for p in brief.permits))
        await self.rights.revalidate_evidence(principal, brief.run_ref)
        await self.rights.revalidate_brief(brief)
        decision = await self.authorization.authorize(
            AuthorizationRequest(
                principal=principal,
                action="pii.context.read",
                resource_ref=brief.tracking_ref,
            )
        )
        if not decision.allowed or deadline <= utc_now():
            raise ProductError("NOT_FOUND")
        return tuple(selected), deadline
