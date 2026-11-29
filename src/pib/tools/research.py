"""Versioned bounded discovery and original-source passage contracts.

Discovery locators are not evidence. Offsets address the extracted visible text,
not byte positions in an HTML document. Rights are server-owned, never tool arguments.
"""

from enum import StrEnum
from typing import Annotated, Literal

from pydantic import AwareDatetime, Field, HttpUrl, model_validator

from pib.core.pdf import PdfFailureCategory, PdfPageProvenance
from pib.core.research import SourceObservation
from pib.core.snapshots import SnapshotProvenance
from pib.core.types import Contract, NonNegativeInt, Reference

RESEARCH_TOOL_VERSION = "v0.1"
AcquisitionOrigin = Literal["INDEPENDENT_ORIGINAL", "CONTROLLED_FIXTURE"]
SourceOperation = Literal["fetch", "inspect", "store"]


class SourcePolicyAttribution(Contract):
    version: Literal["source-policy-attribution-v0.1"] = "source-policy-attribution-v0.1"
    policy_id: str
    revision: int = Field(gt=0, strict=True)
    epoch: int = Field(gt=0, strict=True)
    digest: str = Field(pattern=r"^[a-f0-9]{64}$")


InspectionFailureCategory = (
    Literal[
        "SECTION_UNAVAILABLE",
        "UNSUPPORTED_FORMAT",
        "TRANSPORT_UNAVAILABLE",
        "UNAVAILABLE",
        "DENIED",
    ]
    | PdfFailureCategory
)
InspectionDenialScope = Literal["PRE_WINDOW", "ROBOTS_UNAVAILABLE"]


class SourceOperationPermission(Contract):
    """Operation admission attribution, never a website licence or display grant.

    A current permission is not a DNS/robots/accessibility check and grants no
    permission to release source content into durable receipts or publication.
    """

    version: Literal["source-operation-permission-v0.1"] = "source-operation-permission-v0.1"
    source_url: HttpUrl
    operation: SourceOperation
    basis: Literal["SOURCE_RIGHTS", "ADMIN_PUBLIC"]
    authorization_ref: Reference
    admin_settings_version: NonNegativeInt | None = None
    source_policy: SourcePolicyAttribution | None = Field(
        default=None, exclude_if=lambda value: value is None
    )

    @model_validator(mode="after")
    def attributable(self) -> "SourceOperationPermission":
        if self.source_url.scheme != "https" or "*" in (self.source_url.host or ""):
            raise ValueError("Source operation attribution requires a concrete HTTPS URL")
        if self.basis == "ADMIN_PUBLIC":
            if (
                self.admin_settings_version is None
                or self.authorization_ref
                != f"admin-public:v0.1:{self.admin_settings_version}:{self.operation}"
            ):
                raise ValueError("Admin operation attribution differs from its settings version")
        elif self.admin_settings_version is not None:
            raise ValueError("Source-specific authority cannot be attributed to Admin settings")
        return self


class ToolDispatchAmbiguous(Exception):
    """A dispatched operation cannot be safely retried without reconciliation."""


class SourceToolStatus(StrEnum):
    OK = "OK"
    DENIED = "DENIED"
    UNAVAILABLE = "UNAVAILABLE"
    INVALID = "INVALID"


class SearchRequest(Contract):
    query: Annotated[str, Field(min_length=1, max_length=2000, pattern=r"\S")]
    max_results: int = Field(default=5, ge=1, le=10, strict=True)


class DiscoveryCandidate(Contract):
    url: HttpUrl
    title: str | None = Field(default=None, max_length=1000)
    published_at: str | None = Field(default=None, max_length=100)
    evidence_eligible: bool = False
    source_rights_eligible: bool = False
    admission_reason: str = Field(
        default="Source rights, DNS and robots require operation-time admission", max_length=500
    )
    source_rights_ref: Reference | None = None
    source_rights_expires_at: AwareDatetime | None = None


class SearchResult(Contract):
    status: SourceToolStatus
    reason: str = Field(max_length=500)
    candidates: tuple[DiscoveryCandidate, ...] = Field(default=(), max_length=10)
    rights_ref: Reference | None = None
    retention_until: AwareDatetime | None = None


class InspectRequest(Contract):
    pdf_version: Literal["v0.1"] | None = Field(default=None, exclude_if=lambda v: v is None)
    extraction_version: Literal["v0.2"] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    feedback_version: Literal["v0.1", "v0.2"] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    url: HttpUrl
    offset: int = Field(default=0, ge=0, le=2_000_000, strict=True)
    max_characters: int = Field(default=6000, ge=100, le=12000, strict=True)
    section: str | None = Field(default=None, min_length=1, max_length=200)


class ScopedInspectRequest(InspectRequest):
    """Tool arguments only; never part of the research agent's locked input schema."""

    denial_scope_version: Literal["v0.1"]
    # research-access-challenge; omitted when absent so existing receipts are unchanged.
    challenge_version: Literal["v0.1"] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    # research-inspection-host-denials; omitted when absent.
    host_denial_version: Literal["v0.1"] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    # research-inspection-find; both omitted when absent so existing receipts are unchanged.
    find_version: Literal["v0.1"] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    find: str | None = Field(
        default=None,
        min_length=2,
        max_length=80,
        pattern=r"\S",
        exclude_if=lambda value: value is None,
    )

    @model_validator(mode="after")
    def versioned_find(self) -> "ScopedInspectRequest":
        if (self.find is None) != (self.find_version is None):
            raise ValueError("find requires its version, and the version requires a phrase")
        return self


class OriginalNavigationLocator(Contract):
    """A link independently parsed from an acquired original page, never evidence."""

    url: HttpUrl
    label: str | None = Field(default=None, max_length=500)
    discovered_from: HttpUrl
    inspection_observation_ref: Reference
    retrieved_at: AwareDatetime
    target_rights_ref: Reference
    acquisition_origin: AcquisitionOrigin
    evidence_eligible: Literal[False] = False


class InspectionResult(Contract):
    denial_scope: InspectionDenialScope | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    # research-inspection-host-denials: the host whose whole robots policy refused reading.
    denied_host: str | None = Field(
        default=None, min_length=1, max_length=253, exclude_if=lambda value: value is None
    )
    snapshot: SnapshotProvenance | None = Field(default=None, exclude_if=lambda v: v is None)
    pdf: PdfPageProvenance | None = Field(default=None, exclude_if=lambda v: v is None)
    extraction_version: Literal["v0.2", "pdf-text-v0.1"] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    sections_omitted: int = Field(default=0, ge=0, le=50, exclude_if=lambda v: not v)
    metadata_version: Literal["v0.1"] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    failure_category: InspectionFailureCategory | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    operation_permissions: tuple[SourceOperationPermission, ...] = Field(
        default=(), max_length=18, exclude_if=lambda value: not value
    )
    # Omitted for legacy display-authorized records to preserve their digests.
    display_excerpt: bool = Field(default=True, exclude_if=lambda value: value is True)
    status: SourceToolStatus
    reason: str = Field(max_length=500)
    observation: SourceObservation | None = None
    original_url: HttpUrl | None = None
    final_url: HttpUrl | None = None
    source_lineage: tuple[HttpUrl, ...] = Field(default=(), max_length=6)
    lineage_rights_refs: tuple[Reference, ...] = Field(default=(), max_length=6)
    text_offset: int | None = Field(default=None, ge=0)
    total_characters: int | None = Field(default=None, ge=0)
    sections: tuple[str, ...] = Field(default=(), max_length=50)
    source_type: str | None = None
    truncated: bool = False
    rights_ref: Reference | None = None
    retention_until: AwareDatetime | None = None
    attribution_notice: str | None = Field(default=None, max_length=4000)
    license_url: HttpUrl | None = None
    source_mapping_url: HttpUrl | None = None
    acquisition_origin: AcquisitionOrigin = "INDEPENDENT_ORIGINAL"
    nav_candidates: tuple[OriginalNavigationLocator, ...] = Field(default=(), max_length=20)

    @model_validator(mode="after")
    def pdf_provenance(self) -> "InspectionResult":
        if self.denial_scope is not None and self.status != SourceToolStatus.DENIED:
            raise ValueError("Inspection denial scope requires a denied acquisition")
        if self.snapshot is not None and (
            self.acquisition_origin != "CONTROLLED_FIXTURE"
            or self.observation is None
            or self.observation.snapshot != self.snapshot
            or str(self.observation.source_url) != self.snapshot.locator
        ):
            raise ValueError("Snapshot observation/provenance differs")
        if (
            self.pdf is not None
            or self.extraction_version == "pdf-text-v0.1"
            or (self.observation is not None and self.observation.pdf is not None)
        ):
            if (
                self.pdf is None
                or self.status != SourceToolStatus.OK
                or self.observation is None
                or self.observation.pdf != self.pdf
                or self.extraction_version != "pdf-text-v0.1"
                or self.text_offset != self.pdf.text_offset
                or self.total_characters != self.pdf.page_characters
                or self.source_type != "application/pdf"
            ):
                raise ValueError("PDF inspection provenance differs")
        return self


class SourceRightsGrant(Contract):
    """Explicit operator-approved scope; public access and robots are not licenses."""

    rights_ref: Reference
    host: str = Field(min_length=1, max_length=253)
    path_prefix: str = Field(default="/", min_length=1, max_length=2000, pattern=r"^/")
    path_exact: bool = False
    expires_at: AwareDatetime
    retention_until: AwareDatetime
    allow_fetch: bool = False
    allow_retain: bool = False
    allow_display: bool = False
    attribution_notice: str | None = Field(default=None, max_length=4000)
    license_url: HttpUrl | None = None
    source_mapping_url: HttpUrl | None = None
    acquisition_origin: AcquisitionOrigin = "INDEPENDENT_ORIGINAL"


class DiscoveryRightsGrant(Contract):
    rights_ref: Reference
    expires_at: AwareDatetime
    retention_until: AwareDatetime
    allow_query_submission: bool = False
    allow_metadata_retention: bool = False
    allow_metadata_display: bool = False
