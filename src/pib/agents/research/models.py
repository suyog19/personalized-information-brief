"""Bounded model-facing research context and decisions."""

from typing import Annotated, Literal

from pydantic import AwareDatetime, Field, HttpUrl, JsonValue, model_validator

from pib.core.canonicalization import CanonicalIntent
from pib.core.conversation import FocusedInvestigationScope
from pib.core.evidence_gap_recovery import GapRecoveryClosure
from pib.core.fulfilment import HistoricalResearchContext
from pib.core.pdf import PdfPageProvenance
from pib.core.research import (
    Briefing,
    BriefText,
    EvidenceAssessment,
    ResearchOutcome,
    SourceObservation,
)
from pib.core.research_correction import ResearchCorrectionFeedback
from pib.core.research_correction_context import ResearchCorrectionContext
from pib.core.research_sufficiency import SufficiencyReview
from pib.core.types import Contract, Reference
from pib.core.world import WorldIdentity, WorldQuery, WorldRevision, WorldUpdate
from pib.source_directory import DirectorySnapshot
from pib.specialization import SkillCatalogSnapshot, SkillRef, validate_selection
from pib.tools.discovery import (
    DISCOVERY_CATALOG_VERSION,
    DiscoveryCapability,
    DiscoveryChoice,
    ProviderOptions,
    RegistryOptions,
)
from pib.tools.research import InspectionFailureCategory, InspectRequest, SourceToolStatus
from pib.tools.source_policy import SourceAccessObservation

ResearchSkill = Literal["strategy", "discovery", "inspection", "evidence", "synthesis", "knowledge"]


class ResearchCandidate(Contract):
    navigation_locator: Literal[True] | None = Field(default=None, exclude_if=lambda v: v is None)
    curated_source_id: Reference | None = Field(default=None, exclude_if=lambda v: v is None)
    discovery_capability_refs: tuple[Reference, ...] = Field(default=(), max_length=10)
    url: HttpUrl
    title: BriefText | None = None
    eligibility: Literal["UNKNOWN", "ELIGIBLE", "DENIED"] = "UNKNOWN"
    reason: BriefText | None = None


class InspectionAttempt(Contract):
    """Bounded acquisition feedback, never evidence or permission to retry."""

    version: Literal["v0.1", "v0.2"] = "v0.1"
    tool_operation_ref: Reference | None = Field(default=None, exclude_if=lambda v: v is None)
    omitted_sections: int = Field(default=0, ge=0, le=50, exclude_if=lambda v: not v)
    feedback_note: (
        Literal["COMPACTED", "MENU_PARTIAL", "DUPLICATE_MENU", "SOURCE_METADATA_UNAVAILABLE"] | None
    ) = Field(default=None, exclude_if=lambda v: v is None)
    request: InspectRequest | None = Field(default=None, exclude_if=lambda value: value is None)
    failure_category: InspectionFailureCategory | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    sections: tuple[Annotated[str, Field(min_length=1, max_length=200)], ...] = Field(
        default=(), max_length=50, exclude_if=lambda value: not value
    )
    duplicate_ref: Reference | None = Field(default=None, exclude_if=lambda value: value is None)


class ResearchHistoryItem(Contract):
    inspection: InspectionAttempt | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    curated_source_attribution: dict[str, str] | None = Field(
        default=None, exclude_if=lambda v: v is None
    )
    specializations: tuple[SkillRef, ...] = Field(
        default=(), max_length=2, exclude_if=lambda v: not v
    )
    request_fingerprint: str | None = Field(default=None, exclude_if=lambda value: value is None)
    provider_options: ProviderOptions | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    discovery_capability_ref: Reference | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    discovery_query: str | None = Field(
        default=None, max_length=1000, exclude_if=lambda value: value is None
    )
    registry_options: RegistryOptions | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    tool_status: SourceToolStatus | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    action_ref: Reference
    action: Literal["search", "inspect", "retrieve_knowledge", "finish", "review", "error"]
    summary: BriefText
    observation_refs: tuple[Reference, ...] = Field(default=(), max_length=20)


class ResearchInspectionWindow(Contract):
    """Admitted inspection metadata; section names are locators, never evidence."""

    pdf: PdfPageProvenance | None = Field(default=None, exclude_if=lambda v: v is None)
    extraction_version: Literal["v0.2", "pdf-text-v0.1"] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    observation_ref: Reference
    offset: int = Field(ge=0)
    total_characters: int = Field(ge=0)
    sections: tuple[Annotated[str, Field(min_length=1, max_length=200)], ...] = Field(
        default=(), max_length=50
    )
    source_type: str = Field(min_length=1, max_length=128)
    truncated: bool
    continuation_offset: int | None = Field(
        default=None, ge=0, exclude_if=lambda value: value is None
    )

    @model_validator(mode="after")
    def pdf_coordinates(self) -> "ResearchInspectionWindow":
        if self.pdf is not None and (
            self.offset != self.pdf.text_offset
            or self.total_characters != self.pdf.page_characters
            or self.source_type != "application/pdf"
            or self.extraction_version != "pdf-text-v0.1"
        ):
            raise ValueError("PDF window coordinates differ")
        return self


class ResearchDialogueTurn(Contract):
    """Original retained conversation evidence; never a regenerated transcript."""

    role: Literal["user", "assistant"]
    text: str = Field(min_length=1, max_length=32768, pattern=r"\S")
    evidence_ref: Reference


class ResearchSourceScope(Contract):
    """Operator-owned capability metadata and entry locators; never factual evidence."""

    scope_ref: Reference
    url_prefix: HttpUrl
    entrypoints: tuple[HttpUrl, ...] = Field(default=(), max_length=10)
    rights_ref: Reference
    license_ref: Reference
    description: str | None = Field(default=None, max_length=500)
    allowed_operations: tuple[Literal["fetch", "inspect", "store", "display"], ...] = Field(
        default=(), max_length=4, exclude_if=lambda value: not value
    )


class HistoricalSourceLead(Contract):
    """A locator projected from authorized history, with no current evidence authority."""

    url: HttpUrl
    run_ref: Reference
    observation_ref: Reference
    observed_at: AwareDatetime
    status: str = Field(max_length=1000)
    authority: Literal["HISTORICAL_CONTEXT_ONLY"] = "HISTORICAL_CONTEXT_ONLY"
    eligibility: Literal["UNKNOWN"] = "UNKNOWN"


class SourceAccessSnapshot(Contract):
    """Admission metadata for exact durable replay, with no operation authority."""

    version: Literal["source-access-snapshot-v0.1"] = "source-access-snapshot-v0.1"
    source_access: SourceAccessObservation
    source_scope_fingerprints: tuple[Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")], ...] = Field(
        default=(), max_length=50
    )
    source_scopes_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")


class ResearchInput(Contract):
    quotation_sources: (
        dict[Reference, Literal["DISPLAY_GRANT", "EXCEPTION_REVIEW_REQUIRED"]] | None
    ) = Field(default=None, exclude_if=lambda value: value is None, max_length=40)
    locator_judgment_version: Literal["v0.1"] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    source_access: SourceAccessObservation | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    correction_context: ResearchCorrectionContext | None = Field(
        default=None, exclude_if=lambda v: v is None
    )

    @model_validator(mode="after")
    def correction_context_binding(self) -> "ResearchInput":
        prior = self.correction_context
        if prior is None:
            return self
        feedback = self.correction_feedback
        if (
            feedback is None
            or prior.review_ref != feedback.assessment_ref
            or prior.review_fingerprint != feedback.assessment_fingerprint
        ):
            raise ValueError("Correction context differs from retained feedback")
        known = {o.observation_ref for o in self.observations}
        findings = {f.finding_ref for f in prior.findings}
        refs = {
            ref
            for a in prior.assessments
            for ref in (a.observation_ref, *a.competing_observation_refs)
        }
        for rendered in prior.rendered_findings:
            if rendered.finding_ref not in findings:
                raise ValueError("Correction rendering has unknown prior finding")
            refs.update(rendered.citation_observation_refs)
        for update in prior.world_updates or ():
            refs.update(update.evidence_refs)
        for issue in feedback.issues:
            if not set(issue.finding_refs).issubset(findings):
                raise ValueError("Correction objection has unknown prior finding")
            refs.update(issue.observation_refs)
        if prior.sufficiency is not None:
            if {c.finding_ref for c in prior.sufficiency.claims} != findings:
                raise ValueError("Correction audit differs from prior findings")
            for group in (
                prior.sufficiency.requirements,
                prior.sufficiency.claims,
                prior.sufficiency.source_origins,
            ):
                for item in group:
                    refs.update(item.observation_refs)
        if not refs.issubset(known):
            raise ValueError("Correction context has unauthorized observation references")
        return self

    @model_validator(mode="after")
    def gap_reference_alignment(self) -> "ResearchInput":
        if self.gap_requirement_refs is not None and (
            self.gap_recovery is None
            or len(self.gap_requirement_refs) != len(self.gap_recovery.requirements)
            or len([r for r in self.gap_requirement_refs if r])
            != len({r for r in self.gap_requirement_refs if r})
        ):
            raise ValueError("gap references must align uniquely with the audit")
        if self.gap_recovery_closure is not None and self.gap_requirement_refs is None:
            raise ValueError("closure feedback requires recovery v0.2")
        return self

    gap_requirement_refs: tuple[Reference | None, ...] | None = Field(
        default=None, max_length=40, exclude_if=lambda v: v is None
    )
    gap_recovery_closure: GapRecoveryClosure | None = Field(
        default=None, exclude_if=lambda v: v is None
    )
    pdf_inspection_version: Literal["v0.1"] | None = Field(
        default=None, exclude_if=lambda v: v is None
    )
    inspection_feedback_version: Literal["v0.1", "v0.2"] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    gap_recovery: SufficiencyReview | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    world_authority_version: Literal["v0.1"] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    correction_feedback: ResearchCorrectionFeedback | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    curated_source_selection: tuple[Reference, ...] | None = Field(
        default=None, max_length=4, exclude_if=lambda v: v is None
    )
    directory_gap_search_available: bool | None = Field(
        default=None, exclude_if=lambda v: v is None
    )
    curated_sources: DirectorySnapshot | None = Field(default=None, exclude_if=lambda v: v is None)
    curated_source_conditions: dict[str, str] = Field(
        default_factory=dict, exclude_if=lambda v: not v
    )
    specialization_catalog: SkillCatalogSnapshot | None = Field(
        default=None, exclude_if=lambda v: v is None
    )
    selected_specializations: tuple[SkillRef, ...] = Field(
        default=(), max_length=2, exclude_if=lambda v: not v
    )
    discovery_catalog_version: Literal["discovery-catalog-v0.1"] = DISCOVERY_CATALOG_VERSION
    discovery_capabilities: tuple[DiscoveryCapability, ...] = Field(default=(), max_length=10)
    historical_source_leads: tuple[HistoricalSourceLead, ...] = Field(default=(), max_length=40)

    focused_scope: FocusedInvestigationScope | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    advisory: dict[str, JsonValue] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    new_world_identity_refs: tuple[WorldIdentity, ...] = Field(default=(), max_length=12)
    world_knowledge_available: bool = False
    world_context: tuple[WorldRevision, ...] = Field(default=(), max_length=12)
    intent: CanonicalIntent
    run_ref: Reference
    historical_context: tuple[HistoricalResearchContext, ...] = Field(default=(), max_length=3)
    discovery_available: bool = True
    source_scopes: tuple[ResearchSourceScope, ...] = Field(default=(), max_length=50)
    original_dialogue: tuple[ResearchDialogueTurn, ...] = Field(default=(), max_length=40)
    dialogue_status: Literal["PARTIAL", "UNAVAILABLE"] = "UNAVAILABLE"
    dialogue_limitations: tuple[BriefText, ...] = Field(default=(), max_length=5)
    observations: tuple[SourceObservation, ...] = Field(default=(), max_length=40)
    inspection_windows: tuple[ResearchInspectionWindow, ...] = Field(default=(), max_length=40)
    candidates: tuple[ResearchCandidate, ...] = Field(default=(), max_length=40)
    history: tuple[ResearchHistoryItem, ...] = Field(default=(), max_length=40)
    evaluator_objections: tuple[BriefText, ...] = Field(default=(), max_length=20)
    remaining_actions: int = Field(ge=0, le=40)
    observed_at: AwareDatetime

    @model_validator(mode="after")
    def inspection_lineage(self) -> "ResearchInput":
        if self.specialization_catalog is None:
            if self.selected_specializations:
                raise ValueError("specialization selection requires an admitted catalog")
        else:
            if (
                self.specialization_catalog.responsibility != "understand-world"
                or self.specialization_catalog.task_scope != "investigation"
            ):
                raise ValueError(
                    "Research requires an understand-world investigation skill catalog"
                )
            validate_selection(self.specialization_catalog, self.selected_specializations)
        capability_refs = [item.capability_ref for item in self.discovery_capabilities]
        tool_names = [item.tool_name for item in self.discovery_capabilities]
        if len(set(capability_refs)) != len(capability_refs) or len(set(tool_names)) != len(
            tool_names
        ):
            raise ValueError("duplicate discovery catalog identity")
        observation_refs = {item.observation_ref for item in self.observations}
        window_refs = [item.observation_ref for item in self.inspection_windows]
        if len(set(window_refs)) != len(window_refs):
            raise ValueError("duplicate inspection window observation")
        if not set(window_refs).issubset(observation_refs):
            raise ValueError("inspection window lacks admitted observation")
        sources = {item.observation_ref: item for item in self.observations}
        for window in self.inspection_windows:
            if window.continuation_offset is not None and window.continuation_offset != min(
                window.total_characters,
                window.offset + len(sources[window.observation_ref].excerpt or ""),
            ):
                raise ValueError("continuation offset differs from admitted inspected window")
        return self


class ResearchDecision(Contract):
    specializations: tuple[SkillRef, ...] = Field(default=(), max_length=2)
    provider_options: ProviderOptions | None = None
    revalidation_reason: str | None = Field(default=None, min_length=1, max_length=1000)
    discovery_choices: tuple[DiscoveryChoice, ...] = Field(default=(), max_length=3)
    discovery_capability_ref: Reference | None = None
    registry_options: RegistryOptions | None = None

    action: Literal["search", "search_parallel", "inspect", "retrieve_knowledge", "finish"]
    knowledge_query: WorldQuery | None = None
    skill: ResearchSkill
    summary: BriefText
    gaps: tuple[BriefText, ...] = Field(default=(), max_length=20)
    query: str | None = Field(default=None, min_length=1, max_length=1000)
    url: HttpUrl | None = None
    offset: int = Field(default=0, ge=0, le=1_000_000)
    section: str | None = Field(default=None, min_length=1, max_length=200)

    @model_validator(mode="after")
    def action_arguments(self) -> "ResearchDecision":
        if self.action == "search_parallel":
            if not 2 <= len(self.discovery_choices) <= 3 or (
                self.query is not None
                or self.url is not None
                or self.knowledge_query is not None
                or self.offset
                or self.section
                or self.discovery_capability_ref is not None
                or self.registry_options is not None
                or self.provider_options is not None
                or self.revalidation_reason is not None
            ):
                raise ValueError("parallel search requires only two or three explicit choices")
            return self
        if self.discovery_choices:
            raise ValueError("discovery choices only apply to parallel search")
        if self.action != "search" and (
            self.discovery_capability_ref is not None
            or self.registry_options is not None
            or self.provider_options is not None
            or self.revalidation_reason is not None
        ):
            raise ValueError("discovery selection only applies to search")
        if self.action == "retrieve_knowledge":
            if (
                self.knowledge_query is None
                or self.query
                or self.url
                or self.offset
                or self.section
            ):
                raise ValueError("knowledge retrieval needs only a bounded knowledge query")
            return self
        if self.knowledge_query is not None:
            raise ValueError("knowledge query only applies to retrieval")
        if self.action == "search":
            if not self.query or self.url is not None or self.offset or self.section:
                raise ValueError("search needs only a query")
        elif self.action == "inspect":
            if self.url is None or self.query is not None:
                raise ValueError("inspection needs a URL, not a query")
        elif self.query is not None or self.url is not None or self.offset or self.section:
            raise ValueError("finish cannot execute a tool")
        return self


class DirectoryResearchDecision(ResearchDecision):
    """Optional v0.2 discovery advice, selected in the existing material decision."""

    curated_source_ids: tuple[Reference, ...] = Field(default=(), max_length=4)
    directory_gap_target: BriefText | None = None


class GapResearchDecision(ResearchDecision):
    """Recovery v0.2 wire; descriptions in gaps are advisory, refs select scope."""

    requirement_refs: tuple[Reference, ...] = Field(default=(), max_length=20)


class DirectoryGapResearchDecision(DirectoryResearchDecision):
    requirement_refs: tuple[Reference, ...] = Field(default=(), max_length=20)


class WorldSynthesisUpdates(Contract):
    """Model proposes changes; trusted consulted revisions are never model output."""

    updates: tuple[WorldUpdate, ...] = Field(default=(), max_length=12)


class WorldResearchSynthesis(Contract):
    """World synthesis wire contract v0.1; application binds the review envelope."""

    world_knowledge: WorldSynthesisUpdates | None = None
    outcome: ResearchOutcome
    briefing: Briefing
    assessments: tuple[EvidenceAssessment, ...] = Field(max_length=600)
