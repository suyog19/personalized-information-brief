"""Pinned optional research contracts shared by execution and publication validation."""

from typing import Literal

from pydantic import JsonValue

from pib.agents.research.attention import (
    ATTENTION_PROMPT_VERSION,
    ATTENTION_REVIEW_PROMPT_VERSION,
    COMMITMENT_AUTHORITY_CAPABILITY,
    COMMITMENT_AUTHORITY_VERSION,
)
from pib.agents.research.inspection_denials import DENIAL_GUARD, DENIAL_GUARD_VERSION
from pib.agents.research.inspection_retry import INSPECTION_RETRY, INSPECTION_RETRY_VERSION
from pib.agents.research.skills import WORLD_SYNTHESIS_VERSION
from pib.application.capabilities import CapabilitySettings
from pib.core.brief_quotation import QUOTATION_DELIVERY_CAPABILITY, QUOTATION_DELIVERY_VERSION
from pib.core.errors import ErrorCategory
from pib.core.final_brief import INCREMENTAL_WRITING_VERSION, READER_COMPOSITION_VERSIONS
from pib.core.world import WORLD_CONTEXT_VERSION, WORLD_RETRIEVAL_VERSION
from pib.runtime.models import StartRequest
from pib.runtime.policy import fail
from pib.tools.access_challenge import ACCESS_CHALLENGE, ACCESS_CHALLENGE_VERSION
from pib.tools.host_denials import INSPECTION_HOST_DENIALS, INSPECTION_HOST_DENIALS_VERSION
from pib.tools.inspection_find import INSPECTION_FIND, INSPECTION_FIND_VERSION
from pib.tools.query_refusal import QUERY_REFUSAL, QUERY_REFUSAL_VERSION

FEEDBACK_VERSIONS: tuple[Literal["v0.1", "v0.2"], ...] = ("v0.1", "v0.2")


def research_capability_snapshot(
    *,
    qualified_rendering: bool = True,
    attention_correction: bool = True,
    attention_commitment_authority: bool = True,
    snapshot_locator_metadata: bool = True,
    source_rights_correction: bool = True,
    inspection_feedback: bool = True,
    inspection_feedback_version: Literal["v0.1", "v0.2"] = "v0.2",
    inspection_denial_guard: bool = False,
    html_selection: bool = True,
    pdf_inspection: bool = True,
    checkpoint_references: bool = True,
    quote_source_span: bool = True,
    evidence_isolation: bool = True,
    source_access: bool = True,
    reader_composition: bool = True,
    reader_composition_version: Literal["v0.1", "v0.2", "v0.3"] = "v0.3",
    selected_writing: bool = True,
    selected_writing_version: Literal["v0.1", "v0.3"] = "v0.1",
) -> dict[str, JsonValue]:
    """Supported optional contracts for new admissions; not another enable switch.

    Keep the Runtime/programme envelope stable for accepted plans and in-flight
    recovery. New launches pin these exact component versions independently.
    """
    return {
        "version": "research-capabilities-v0.1",
        "versions": {
            **(
                {"brief-selected-writing": selected_writing_version}
                if selected_writing and qualified_rendering
                else {}
            ),
            **(
                {"brief-reader-composition": reader_composition_version}
                if reader_composition
                else {}
            ),
            **({"research-source-access": "v0.1"} if source_access else {}),
            **({"research-evidence-isolation": "v0.1"} if evidence_isolation else {}),
            **({"research-quote-source-span": "v0.1"} if quote_source_span else {}),
            **({"research-checkpoint-references": "v0.1"} if checkpoint_references else {}),
            "research-correction-context": "v0.1",
            "research-evidence-gap-recovery": "v0.2",
            "research-finishing-capacity": "v0.2",
            **({"snapshot-locator-metadata": "v0.1"} if snapshot_locator_metadata else {}),
            **({"pdf-inspection": "v0.1"} if pdf_inspection else {}),
            **({"html-inspection": "v0.2"} if html_selection else {}),
            **(
                {"research-inspection-feedback": inspection_feedback_version}
                if inspection_feedback
                else {}
            ),
            **({DENIAL_GUARD: DENIAL_GUARD_VERSION} if inspection_denial_guard else {}),
            **({"brief-source-rights-correction": "v0.1"} if source_rights_correction else {}),
            "attention": "v0.1",
            "brief-rendering": "v0.2",
            **({"brief-qualified-rendering": "v0.1"} if qualified_rendering else {}),
            "attention-review": "v0.1",
            **({"attention-correction": "v0.1"} if attention_correction else {}),
            **(
                {COMMITMENT_AUTHORITY_CAPABILITY: COMMITMENT_AUTHORITY_VERSION}
                if attention_commitment_authority
                else {}
            ),
            "attention-qualifications": "v0.9",
            "attention-qualification-prompt": "attention-proposal-v0.8",
            "attention-qualification-review-prompt": "attention-review-v0.7",
            "attention-proposal-prompt": ATTENTION_PROMPT_VERSION,
            "attention-review-prompt": ATTENTION_REVIEW_PROMPT_VERSION,
            "world-attention-boundary": "v0.1",
            "attention-research-boundary": "v0.1",
            "world-knowledge": "v0.1",
            "world-retrieval": WORLD_RETRIEVAL_VERSION,
            "world-context": WORLD_CONTEXT_VERSION,
            "world-synthesis": WORLD_SYNTHESIS_VERSION,
            "world-publication": "v0.2",
            "world-review": "v0.7",
            "world-continuity": "v0.1",
            "world-relationships": "v0.1",
            "world-brief-fidelity": "v0.4",
        },
    }


def component_versions(start: StartRequest) -> dict[str, str]:
    pinned = start.input.get("research_capabilities")
    result = dict(start.versions.capability_versions)
    # The remedy is opt-in only in the immutable optional snapshot. Never add it
    # to the strict Runtime root or infer it from current/default capabilities.
    if (
        result.get("research-evidence-gap-recovery") == "v0.3"
        or {
            "snapshot-locator-metadata",
            "research-review-remedy",
            "research-sequence-feasibility",
            "research-correction-privacy",
            "research-review-acquisition",
            "research-locator-judgment",
            "brief-reader-composition",
            "brief-selected-writing",
            QUOTATION_DELIVERY_CAPABILITY,
            COMMITMENT_AUTHORITY_CAPABILITY,
            DENIAL_GUARD,
            INSPECTION_RETRY,
            ACCESS_CHALLENGE,
            INSPECTION_FIND,
            INSPECTION_HOST_DENIALS,
            QUERY_REFUSAL,
        }
        & result.keys()
    ):
        raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_CAPABILITY_VERSION_UNSUPPORTED")
    if pinned is not None:
        admitted = CapabilitySettings.model_validate(start.input.get("admin_capabilities", {}))
        # Validate the exact legacy snapshot shape as well as new admissions.
        # This copy is for membership validation ONLY: dispatch below reads the
        # original durable pin. Absence must retain the root's v0.1 semantics.
        candidate = pinned
        pinned_versions = pinned.get("versions") if isinstance(pinned, dict) else None
        if isinstance(pinned_versions, dict) and DENIAL_GUARD in pinned_versions:
            if (
                pinned_versions[DENIAL_GUARD] != DENIAL_GUARD_VERSION
                or pinned_versions.get("research-inspection-feedback") != "v0.2"
                or pinned_versions.get("research-source-access") != "v0.1"
            ):
                raise fail(
                    ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_CAPABILITY_VERSION_UNSUPPORTED"
                )
        remedy = isinstance(pinned_versions, dict) and "research-review-remedy" in pinned_versions
        sequence = (
            isinstance(pinned_versions, dict) and "research-sequence-feasibility" in pinned_versions
        )
        correction_privacy = (
            isinstance(pinned_versions, dict) and "research-correction-privacy" in pinned_versions
        )
        if (
            correction_privacy
            and isinstance(pinned_versions, dict)
            and (
                pinned_versions["research-correction-privacy"] != "v0.1"
                or not sequence
                or pinned_versions.get("research-correction-context") != "v0.1"
                or result.get("model-post-response-child") != "v0.1"
                or start.limits.output_capacity_policy is None
                or start.limits.max_attempts != 1
            )
        ):
            raise fail(
                ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_CAPABILITY_VERSION_UNSUPPORTED"
            )
        acquisition = (
            isinstance(pinned_versions, dict) and "research-review-acquisition" in pinned_versions
        )
        inspection_retry = isinstance(pinned_versions, dict) and INSPECTION_RETRY in pinned_versions
        access_challenge = isinstance(pinned_versions, dict) and ACCESS_CHALLENGE in pinned_versions
        inspection_find = isinstance(pinned_versions, dict) and INSPECTION_FIND in pinned_versions
        host_denials = (
            isinstance(pinned_versions, dict) and INSPECTION_HOST_DENIALS in pinned_versions
        )
        query_refusal = isinstance(pinned_versions, dict) and QUERY_REFUSAL in pinned_versions
        if query_refusal and (
            not isinstance(pinned_versions, dict)
            or pinned_versions[QUERY_REFUSAL] != QUERY_REFUSAL_VERSION
        ):
            raise fail(
                ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_CAPABILITY_VERSION_UNSUPPORTED"
            )
        if host_denials and (
            not isinstance(pinned_versions, dict)
            or pinned_versions[INSPECTION_HOST_DENIALS] != INSPECTION_HOST_DENIALS_VERSION
            # Host denials extend the denial guard's retained denials and scoped arguments.
            or pinned_versions.get(DENIAL_GUARD) != DENIAL_GUARD_VERSION
        ):
            raise fail(
                ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_CAPABILITY_VERSION_UNSUPPORTED"
            )
        if inspection_find and (
            not isinstance(pinned_versions, dict)
            or pinned_versions[INSPECTION_FIND] != INSPECTION_FIND_VERSION
            # Find travels only with denial-guarded (scoped) tool arguments and decisions.
            or pinned_versions.get(DENIAL_GUARD) != DENIAL_GUARD_VERSION
        ):
            raise fail(
                ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_CAPABILITY_VERSION_UNSUPPORTED"
            )
        if access_challenge and (
            not isinstance(pinned_versions, dict)
            or pinned_versions[ACCESS_CHALLENGE] != ACCESS_CHALLENGE_VERSION
            # Recognition travels only with denial-guarded (scoped) tool arguments.
            or pinned_versions.get(DENIAL_GUARD) != DENIAL_GUARD_VERSION
        ):
            raise fail(
                ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_CAPABILITY_VERSION_UNSUPPORTED"
            )
        # The retry credit borrows the recovery quota, so it is admitted only where
        # sequence feasibility declines ordinary recovery and nothing else acquires.
        if inspection_retry and (
            not isinstance(pinned_versions, dict)
            or pinned_versions[INSPECTION_RETRY] != INSPECTION_RETRY_VERSION
            or not sequence
            or not correction_privacy
            or acquisition
            or pinned_versions.get("research-evidence-gap-recovery") != "v0.2"
        ):
            raise fail(
                ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_CAPABILITY_VERSION_UNSUPPORTED"
            )
        qualified_gap = (
            isinstance(pinned_versions, dict)
            and pinned_versions.get("research-evidence-gap-recovery") == "v0.3"
        )
        locator = (
            isinstance(pinned_versions, dict) and "research-locator-judgment" in pinned_versions
        )
        if isinstance(pinned_versions, dict) and "brief-selected-writing" in pinned_versions:
            if (
                pinned_versions["brief-selected-writing"]
                not in ("v0.1", "v0.2", INCREMENTAL_WRITING_VERSION)
                or pinned_versions.get("brief-qualified-rendering") != "v0.1"
                or pinned_versions.get("brief-rendering") != "v0.2"
            ):
                raise fail(
                    ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_CAPABILITY_VERSION_UNSUPPORTED"
                )
        if isinstance(pinned_versions, dict) and QUOTATION_DELIVERY_CAPABILITY in pinned_versions:
            if (
                pinned_versions[QUOTATION_DELIVERY_CAPABILITY] != QUOTATION_DELIVERY_VERSION
                or pinned_versions.get("brief-selected-writing") != "v0.2"
            ):
                raise fail(
                    ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_CAPABILITY_VERSION_UNSUPPORTED"
                )
        if isinstance(pinned_versions, dict) and "brief-reader-composition" in pinned_versions:
            if (
                not isinstance(pinned_versions["brief-reader-composition"], str)
                or pinned_versions["brief-reader-composition"] not in READER_COMPOSITION_VERSIONS
                or (
                    pinned_versions["brief-reader-composition"] in {"v0.2", "v0.3"}
                    and admitted.enable_brief_composition
                    and result.get("brief-qualification-rendering") != "v0.1"
                )
            ):
                raise fail(
                    ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_CAPABILITY_VERSION_UNSUPPORTED"
                )
        if isinstance(pinned_versions, dict) and (
            (locator and pinned_versions["research-locator-judgment"] != "v0.1")
            or (qualified_gap and not (acquisition and sequence and remedy))
        ):
            raise fail(
                ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_CAPABILITY_VERSION_UNSUPPORTED"
            )
        if isinstance(pinned_versions, dict) and "snapshot-locator-metadata" in pinned_versions:
            if pinned_versions["snapshot-locator-metadata"] != "v0.1":
                raise fail(
                    ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_CAPABILITY_VERSION_UNSUPPORTED"
                )
        if (
            acquisition
            and isinstance(pinned_versions, dict)
            and (
                pinned_versions["research-review-acquisition"] != "v0.1"
                or pinned_versions.get("research-review-remedy") != "v0.1"
                or pinned_versions.get("research-sequence-feasibility") != "v0.1"
            )
        ):
            raise fail(
                ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_CAPABILITY_VERSION_UNSUPPORTED"
            )
        if (
            sequence
            and isinstance(pinned_versions, dict)
            and (
                pinned_versions["research-sequence-feasibility"] != "v0.1"
                or pinned_versions.get("research-evidence-gap-recovery") not in {"v0.2", "v0.3"}
                or pinned_versions.get("research-finishing-capacity") != "v0.2"
                or result.get("research-revision") != "v0.2"
            )
        ):
            raise fail(
                ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_CAPABILITY_VERSION_UNSUPPORTED"
            )
        if (
            isinstance(pinned_versions, dict)
            and remedy
            and (
                pinned_versions["research-review-remedy"] != "v0.1"
                or pinned_versions.get("research-evidence-gap-recovery") not in {"v0.2", "v0.3"}
                or pinned_versions.get("research-finishing-capacity") != "v0.2"
                or result.get("research-revision") != "v0.2"
                or result.get("evidence-sufficiency") != "v0.1"
            )
        ):
            raise fail(
                ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_CAPABILITY_VERSION_UNSUPPORTED"
            )
        if isinstance(pinned, dict) and isinstance(pinned_versions, dict):
            candidate_versions = {
                "research-source-access": "v0.1",
                "research-correction-context": "v0.1",
                "research-evidence-gap-recovery": "v0.2",
                "research-finishing-capacity": "v0.2",
                **pinned_versions,
            }
            candidate_versions.pop("brief-reader-composition", None)
            candidate_versions.pop("brief-selected-writing", None)
            candidate_versions.pop(QUOTATION_DELIVERY_CAPABILITY, None)
            candidate_versions.pop(DENIAL_GUARD, None)
            if (
                candidate_versions.pop(
                    COMMITMENT_AUTHORITY_CAPABILITY, COMMITMENT_AUTHORITY_VERSION
                )
                != COMMITMENT_AUTHORITY_VERSION
            ):
                raise fail(
                    ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_CAPABILITY_VERSION_UNSUPPORTED"
                )
            if remedy:
                candidate_versions.pop("research-review-remedy")
            if sequence:
                candidate_versions.pop("research-sequence-feasibility")
            if correction_privacy:
                candidate_versions.pop("research-correction-privacy")
            if acquisition:
                candidate_versions.pop("research-review-acquisition")
            if inspection_retry:
                candidate_versions.pop(INSPECTION_RETRY)
            if access_challenge:
                candidate_versions.pop(ACCESS_CHALLENGE)
            if inspection_find:
                candidate_versions.pop(INSPECTION_FIND)
            if host_denials:
                candidate_versions.pop(INSPECTION_HOST_DENIALS)
            if query_refusal:
                candidate_versions.pop(QUERY_REFUSAL)
            if qualified_gap:
                candidate_versions["research-evidence-gap-recovery"] = "v0.2"
            candidate_versions.pop("snapshot-locator-metadata", None)
            if locator:
                candidate_versions.pop("research-locator-judgment")
            candidate = {
                **pinned,
                "versions": candidate_versions,
            }
        if candidate not in tuple(
            research_capability_snapshot(
                reader_composition=False,
                selected_writing=False,
                qualified_rendering=rendering,
                attention_correction=correction,
                attention_commitment_authority=False,
                source_rights_correction=rights,
                inspection_feedback=feedback,
                inspection_feedback_version=feedback_version,
                html_selection=html_selection,
                pdf_inspection=pdf_inspection,
                checkpoint_references=checkpoint_references,
                quote_source_span=quote_source_span,
                evidence_isolation=evidence_isolation,
                snapshot_locator_metadata=False,
            )
            for rendering in (False, True)
            for correction in (False, True)
            for rights in (False, True)
            for feedback in (False, True)
            for feedback_version in FEEDBACK_VERSIONS
            for html_selection in (False, True)
            for pdf_inspection in (False, True)
            for checkpoint_references in (False, True)
            for quote_source_span in (False, True)
            for evidence_isolation in (False, True)
        ):
            raise fail(
                ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_CAPABILITY_VERSION_UNSUPPORTED"
            )
        assert isinstance(pinned, dict) and isinstance(pinned["versions"], dict)
        # A legacy optional snapshot cannot inherit a newly supported envelope flag.
        result.pop("brief-reader-composition", None)
        result.pop("brief-selected-writing", None)
        result.pop("brief-qualified-rendering", None)
        result.pop("attention-correction", None)
        result.pop("brief-source-rights-correction", None)
        result.pop("research-inspection-feedback", None)
        result.pop("html-inspection", None)
        result.pop("pdf-inspection", None)
        result.pop("snapshot-locator-metadata", None)
        result.pop("research-checkpoint-references", None)
        result.pop("research-quote-source-span", None)
        result.pop("research-evidence-isolation", None)
        result.pop("research-correction-context", None)
        result.pop("research-source-access", None)
        source_binding = start.input.get("source_binding")
        for key, value in pinned["versions"].items():
            enabled = (
                admitted.enable_brief_composition and admitted.enable_attention_intelligence
                if key in {"brief-selected-writing", QUOTATION_DELIVERY_CAPABILITY}
                else isinstance(source_binding, dict) and source_binding.get("mode") == "SNAPSHOT"
                if key == "snapshot-locator-metadata"
                else True
                if key
                in {
                    "research-source-access",
                    "research-inspection-feedback",
                    DENIAL_GUARD,
                    "research-checkpoint-references",
                    "research-quote-source-span",
                    "research-evidence-isolation",
                    "html-inspection",
                    "pdf-inspection",
                    "research-evidence-gap-recovery",
                    "research-finishing-capacity",
                    "research-correction-context",
                    "research-review-remedy",
                    "research-sequence-feasibility",
                    "research-correction-privacy",
                    "research-review-acquisition",
                    "research-locator-judgment",
                    INSPECTION_RETRY,
                    ACCESS_CHALLENGE,
                    INSPECTION_FIND,
                    INSPECTION_HOST_DENIALS,
                    QUERY_REFUSAL,
                }
                else admitted.enable_brief_composition
                if key in {"brief-source-rights-correction", "brief-reader-composition"}
                else admitted.enable_attention_intelligence
                if key.startswith("attention")
                or key in {"brief-rendering", "brief-qualified-rendering"}
                else admitted.enable_world_knowledge
            )
            result.pop(key, None)
            if enabled:
                result[key] = str(value)
    return result
