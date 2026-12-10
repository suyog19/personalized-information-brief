"""Explicit local replay tools. Source network operations are unreachable, including replay."""

import hashlib
from collections.abc import Callable
from typing import Literal

import httpx
from pydantic import JsonValue, ValidationError

from pib.adapters.research_tools.http import (
    ExaSearchAdapter,
    PublicSourceInspector,
    ResearchToolProvider,
    SourceDenied,
    _SourceAccess,
    admitted_url,
)
from pib.core.research import RetrievalStatus, SourceObservation
from pib.memory.technical_privacy import contains_obvious_secret_or_payment_data
from pib.snapshots import SnapshotDocument, SnapshotLibrary
from pib.tools.discovery import DiscoveryCapability
from pib.tools.models import ToolRequest, ToolResponse
from pib.tools.research import (
    DiscoveryCandidate,
    DiscoveryRightsGrant,
    InspectionResult,
    InspectRequest,
    SearchRequest,
    SearchResult,
    SourceOperationPermission,
    SourceToolStatus,
)

SNAPSHOT_CAPABILITY = "pib.snapshot.metadata.v0.1"
SNAPSHOT_TOOL = "research.snapshot_search"
SNAPSHOT_TITLE_PREFIX = "Local replay title (untrusted locator metadata, not evidence): "


class SnapshotInspector(PublicSourceInspector):
    def __init__(self, library: SnapshotLibrary, authority: PublicSourceInspector) -> None:
        # Reuse the existing rights engine, never its network acquisition method.
        super().__init__(
            authority.grants,
            clock=authority.clock,
            source_policy=authority.source_policy,
            capabilities=authority.capabilities,
            retention_until=authority.retention_until,
        )
        self.library = library

    def text(self, document: SnapshotDocument) -> str:
        try:
            return self.library.text(document)
        except (OSError, ValueError):
            raise SourceDenied("Snapshot asset missing or changed") from None

    def document(self, url: str) -> SnapshotDocument:
        admitted_url(url)
        try:
            document = self.library.resolve(url)
            if document.expires_at <= self.clock():
                raise ValueError("Snapshot rights/retention expired")
            return document
        except (ValueError, OSError) as exc:
            raise SourceDenied(str(exc)) from None

    async def access_for(self, url: str) -> _SourceAccess:
        document = self.document(url)
        locator = document.provenance(self.library.digest).locator
        grant = self.grant_for(locator, display=False)
        if grant.acquisition_origin != "CONTROLLED_FIXTURE":
            raise SourceDenied("Explicit local replay source authority required")
        return await super().access_for(locator)

    async def _get(
        self, client: httpx.AsyncClient, url: str, *, robots: bool = False
    ) -> tuple[int, httpx.Headers, bytes]:
        raise SourceDenied("Network acquisition is forbidden in Snapshot Mode")

    async def _robots(self, client: httpx.AsyncClient, url: str) -> None:
        raise SourceDenied("Live robots verification is forbidden for local replay")

    async def _inspect(self, request: InspectRequest, operation_ref: str) -> InspectionResult:
        document = self.document(str(request.url))
        provenance = document.provenance(self.library.digest)
        access = await self.access_for(provenance.locator)
        # The existing caller attaches format capability pins to every inspect
        # request. A PDF opt-in is not a claim that these plain-text bytes are PDF.
        if request.section:
            return InspectionResult(
                status=SourceToolStatus.UNAVAILABLE, reason="Snapshot section/format unavailable"
            )
        text = self.text(document)
        excerpt = text[request.offset : request.offset + request.max_characters]
        if not excerpt.strip():
            return InspectionResult(
                status=SourceToolStatus.UNAVAILABLE, reason="Snapshot window unavailable"
            )
        if contains_obvious_secret_or_payment_data(excerpt + document.title):
            raise SourceDenied("Snapshot content privacy gate denied")
        digest = hashlib.sha256(excerpt.encode()).hexdigest()
        observation = SourceObservation(
            observation_ref="obs_"
            + hashlib.sha256(
                f"{operation_ref}:{provenance.locator}:{request.offset}:{digest}".encode()
            ).hexdigest()[:32],
            source_url=provenance.locator,
            retrieved_at=self.clock(),
            retrieval_status=RetrievalStatus.RETRIEVED,
            tool_operation_ref=operation_ref,
            content_sha256=digest,
            excerpt=excerpt,
            source_title=document.title,
            source_origin_ref=access.rights_ref,
            snapshot=provenance,
        )
        current = await self.access_for(provenance.locator)
        if current != access:
            raise SourceDenied("Snapshot authority changed during inspection")
        return InspectionResult(
            status=SourceToolStatus.OK,
            reason="Authorized local replay; not live original-source retrieval",
            observation=observation,
            snapshot=provenance,
            original_url=provenance.locator,
            final_url=provenance.locator,
            source_lineage=(provenance.locator,),
            lineage_rights_refs=(access.rights_ref,),
            text_offset=request.offset,
            total_characters=len(text),
            source_type="text/plain",
            truncated=request.offset > 0 or request.offset + len(excerpt) < len(text),
            rights_ref=access.rights_ref,
            retention_until=min(access.retention_until, document.expires_at),
            attribution_notice=(
                f"Local {document.kind} replay. {document.attribution} {document.date_note}"
            ),
            source_mapping_url=document.original_url,
            operation_permissions=access.permissions,
            acquisition_origin="CONTROLLED_FIXTURE",
            display_excerpt=document.allow_display and self.display_allowed(provenance.locator),
        )

    def verify_observation(self, observation: SourceObservation) -> None:
        document = self.document(str(observation.source_url))
        if (
            observation.snapshot != document.provenance(self.library.digest)
            or observation.content_sha256 is None
        ):
            raise SourceDenied("Snapshot observation content/provenance differs")
        text = self.text(document)
        # Final briefs retain metadata + assessed supporting passages, not full
        # acquired excerpts. Their owning reader validates the immutable record
        # and permit. Do not restore the intentionally omitted excerpt here.
        if observation.excerpt is not None and (
            observation.content_sha256 != hashlib.sha256(observation.excerpt.encode()).hexdigest()
            or observation.excerpt not in text
        ):
            raise SourceDenied("Snapshot observation content/provenance differs")


class SnapshotSearchAdapter:
    def __init__(
        self,
        inspector: SnapshotInspector,
        grant: Callable[[], DiscoveryRightsGrant | None],
    ) -> None:
        self.inspector, self.grant = inspector, grant

    def locator_description(self, url: str) -> str | None:
        """Rights-eligible title only; no content read, acquisition or source evidence."""
        if self.capability() is None:
            return None
        try:
            document = self.inspector.document(url)
            if url != document.provenance(self.inspector.library.digest).locator:
                return None
            self.inspector.grant_for(url, display=False)
        except SourceDenied:
            return None
        description = SNAPSHOT_TITLE_PREFIX + document.title
        if len(description) > 500 or contains_obvious_secret_or_payment_data(description):
            return None
        return description

    def capability(self) -> DiscoveryCapability | None:
        grant = self.grant()
        if grant is None or not (
            grant.expires_at > self.inspector.clock()
            and grant.retention_until > self.inspector.clock()
            and grant.allow_query_submission
            and grant.allow_metadata_retention
            and grant.allow_metadata_display
        ):
            return None
        return DiscoveryCapability(
            capability_ref=SNAPSHOT_CAPABILITY,
            provider_ref="pib-snapshot",
            tool_name=SNAPSHOT_TOOL,
            argument_contract="metadata-query-v0.1",
            description="Search all permitted documents in this pinned local snapshot release. "
            "Lexical replay locators only; not evidence or live Internet coverage.",
            max_results=7,
            max_cost_usd=0,
            rights_ref=grant.rights_ref,
            execution_kind="CONTROLLED_SIMULATION",
        )

    async def discover(self, arguments: dict[str, JsonValue]) -> ToolResponse:
        try:
            request = SearchRequest.model_validate(arguments)
        except ValidationError:
            return ExaSearchAdapter._result(SourceToolStatus.INVALID, "Invalid snapshot search")
        capability = self.capability()
        if capability is None or contains_obvious_secret_or_payment_data(request.query):
            return ExaSearchAdapter._result(
                SourceToolStatus.DENIED, "Snapshot discovery authority unavailable"
            )
        permitted = []
        for document in self.inspector.library.release.documents:
            try:
                locator = document.provenance(self.inspector.library.digest).locator
                await self.inspector.access_for(locator)
            except SourceDenied:
                continue
            permitted.append(document)
        candidates = []
        try:
            matches = self.inspector.library.search(request.query, tuple(permitted))
        except (OSError, ValueError):
            return ExaSearchAdapter._result(
                SourceToolStatus.DENIED, "Snapshot asset missing or changed"
            )
        for document in matches:
            locator = document.provenance(self.inspector.library.digest).locator
            candidates.append(
                DiscoveryCandidate(
                    url=locator,
                    title=document.title,
                    published_at=document.published_at.isoformat()
                    if document.published_at
                    else None,
                    admission_reason="Local replay candidate; inspection/current rights required",
                )
            )
        grant = self.grant()
        assert grant is not None
        result = SearchResult(
            status=SourceToolStatus.OK,
            reason="Pinned local replay candidates; no Internet query or inspected evidence",
            candidates=tuple(candidates[: min(request.max_results, capability.max_results)]),
            rights_ref=grant.rights_ref,
            retention_until=min(grant.expires_at, grant.retention_until),
        )
        return ToolResponse(content=result.model_dump(mode="json"), cost_usd=0)

    async def revalidate_discovery(self, result: SearchResult) -> None:
        capability = self.capability()
        if result.status == SourceToolStatus.OK:
            if (
                capability is None
                or capability.rights_ref != result.rights_ref
                or result.retention_until is None
                or result.retention_until <= self.inspector.clock()
            ):
                raise SourceDenied("Snapshot discovery rights expired or revoked")
            for candidate in result.candidates:
                await self.inspector.access_for(str(candidate.url))
                self.inspector.text(self.inspector.document(str(candidate.url)))


class SnapshotToolProvider(ResearchToolProvider):
    def __init__(
        self,
        inspector: SnapshotInspector,
        grant: Callable[[], DiscoveryRightsGrant | None],
        *,
        environment: Literal["ACADEMIC_DEMO", "TEST"],
    ) -> None:
        if environment not in {"ACADEMIC_DEMO", "TEST"}:
            raise ValueError("Snapshot tools require explicit isolated composition")
        super().__init__(
            ExaSearchAdapter(None, lambda: None),
            inspector,
            additional_discovery=(SnapshotSearchAdapter(inspector, grant),),
        )
        self.snapshot_inspector = inspector
        self.snapshot_metadata = SnapshotSearchAdapter(inspector, grant)

    async def revalidate(self, request: ToolRequest, response: ToolResponse) -> None:
        if request.tool_name != "research.inspect":
            return await super().revalidate(request, response)
        result = InspectionResult.model_validate(response.content)
        if result.status != SourceToolStatus.OK:
            return
        document = self.snapshot_inspector.document(str(request.arguments.get("url", "")))
        if result.snapshot != document.provenance(
            self.snapshot_inspector.library.digest
        ) or result.text_offset != request.arguments.get("offset", 0):
            raise SourceDenied("Snapshot receipt does not match the requested passage")
        if (
            result.observation is None
            or not result.observation.excerpt
            or result.retention_until is None
            or result.retention_until <= self.inspection.clock()
        ):
            raise SourceDenied("Snapshot replay receipt unavailable")
        await self.revalidate_observation(
            result.observation,
            display=result.display_excerpt,
            permissions=result.operation_permissions,
        )
        self.check_source_lineage(
            tuple(str(u) for u in result.source_lineage),
            result.lineage_rights_refs,
            display=result.display_excerpt,
            permissions=result.operation_permissions,
        )

    async def revalidate_observation(
        self,
        observation: SourceObservation,
        *,
        display: bool = True,
        permissions: tuple[SourceOperationPermission, ...] = (),
    ) -> None:
        self.snapshot_inspector.verify_observation(observation)
        await super().revalidate_observation(observation, display=display, permissions=permissions)
