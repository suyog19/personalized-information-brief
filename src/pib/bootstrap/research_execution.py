"""Adaptive research binding on the existing PII Runtime, not another workflow."""

import json
import os
import re
from collections.abc import Awaitable, Callable, Sequence
from contextlib import AbstractContextManager, nullcontext
from typing import Any, Literal, Protocol, cast

from pydantic import BaseModel, ValidationError

from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget
from pib.adapters.research_tools.discovery_metadata import optional_metadata
from pib.adapters.research_tools.http import SourceDenied, admitted_url
from pib.agents.brief_composer import BriefComposer
from pib.agents.research.agent import (
    ResearchAgent,
    ResearchReviewer,
    research_input_json,
    research_investigation_binding,
)
from pib.agents.research.attention import (
    ATTENTION_PROMPT_VERSION,
    ATTENTION_REVIEW_PROMPT_VERSION,
    COMMITMENT_AUTHORITY_CAPABILITY,
    COMMITMENT_AUTHORITY_VERSION,
)
from pib.agents.research.compact import COMPACT_CAPABILITY, COMPACT_PROMPT_VERSION
from pib.agents.research.discovery import (
    discovery_fingerprint,
    discovery_requests,
    historical_source_leads,
)
from pib.agents.research.fulfilment import assess_fulfilment
from pib.agents.research.inspection_denials import (
    DENIAL_GUARD,
    DENIAL_GUARD_VERSION,
    GuardedResearchDecision,
    InspectionDenial,
    candidate_denials,
)
from pib.agents.research.inspection_feedback import (
    inspection_parameters,
    inspection_url,
    project_history,
)
from pib.agents.research.inspection_find import decision_find
from pib.agents.research.inspection_retry import (
    INSPECTION_RETRY,
    INSPECTION_RETRY_VERSION,
    record_inspection_outcome,
    retry_credit,
)
from pib.agents.research.models import (
    DirectoryResearchDecision,
    InspectionAttempt,
    QuotationResearchInput,
    ResearchCandidate,
    ResearchDecision,
    ResearchDialogueTurn,
    ResearchHistoryItem,
    ResearchInput,
    ResearchInspectionWindow,
    ResearchSourceScope,
    SourceAccessSnapshot,
    WorldResearchSynthesis,
)
from pib.agents.research.skills import (
    AGENT_VERSION,
    PROMPT_VERSION,
    REVIEW_VERSION,
    SCHEMA_VERSION,
    WORLD_SYNTHESIS_VERSION,
)
from pib.agents.research.specializations import default_specialization_catalog
from pib.application.attention import AttentionIntelligence
from pib.application.capabilities import CapabilityReader, DisabledCapabilities
from pib.application.personalization import presentation_context
from pib.application.ports import TrackingRepository
from pib.application.research import ResearchOperationGate
from pib.application.research_capabilities import component_versions
from pib.application.research_capabilities import (
    research_capability_snapshot as research_capability_snapshot,
)
from pib.application.research_history import ResearchHistoryPort
from pib.application.research_personalization import PersonalResearchState
from pib.application.research_sequence import ResearchSequence, finishing_roles
from pib.application.user_understanding import PrivacyReview, TaskPrivacyReview
from pib.application.workbench import ConversationHistoryPort
from pib.application.world import WorldKnowledge, WorldResearchTool
from pib.core.attention import AttentionNeed, AttentionProposalV04, attention_selection
from pib.core.brief_quotation import (
    QUOTATION_DELIVERY_CAPABILITY,
    QUOTATION_DELIVERY_VERSION,
    BriefQuotation,
    quotation_candidates,
)
from pib.core.errors import ErrorCategory, PortError
from pib.core.evidence_gap_recovery import (
    GapRecoveryClosure,
    material_gap_references,
    material_gaps,
    recovery_remaining,
)
from pib.core.final_brief import (
    COMPOSER_VERSION,
    FIDELITY_VERSION,
    INCREMENTAL_FIDELITY,
    INCREMENTAL_WRITING_PROMPT,
    INCREMENTAL_WRITING_VERSION,
    QUOTED_FIDELITY,
    QUOTED_WRITING_PROMPT,
    READER_COMPOSITION_VERSIONS,
    SELECTED_WRITING_PROMPT,
    BriefComposition,
    composition_input,
    selected_writing_profile,
)
from pib.core.fulfilment import (
    DEMO_FULFILMENT_RESPONSE_VERSION,
    DEMO_FULFILMENT_VERSION,
    FULFILMENT_CAPABILITY_VERSION,
    FULFILMENT_VERSION,
    fulfilment_capabilities,
)
from pib.core.research import ResearchPublication, SourceObservation
from pib.core.research_correction import (
    RESEARCH_CORRECTION_VERSION,
    ResearchCorrectionFeedback,
    research_correction_eligible,
)
from pib.core.research_correction_context import CorrectionContextOverflow, correction_context
from pib.core.research_remedy import (
    ReviewRemedyCheckpoint,
    acquisition_requirement_refs,
    classify_review_remedy,
    remedy_checkpoint,
    remedy_fingerprint,
)
from pib.core.research_review import (
    ResearchReviewResponse,
    research_revision_allowed,
)
from pib.core.research_sufficiency import SUFFICIENCY_VERSION
from pib.core.types import VersionEnvelope
from pib.core.world import (
    WORLD_CONTEXT_VERSION,
    WORLD_RETRIEVAL_VERSION,
    WorldRevision,
    allocated_world_refs,
    merge_world_context,
)
from pib.identity.models import AuthorizationRequest, Principal
from pib.identity.ports import AuthorizationPort
from pib.memory.personalization import AdvisoryContext, PersonalizationPort
from pib.memory.research_privacy import (
    contains_research_secret_or_payment_data,
    mask_research_opaque_identities,
)
from pib.memory.source_passages import restricted_passages
from pib.memory.task_privacy import (
    TaskPrivacyBuilder,
    TypedTaskPrivacyReview,
    canonical_bindings,
    observation_bindings,
    public_research_boundary,
    shared_world_boundary,
)
from pib.model.binding import ModelBinding, model_binding
from pib.model.capacity import input_bytes, operation_role
from pib.model.execution import guarded_model_call
from pib.model.models import ModelRequest, ModelResponse
from pib.model.ports import ModelPort
from pib.model.prospective import ProspectiveModelTail
from pib.model.reservation import quote_model_request
from pib.model.schema import structured_schema
from pib.observability.ports import TelemetryPort
from pib.persistence.final_briefs import publication_source_catalog
from pib.persistence.models import ConversationEvidence
from pib.persistence.ports import CanonicalIntentRepository
from pib.persistence.research import ResearchRepository, ResearchStorageRecord
from pib.persistence.research_execution import (
    ACADEMIC_DEMO_CORRECTION_PROFILE,
    ResearchCompletion,
    ResearchEvent,
    ResearchFinancialStatus,
    ResearchLaunch,
    ResearchProgram,
    SourcePermit,
    utc_now,
)
from pib.runtime.execution import Intake, StepResult
from pib.runtime.feasibility import RemainingSequence, check_sequence_capacity, sequence_scope
from pib.runtime.model import DurableModelGateway
from pib.runtime.models import ResumeRequest, StartRequest
from pib.runtime.persistence import RuntimeOperationRepository
from pib.runtime.policy import fail, fingerprint
from pib.runtime.records import (
    AgentRunRecord,
    OperationKind,
    OperationStatus,
    RuntimeOperationRecord,
)
from pib.runtime.tool import RuntimeTool, tool_operation_ref
from pib.runtime.tool_batch import execute_tool_batch
from pib.source_directory import (
    CuratedSource,
    DirectoryConfigurationError,
    DirectorySnapshot,
    SourceDirectory,
)
from pib.specialization import Responsibility, SkillCatalogSnapshot, SkillRef, SpecializationCatalog
from pib.specialization.consumption import SpecializationSession, selection_privacy_document
from pib.tools.access_challenge import ACCESS_CHALLENGE, ACCESS_CHALLENGE_VERSION
from pib.tools.discovery import DISCOVERY_CATALOG_VERSION, DiscoveryCapability, DiscoveryChoice
from pib.tools.host_denials import (
    INSPECTION_HOST_DENIALS,
    INSPECTION_HOST_DENIALS_VERSION,
    url_host,
)
from pib.tools.inspection_find import INSPECTION_FIND, INSPECTION_FIND_VERSION
from pib.tools.models import ToolPolicy, ToolRequest, ToolResponse
from pib.tools.ports import ToolProvider
from pib.tools.query_refusal import (
    QUERY_REFUSAL,
    QUERY_REFUSAL_CODE,
    QUERY_REFUSAL_VERSION,
    QUERY_REFUSED_SUMMARY,
)
from pib.tools.research import (
    InspectionResult,
    InspectRequest,
    ScopedInspectRequest,
    SearchResult,
    SourceToolStatus,
)
from pib.tools.source_policy import PolicyUnavailable

RESEARCH_DEFINITION = AGENT_VERSION


def bounded_candidates(
    candidates: list[ResearchCandidate], *, html_selection: bool = False
) -> list[ResearchCandidate]:
    if not html_selection:
        return candidates[-40:]  # Exact legacy continuation behavior.
    leads = [item for item in candidates if not item.navigation_locator][-40:]
    navigation = [item for item in candidates if item.navigation_locator]
    remaining = 40 - len(leads)
    return leads + (navigation[-remaining:] if remaining else [])


def model_inspection_windows(
    windows: tuple[ResearchInspectionWindow, ...], observations: tuple[SourceObservation, ...]
) -> tuple[ResearchInspectionWindow, ...]:
    by_ref = {o.observation_ref: o for o in observations}
    result = []
    for window in windows:
        observation = by_ref.get(window.observation_ref)
        if window.pdf is not None and observation is not None:
            if window.pdf != observation.pdf:
                raise fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_PDF_CONTEXT_MISMATCH")
            # Full mandatory provenance/limitations remain once, on the observation.
            result.append(window.model_copy(update={"pdf": None}))
        else:
            result.append(window)
    return tuple(result)


def private_discovery_arguments(requests: Sequence[ToolRequest], principal: Principal) -> bool:
    """Discovery arguments that must never reach a provider."""
    for request in requests:
        public_arguments = json.dumps(request.arguments, sort_keys=True)
        if contains_research_secret_or_payment_data(request.arguments) or any(
            identity in public_arguments
            for identity in (principal.user_id, principal.tenant_id)
            if identity
        ):
            return True
    return False


def inspection_feedback(
    request: InspectRequest,
    result: InspectionResult,
    history: tuple[ResearchHistoryItem, ...],
    operation_ref: str | None = None,
) -> tuple[str, InspectionAttempt]:
    """Project unsuccessful attempts without promoting locators to evidence.

    Identity ignores only the HTTP fragment and feedback opt-in. Query ordering,
    exact section text and window size remain meaningful acquisition parameters.
    This projected duplicate reference is advisory. Dispatch uses its own versioned guard.
    """
    parameters = inspection_parameters(request)
    identity = fingerprint(parameters)
    previous = next(
        (
            h.action_ref
            for h in reversed(history)
            if h.inspection and h.request_fingerprint == identity
        ),
        None,
    )
    safe_request = None
    if result.status != SourceToolStatus.DENIED:
        try:
            admitted_url(str(request.url))
            if not contains_research_secret_or_payment_data(parameters):
                # Tool-only arguments (such as find) never enter the agent's locked schema.
                safe_request = InspectRequest.model_validate(
                    {k: v for k, v in parameters.items() if k in InspectRequest.model_fields}
                )
        except (SourceDenied, ValueError):
            pass
    return identity, InspectionAttempt(
        version="v0.2" if request.feedback_version == "v0.2" else "v0.1",
        tool_operation_ref=operation_ref if result.metadata_version else None,
        request=safe_request,
        failure_category="DENIED"
        if result.status == SourceToolStatus.DENIED
        else result.failure_category,
        duplicate_ref=previous,
    )


def finishing_model_calls(
    *,
    composition: bool,
    attention: bool,
    composition_attempts: int = 2,
    correction: bool = False,
    audit_repair: bool = False,
    reference_repair: bool = False,
) -> int:
    """Leave room for synthesis/review and every enabled downstream attempt.

    This is call headroom, not a financial reservation or publication permission.
    Optional research revisions and skill selection still consume actual limits.
    """
    if composition_attempts not in {1, 2}:
        raise ValueError("composition attempts must be 1 or 2")
    calls = 2 + (2 if correction else 0)  # Synthesis/review, plus one retained-evidence correction.
    if audit_repair:
        calls += 1 + int(correction)  # One possible audit correction per independent review.
    if reference_repair:
        calls += 1 + int(correction)  # Bounded producer correction before fresh review.
    if composition:
        calls += 2 * composition_attempts  # Composer and independent fidelity per attempt.
        if attention:
            calls += 2  # Selection proposal and independent omission review.
    return calls


def correction_capacity_reason(
    record: AgentRunRecord, calls: int, *, additional_steps: int = 1
) -> str | None:
    """Call/step headroom only; future request sizes remain conditional."""
    usage, limits = record.snapshot.usage, record.limits
    if usage.reserved_cost_usd or usage.reserved_tokens:
        return "UNRESOLVED_OPERATIONS"
    if usage.model_calls + calls > limits.max_model_calls:
        return "MODEL_CALL_HEADROOM"
    if usage.steps + additional_steps > limits.max_steps:
        return "STEP_HEADROOM"
    if usage.input_tokens + usage.output_tokens >= limits.max_total_tokens:
        return "TOKEN_HEADROOM"
    if usage.cost_usd >= limits.max_cost_usd:
        return "COST_HEADROOM"
    return None


def correction_request_headroom(
    *,
    finishing: int,
    selectors_before: int,
    selectors_pending: int,
    synthesis_done: bool,
    primary: bool,
    selector: bool,
    completed_repairs: int = 0,
) -> int:
    """Count each unconsumed finishing call, including the current selector, once."""
    calls = (
        finishing - selectors_before - int(synthesis_done) + selectors_pending - completed_repairs
    )
    return calls + int(not primary and not (selector and selectors_pending > 0))


def finishing_selection_calls(
    session: SpecializationSession | None, *, world: bool, composition: bool, attention: bool
) -> int:
    if session is None:
        return 0
    scopes: list[tuple[Responsibility, str, bool]] = [
        ("understand-world", "investigation", False),
        ("understand-world", "research-evaluation", True),
    ]
    if world:
        scopes += [
            ("understand-world", "world-interpretation", False),
            ("recognize-meaningful-change", "change-interpretation", False),
        ]
    if composition:
        scopes += [
            ("decide-what-matters", "brief-composition", False),
            ("decide-what-matters", "brief-evaluation", True),
        ]
        if attention:
            scopes += [
                ("decide-what-matters", "attention", False),
                ("decide-what-matters", "attention-evaluation", True),
            ]
    return session.pending_selection_calls(tuple(scopes))


def timeline_summary(text: str) -> str:
    marker = " \u2026 [truncated]"
    return text if len(text) <= 2000 else text[: 2000 - len(marker)] + marker


def timeline_data(data: dict[str, Any]) -> dict[str, Any]:
    if contains_research_secret_or_payment_data(data):
        raise fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_EVENT_PRIVACY_DENIED")
    encoded = json.dumps(data, sort_keys=True)
    if len(encoded.encode("utf-8")) <= 11000:
        return data
    # Full permitted results remain in durable operation/review/source stores.
    # The bounded timeline explicitly marks a reduced projection instead of
    # failing a schema-valid provider result or silently omitting its existence.
    return {
        "projection_truncated": True,
        "record_fingerprint": fingerprint(data),
        "preview": json.dumps(mask_research_opaque_identities(data), sort_keys=True)[:3000],
        "preview_identities_abbreviated": True,
    }


def research_versions(program: ResearchProgram) -> VersionEnvelope:
    return VersionEnvelope(
        agent_definition=RESEARCH_DEFINITION,
        agent_contract="research-agent-v0.1",
        prompt=PROMPT_VERSION,
        schema_version=SCHEMA_VERSION,
        semantic_policy=REVIEW_VERSION,
        model_provider=program.model_provider,
        model=program.model,
        runtime="pii-runtime-v0.1",
        runtime_configuration=fingerprint(program.model_dump(mode="json")),
        capability_versions={
            **(
                {"research-tool-allocation": program.tool_allocation.version}
                if program.tool_allocation is not None
                else {}
            ),
            "research-finishing-capacity": "v0.1",
            **(
                {
                    "attention": "v0.1",
                    "brief-rendering": "v0.2",
                    "brief-qualified-rendering": "v0.1",
                    "attention-review": "v0.1",
                    "attention-correction": "v0.1",
                    "attention-qualifications": "v0.9",
                    "attention-qualification-prompt": "attention-proposal-v0.8",
                    "attention-qualification-review-prompt": "attention-review-v0.7",
                    "attention-proposal-prompt": ATTENTION_PROMPT_VERSION,
                    "attention-review-prompt": ATTENTION_REVIEW_PROMPT_VERSION,
                    "world-attention-boundary": "v0.1",
                    "attention-research-boundary": "v0.1",
                }
                if program.attention_approval_ref
                else {}
            ),
            "task-privacy": "v0.2",
            "search": "v0.1",
            "discovery-catalog": DISCOVERY_CATALOG_VERSION,
            "discovery-metadata": "v0.1",
            "supporting-quote-whitespace": "v0.2",
            "world-review-authority": "v0.1",
            "research-reuse": "v0.2",
            "discovery-portfolio": "v0.1",
            "tool-batch": "v0.1",
            "inspection": "v0.1",
            "research-storage": "v0.1",
            "research-revision": RESEARCH_CORRECTION_VERSION,
            "research-synthesis-reconciliation": "v0.1",
            "model-post-response-child": "v0.1",
            "research-contradiction": "v0.1",
            "specialization": "v0.3",
            "evidence-sufficiency": SUFFICIENCY_VERSION,
            "research-review-audit-repair": "v0.1",
            "brief-qualification-rendering": "v0.1",
            "research-reference-repair": "v0.2",
            "research-evidence-gap-recovery": "v0.1",
            # New admissions use the compact decision prompt; earlier runs keep theirs.
            COMPACT_CAPABILITY: "v0.1",
            "platform-iam": "v0.3",
            **(
                {"research-personalization": "v0.1"} if program.personalization_approval_ref else {}
            ),
            **(
                {
                    "world-knowledge": "v0.1",
                    "world-retrieval": WORLD_RETRIEVAL_VERSION,
                    "world-context": WORLD_CONTEXT_VERSION,
                    "world-synthesis": WORLD_SYNTHESIS_VERSION,
                    "world-publication": "v0.2",
                    "world-review": "v0.7",
                    "world-continuity": "v0.1",
                    "world-relationships": "v0.1",
                    "world-brief-fidelity": "v0.4",
                }
                if program.world_knowledge_approval_ref
                else {}
            ),
            "fulfilment": FULFILMENT_VERSION,
            "fulfilment-capabilities": FULFILMENT_CAPABILITY_VERSION,
            "research-history": "v0.1",
            "brief-composer": COMPOSER_VERSION,
            "brief-fidelity": FIDELITY_VERSION,
            "final-brief-storage": "v0.1",
            **(
                {
                    "attention": "v0.4",
                    "attention-review": "v0.6",
                    "attention-meaning": "v0.1",
                    "brief-rendering": "v0.3",
                    "attention-proposal-prompt": "attention-proposal-v0.13",
                    "attention-review-prompt": "attention-review-v0.12",
                    "attention-reference-ownership": "v0.1",
                    "brief-fidelity": "brief-fidelity-v0.12",
                }
                if program.communication_meaning_version
                else {}
            ),
        },
    )


class ResearchToolsPort(ToolProvider, Protocol):
    async def revalidate(self, request: ToolRequest, response: ToolResponse) -> None: ...
    async def revalidate_evidence(self, principal: Principal, run_ref: str) -> None: ...
    def policy(self, tool_name: str) -> ToolPolicy: ...
    def catalog(self) -> tuple[bool, tuple[ResearchSourceScope, ...]]: ...
    def discovery_catalog(self) -> tuple[DiscoveryCapability, ...]: ...


class InspectionGate:
    """Keep current directory eligibility beside the existing Runtime operation gate."""

    def __init__(self, gate: ResearchOperationGate, check: Callable[[], Awaitable[None]]) -> None:
        self.gate, self.source_check = gate, check

    async def check(self) -> None:
        await self.gate.check()
        await self.source_check()


_FIXED_MESSAGE = re.compile(r"^[A-Za-z][A-Za-z ,/'()-]{3,160}$")


def output_rejection_reason(error: Exception) -> str:
    """A content-free reason: schema locations/types, or a validator's fixed message.

    Model output and source text never appear: Pydantic errors keep only field paths and
    error types, and free-form messages are kept only when they look like the fixed
    validator sentences (letters and punctuation, no quotes, digits or identifiers).
    """
    if isinstance(error, ValidationError):
        parts = []
        for item in error.errors(include_input=False, include_context=False)[:3]:
            location = ".".join(str(part) for part in item["loc"]) or "output"
            parts.append(f"{location}: {item['type']}")
        more = error.error_count() - len(parts)
        return "schema " + "; ".join(parts) + (f" (+{more} more)" if more > 0 else "")
    message = str(error).strip()
    if isinstance(error, ValueError) and _FIXED_MESSAGE.fullmatch(message):
        return message
    return type(error).__name__


class ResearchSessionRepository(Protocol):
    async def live_record(self, principal: Principal, run_ref: str) -> ResearchStorageRecord: ...
    async def launch(self, principal: Principal, run_ref: str) -> ResearchLaunch | None: ...
    async def program_ready(self, program: ResearchProgram) -> bool: ...
    async def event(
        self, principal: Principal, run_ref: str, event: ResearchEvent
    ) -> ResearchEvent: ...
    async def observations(self, principal: Principal, run_ref: str) -> Any: ...
    async def permits(self, principal: Principal, run_ref: str) -> tuple[SourcePermit, ...]: ...
    async def completion(self, principal: Principal, run_ref: str) -> ResearchCompletion | None: ...
    async def world_commit_status(self, principal: Principal, run_ref: str) -> str | None: ...
    async def store_source(
        self, principal: Principal, run_ref: str, observation: Any, permit: SourcePermit
    ) -> None: ...
    async def finish(
        self,
        principal: Principal,
        run_ref: str,
        intent: Any,
        completion: ResearchCompletion,
        composition: BriefComposition | None = None,
    ) -> None: ...
    async def remaining_budget(self, principal: Principal, launch: ResearchLaunch) -> float: ...
    async def financial_status(
        self, principal: Principal, run_ref: str
    ) -> ResearchFinancialStatus: ...

    async def reserve(
        self,
        principal: Principal,
        launch: ResearchLaunch,
        operation_ref: str,
        amount: float,
        request_fingerprint: str,
        sequence: RemainingSequence | None = None,
    ) -> None: ...
    async def settle(
        self, principal: Principal, launch: ResearchLaunch, operation_ref: str, amount: float
    ) -> None: ...


class ResearchBudgetOperations:
    """Aggregate reservation precedes the existing per-run durable reservation."""

    def __init__(
        self,
        repository: RuntimeOperationRepository,
        sessions: ResearchSessionRepository,
        launch: ResearchLaunch,
        gate: ResearchOperationGate,
    ) -> None:
        self.repository, self.sessions, self.launch, self.gate = repository, sessions, launch, gate
        self.tool_admission: (
            Callable[[RuntimeOperationRecord], Awaitable[RemainingSequence | None]] | None
        ) = None
        self.tool_claimed: Callable[[str], None] | None = None

    async def register_model_child(
        self,
        principal: Principal,
        run_id: str,
        parent_ref: str,
        child_ref: str,
        response_fingerprint: str,
    ) -> RuntimeOperationRecord:
        await self.gate.check()
        register = getattr(self.repository, "register_model_child", None)
        if register is None:
            raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "CORRECTION_SEQUENCE_UNKNOWN")
        return cast(
            RuntimeOperationRecord,
            await register(principal, run_id, parent_ref, child_ref, response_fingerprint),
        )

    async def mark_batch_dispatched(
        self,
        principal: Principal,
        run_id: str,
        batch_ref: str,
        operation_refs: tuple[str, ...],
    ) -> None:
        await self.gate.check()
        await self.repository.mark_batch_dispatched(principal, run_id, batch_ref, operation_refs)

    async def begin_operation(
        self, principal: Principal, operation: RuntimeOperationRecord
    ) -> RuntimeOperationRecord:
        await self.gate.check()
        if operation.kind == OperationKind.TOOL and self.tool_admission is not None:
            plan = await self.tool_admission(operation)
            if plan is not None:
                operation = operation.model_copy(
                    update={
                        "attribution": {
                            **operation.attribution,
                            "remaining_sequence": plan.model_dump(mode="json"),
                        }
                    }
                )
        pinned = self.launch.start.input.get("research_capabilities")
        if pinned is not None:
            operation = operation.model_copy(
                update={
                    "attribution": {**operation.attribution, "research_capabilities": pinned},
                }
            )
        value = operation.attribution.get("cost_reservation", 0)
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            raise fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_RESERVATION_INVALID")
        await self.sessions.reserve(
            principal,
            self.launch,
            operation.operation_ref,
            float(value),
            operation.request_fingerprint,
            **(
                {
                    "sequence": RemainingSequence.model_validate(
                        operation.attribution["remaining_sequence"]
                    )
                }
                if "remaining_sequence" in operation.attribution
                else {}
            ),
        )
        try:
            claimed = await self.repository.begin_operation(principal, operation)
        except PortError as error:
            if error.error.code not in {
                "RESEARCH_CONTENT_STORAGE_DENIED",
                "RESEARCH_CAPABILITY_DISABLED",
            }:
                raise
            # A provider cannot dispatch before a durable Runtime claim. Claim
            # only content-free denial metadata now; existing STARTED identities
            # still raise AMBIGUOUS_OPERATION and must never be zero-settled.
            denial = operation.model_copy(
                update={
                    "request_snapshot": None,
                    "result": None,
                    "error": error.error,
                    "error_code": error.error.code,
                    "attribution": {
                        **operation.attribution,
                        "financial_outcome": "NOT_DISPATCHED",
                    },
                }
            )
            recorder = getattr(self.repository, "record_not_dispatched", None)
            if recorder is None:
                raise error  # No durable proof means no reservation release.
            retained: RuntimeOperationRecord = await recorder(principal, denial)
            if retained.attribution.get("financial_outcome") != "UNRESOLVED":
                cost = retained.usage.get("cost_usd")
                if cost is not None:
                    await self.sessions.settle(
                        principal, self.launch, operation.operation_ref, float(cost)
                    )
                await self._record_usage(principal, retained, retained.usage)
            raise error
        if claimed.status in {OperationStatus.SUCCEEDED, OperationStatus.FAILED}:
            cost = claimed.usage.get("cost_usd")
            if cost is not None:
                await self.sessions.settle(
                    principal, self.launch, operation.operation_ref, float(cost)
                )
            await self._record_usage(principal, claimed, claimed.usage)
        if operation.kind == OperationKind.TOOL and self.tool_claimed is not None:
            self.tool_claimed(operation.operation_ref)
        return claimed

    async def _record_usage(
        self,
        principal: Principal,
        operation: RuntimeOperationRecord,
        usage: dict[str, int | float],
    ) -> None:
        await self.sessions.event(
            principal,
            self.launch.admission.run_ref,
            ResearchEvent(
                event_ref=operation.operation_ref + ":usage",
                actor=operation.kind.value.lower(),
                kind="operation.completed",
                summary="Durable operation " + operation.status.value.lower() + ".",
                occurred_at=utc_now(),
                data={
                    "operation_ref": operation.operation_ref,
                    "status": operation.status.value,
                    "usage": usage,
                    "cost_reservation_usd": operation.attribution.get("cost_reservation", 0),
                    "prompt_version": operation.attribution.get("prompt_version"),
                    "schema_version": operation.attribution.get("schema_version"),
                    "provider": operation.attribution.get("provider"),
                    "model": operation.attribution.get("model"),
                },
            ),
        )

    async def finish_operation(
        self,
        principal: Principal,
        operation: RuntimeOperationRecord,
        usage_delta: dict[str, int | float] | None = None,
    ) -> None:
        storage_error = None
        try:
            await self.repository.finish_operation(principal, operation, usage_delta)
        except PortError as error:
            if error.error.code not in {
                "RESEARCH_CONTENT_STORAGE_DENIED",
                "RESEARCH_CAPABILITY_DISABLED",
            }:
                raise
            storage_error = error
            operation = operation.model_copy(
                update={
                    "status": OperationStatus.FAILED,
                    "result": None,
                    "error": error.error,
                    "error_code": error.error.code,
                }
            )
            await self.repository.finish_operation(principal, operation, usage_delta)
        if usage_delta is not None and "cost_usd" in usage_delta:
            await self.sessions.settle(
                principal,
                self.launch,
                operation.operation_ref,
                float(usage_delta.get("cost_usd", 0)),
            )
        elif (
            os.environ.get("PIB_ACADEMIC_DEMO") == "1"
            and operation.status == OperationStatus.FAILED
            and operation.attribution.get("model_execution_phase") == "DISPATCH"
            and operation.usage.get("cost_usd") is None
        ):
            # In Academic Demo Mode, a 0-token HTTP rejection (e.g. 429 rate-limit)
            # during dispatch is settled at 0.0 so the user can rerun research.
            await self.sessions.settle(
                principal,
                self.launch,
                operation.operation_ref,
                0.0,
            )
        if operation.status != OperationStatus.DEFERRED:
            await self._record_usage(principal, operation, usage_delta or {})
        if storage_error is not None:
            raise storage_error


class _AuthorizedResearchModel:
    def __init__(
        self,
        provider: ModelPort,
        gate: ResearchOperationGate,
        tools: ResearchToolsPort,
        principal: Principal,
        run_ref: str,
        context_check: Callable[[], Awaitable[None]],
        *,
        metadata_check: Callable[[], Awaitable[None]] | None = None,
    ) -> None:
        self.provider, self.gate, self.tools = provider, gate, tools
        self.principal, self.run_ref = principal, run_ref
        self.context_check = context_check
        self.metadata_check = metadata_check

    async def generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        # Byte-count upper bound keeps every admitted Standard request below the
        # long-context tariff threshold, including instructions/schema overhead.
        maximum_input = (
            len(request.instructions.encode())
            + len(request.input_json.encode())
            + len(json.dumps(structured_schema(output_type)).encode())
            + 1024
        )
        if maximum_input > 240000:
            raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "RESEARCH_SHORT_CONTEXT_TARIFF_LIMIT")

        async def check() -> None:
            await self.gate.check()
            await self.context_check()
            await self.tools.revalidate_evidence(self.principal, self.run_ref)
            if self.metadata_check is not None:
                await self.metadata_check()

        async def after(result: ModelResponse) -> None:
            await check()

        if self.metadata_check is None:
            return await guarded_model_call(self.provider, request, output_type, check, after)
        # Carry the same authority into nested funded/privacy dispatches as well.
        from pib.model.guarded import model_dispatch_scope

        async with model_dispatch_scope(check, provider_check=self.metadata_check):
            return await guarded_model_call(self.provider, request, output_type, check, after)


class _BoundPrivacyModel:
    """One existing privacy screen, one stable child identity, no nested retry."""

    def __init__(self, model: ModelPort, operation_ref: str) -> None:
        self.model, self.operation_ref, self.calls = model, operation_ref, 0

    async def generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        from pib.model.capacity import operation_role

        if self.calls or operation_role(output_type) != "privacy":
            raise fail(ErrorCategory.INVALID_OPERATION, "PRIVACY_SCREEN_CALL_BOUND")
        self.calls += 1
        return await self.model.generate(
            request.model_copy(update={"operation_ref": self.operation_ref}), output_type
        )


class _OptionalCorrectionModel:
    """Only an unclaimed input-limit refusal can decline optional correction."""

    def __init__(
        self,
        model: ModelPort,
        operations: RuntimeOperationRepository,
        principal: Principal,
        agent_run_id: str,
    ) -> None:
        self.model, self.operations = model, operations
        self.principal, self.agent_run_id = principal, agent_run_id

    async def generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        try:
            return await self.model.generate(request, output_type)
        except PortError as error:
            if error.error.code == "MODEL_INPUT_CAPACITY" and error.error.model_execution is None:
                lookup = getattr(self.operations, "operation", None)
                if (
                    lookup is not None
                    and await lookup(self.principal, self.agent_run_id, request.operation_ref)
                    is None
                ):
                    raise fail(
                        ErrorCategory.RESOURCE_LIMIT_REACHED, "CORRECTION_CAPACITY_INPUT_BOUND"
                    ) from None
            raise


class ResearchExecution:
    def _bounded_privacy_available(
        self, launch: ResearchLaunch, record: AgentRunRecord, optional_versions: dict[str, str]
    ) -> bool:
        # These existing concrete adapters have a zero-model retrieval path and
        # at most one task-screen call. Arbitrary semantic ports remain opaque.
        from pib.adapters.model.local_knowledge_privacy import LocalKnowledgePrivacy
        from pib.application.knowledge_capability import AuthorizedKnowledgeCapability
        from pib.application.personalization import AuthorizedPersonalization
        from pib.application.user_understanding import UserUnderstandingService

        return (
            optional_versions.get("research-correction-privacy") == "v0.1"
            and launch.focused_scope is None
            and record.limits.max_attempts == 1
            and record.limits.output_capacity_policy is not None
            and type(self.privacy) is LocalKnowledgePrivacy
            and self.privacy.model is self.model
            and type(self.personalization) is AuthorizedPersonalization
            and type(self.personalization.knowledge) is AuthorizedKnowledgeCapability
            and type(self.personalization.knowledge.service) is UserUnderstandingService
            and (
                not isinstance(self.model, LocalAcceptanceBudget)
                or (
                    self.model.input_price == launch.program.input_token_price_usd
                    and self.model.output_price == launch.program.output_token_price_usd
                    and (
                        self.model.output_capacity_policy is None
                        or self.model.output_capacity_policy == record.limits.output_capacity_policy
                    )
                )
            )
            and getattr(self.operations, "register_model_child", None) is not None
        )

    def __init__(
        self,
        *,
        model: ModelPort,
        operations: RuntimeOperationRepository,
        sessions: ResearchSessionRepository,
        artifacts: ResearchRepository,
        canonical: CanonicalIntentRepository,
        authorization: AuthorizationPort,
        tools: ResearchToolsPort,
        telemetry: TelemetryPort,
        tracking: TrackingRepository | None = None,
        demo_cadence: bool = False,
        history: ConversationHistoryPort | None = None,
        composition_attempts: int = 2,
        capabilities: CapabilityReader | None = None,
        personalization: PersonalizationPort | None = None,
        personal_state: PersonalResearchState | None = None,
        privacy: PrivacyReview | None = None,
        focused_check: Callable[[Principal, ResearchLaunch], Awaitable[None]] | None = None,
        specialization_catalog: SpecializationCatalog | None = None,
        source_directory: SourceDirectory | None = None,
        specialization_session: Callable[[Principal, str], Awaitable[SpecializationSession | None]]
        | None = None,
        bind_run_model: bool = False,
    ) -> None:
        self.capabilities = capabilities or DisabledCapabilities()
        self.demo_cadence = demo_cadence
        self.bind_run_model = bind_run_model
        self.specialization_catalog = specialization_catalog or default_specialization_catalog()
        self.source_directory = source_directory or SourceDirectory()
        self.specialization_session = specialization_session
        self._skill_sessions: dict[str, SpecializationSession] = {}
        self.focused_check = focused_check
        self.model, self.operations, self.sessions, self.artifacts = (
            model,
            operations,
            sessions,
            artifacts,
        )
        self.canonical, self.authorization, self.tools, self.telemetry = (
            canonical,
            authorization,
            tools,
            telemetry,
        )
        if type(composition_attempts) is not int or composition_attempts not in {1, 2}:
            raise ValueError("composition attempts must be 1 or 2")
        self.composition_attempts = composition_attempts
        self.tracking, self.history = tracking, history
        self.research_history: ResearchHistoryPort | None = None
        self.world_knowledge: WorldKnowledge | None = None
        self.attention: AttentionIntelligence | None = None
        self.personalization, self.personal_state, self.privacy = (
            personalization,
            personal_state,
            privacy,
        )

    def _run_model_scope(self, launch: ResearchLaunch) -> AbstractContextManager[None]:
        if not self.bind_run_model:
            return nullcontext()
        return model_binding(
            ModelBinding(
                launch.start.versions.model_provider,
                launch.start.versions.model,
                launch.program.input_token_price_usd,
                launch.program.output_token_price_usd,
            )
        )

    async def _personal_context(self, launch: ResearchLaunch) -> AdvisoryContext:
        if not (await self.capabilities.current()).enable_personalized_research:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "PERSONALIZED_RESEARCH_DISABLED")
        if (
            self.personalization is None
            or self.personal_state is None
            or not isinstance(self.privacy, TaskPrivacyReview)
        ):
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_PERSONALIZATION_UNAVAILABLE")
        from pib.model.guarded import model_dispatch_scope

        async def check() -> None:
            if not (await self.capabilities.current()).enable_personalized_research:
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "PERSONALIZED_RESEARCH_DISABLED")

        with self._run_model_scope(launch):
            async with model_dispatch_scope(check):
                context = await self.personalization.retrieve(
                    launch.start.principal,
                    launch.admission.tracking_ref,
                    "research",
                )
        if not (await self.capabilities.current()).enable_personalized_research:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "PERSONALIZED_RESEARCH_DISABLED")
        return context

    async def _dialogue(
        self, launch: ResearchLaunch
    ) -> tuple[
        tuple[ResearchDialogueTurn, ...], Literal["PARTIAL", "UNAVAILABLE"], tuple[str, ...]
    ]:
        if not (
            await self.authorization.authorize(
                AuthorizationRequest(
                    principal=launch.start.principal,
                    action="pii.context.read",
                    resource_ref=launch.admission.tracking_ref,
                )
            )
        ).allowed:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_CONTEXT_DENIED")
        if launch.focused_scope is not None:
            return (
                (
                    ResearchDialogueTurn(
                        role="user",
                        text=launch.focused_scope.original_expression,
                        evidence_ref=launch.focused_scope.turn_ref,
                    ),
                ),
                "PARTIAL",
                ("Focused child; parent intent is lineage and constraints only.",),
            )
        if self.tracking is None or self.history is None:
            return (), "UNAVAILABLE", ("Original retained dialogue is unavailable.",)
        record = await self.tracking.get(launch.start.principal, launch.admission.tracking_ref)
        if record is None or record.edit_token != launch.admission.expected_edit_token:
            raise fail(ErrorCategory.RUN_CANCELLED, "RESEARCH_CONTEXT_SUPERSEDED")
        history = await self.history.read(record)
        turns = tuple(
            ResearchDialogueTurn(role=turn.role, text=turn.text, evidence_ref=turn.evidence_ref)
            for turn in history.turns[:40]
        )
        limits = list(history.limitations)
        if len(history.turns) > 40:
            limits.append("The research context includes the first 40 retained dialogue turns.")
        return turns, history.status, tuple(limits[:5])

    async def prepare_start(self, request: StartRequest) -> Intake:
        optional_versions = component_versions(request)
        settings = await self.capabilities.current()
        run_ref = request.input.get("run_ref")
        if not isinstance(run_ref, str):
            raise fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_START_INVALID")
        launch = await self.sessions.launch(request.principal, run_ref)
        if (
            launch is None
            or launch.start != request
            or not launch.program.execution_supported
            or not await self.sessions.program_ready(launch.program)
        ):
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_LAUNCH_UNAVAILABLE")
        await ResearchOperationGate(
            self.artifacts, self.authorization, request.principal, run_ref, request.agent_run_id
        ).check()
        if launch.focused_scope is not None:
            if self.focused_check is None:
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "FOCUSED_SPONSOR_UNAVAILABLE")
            await self.focused_check(request.principal, launch)
        personal: dict[str, Any] = {}
        if (
            launch.focused_scope is None
            and launch.program.personalization_approval_ref
            and settings.enable_personalized_research
            and request.input.get("purpose") != "fulfilment"
        ):
            context = await self._personal_context(launch)
            assert self.personal_state is not None
            if context.outcome == "AVAILABLE" and context.narratives:
                await self.personal_state.bind(request.principal, launch, context)
                personal = {"personal_context_fingerprint": fingerprint(context.model_payload())}
        dialogue, dialogue_status, dialogue_limits = await self._dialogue(launch)
        history_refs = (
            await self.research_history.select(
                request.principal, launch.admission.tracking_ref, run_ref
            )
            if self.research_history
            and launch.focused_scope is None
            and request.input.get("purpose") != "fulfilment"
            else ()
        )
        historical = (
            await self.research_history.assemble(
                request.principal, launch.admission.tracking_ref, history_refs
            )
            if self.research_history
            else ()
        )
        continuity: dict[str, Any] = {}
        directory, lookup_status = (
            SourceDirectory().lookup()
            if launch.admission.source_binding
            and launch.admission.source_binding.mode == "SNAPSHOT"
            else self.source_directory.lookup()
        )
        directory = DirectorySnapshot.model_validate(
            {
                **directory.model_dump(),
                "sources": tuple(s for s in directory.sources if s.governance_status == "approved"),
            }
        )
        directory_state: dict[str, Any] = {
            "directory_enabled": self.source_directory.enabled
            and not (
                launch.admission.source_binding
                and launch.admission.source_binding.mode == "SNAPSHOT"
            ),
            "directory_lookup_at_admission": lookup_status,
        }
        if directory.sources:
            directory_state.update(
                {
                    "curated_sources": directory.model_dump(mode="json"),
                    "curated_sources_fingerprint": fingerprint(directory.model_dump(mode="json")),
                }
            )
        specialization: dict[str, Any] = {}
        if launch.program.specialization_skill_ids:
            if (
                request.versions.capability_versions.get("specialization") != "v0.3"
                or request.versions.capability_versions.get("evidence-sufficiency")
                != SUFFICIENCY_VERSION
            ):
                raise fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_SKILL_VERSION_UNSUPPORTED")
            snapshot = self.specialization_catalog.snapshot(
                launch.program.specialization_skill_ids,
                responsibility="understand-world",
                task_scope="investigation",
            )
            specialization = {
                "specialization_catalog": snapshot.model_dump(mode="json"),
                "specialization_catalog_fingerprint": fingerprint(snapshot.model_dump(mode="json")),
                "selected_specializations": [],
            }
        if (
            settings.enable_world_knowledge
            and launch.focused_scope is None
            and request.input.get("purpose") != "fulfilment"
            and optional_versions.get("world-continuity") == "v0.1"
        ):
            if self.world_knowledge is None:
                raise ValueError("admitted continuity capability unavailable")
            intent = await self.canonical.get_version(
                request.principal,
                str(launch.start.input["conversation_id"]),
                launch.admission.intent.canonical_version,
            )
            if intent is None or intent.canonical_ref != launch.admission.intent.canonical_ref:
                raise ValueError("continuity canonical unavailable")
            candidates, epoch = await self.world_knowledge.assemble_continuity(
                request.principal,
                run_ref,
                tuple(x.run_ref for x in historical),
                intent.semantic_payload.goal.text if intent.semantic_payload.goal else "",
                include_relationships=(optional_versions.get("world-relationships") == "v0.1"),
            )
            continuity = {
                "world_context": [x.model_dump(mode="json") for x in candidates],
                "continuity_epoch": epoch,
            }
        resume_from = request.input.get("resume_from")
        raw_checkpoint = request.input.get("resume_checkpoint")
        checkpoint = raw_checkpoint if isinstance(raw_checkpoint, dict) else None
        working_state: dict[str, Any] = {
            **directory_state,
            **specialization,
            **personal,
            **continuity,
            "run_ref": run_ref,
            "iteration": 0,
            "review_attempts": 0,
            "candidates": [],
            "history": [],
            "observation_refs": [],
            "inspection_windows": [],
            "objections": [],
            "dialogue_refs": [turn.evidence_ref for turn in dialogue],
            "dialogue_fingerprint": fingerprint(
                [turn.model_dump(mode="json") for turn in dialogue]
            ),
            "dialogue_status": dialogue_status,
            "dialogue_limitations": list(dialogue_limits),
            "historical_refs": list(history_refs),
            "historical_fingerprint": fingerprint([v.model_dump(mode="json") for v in historical]),
        }
        if isinstance(resume_from, str) and checkpoint is not None:
            for key in (
                "iteration",
                "review_attempts",
                "candidates",
                "history",
                "observation_refs",
                "inspection_windows",
                "objections",
            ):
                if key in checkpoint:
                    working_state[key] = checkpoint[key]
            if (
                "selected_specializations" in checkpoint
                and "selected_specializations" in working_state
            ):
                working_state["selected_specializations"] = checkpoint["selected_specializations"]
            working_state["resumed_from"] = resume_from
            await self.sessions.event(
                request.principal,
                run_ref,
                ResearchEvent(
                    event_ref=f"{run_ref}:checkpoint-resumed",
                    actor="runtime",
                    kind="research.checkpoint_resumed",
                    summary=(
                        f"Resumed safely from checkpoint at step {working_state['iteration']} "
                        f"of failed run {resume_from} (reused {len(working_state['history'])} "
                        f"completed steps and {len(working_state['observation_refs'])} "
                        "inspected observations)."
                    ),
                    occurred_at=utc_now(),
                    data={
                        "resumed_from": resume_from,
                        "iteration": working_state["iteration"],
                        "reused_steps": len(working_state["history"]),
                        "reused_observations": len(working_state["observation_refs"]),
                    },
                ),
            )
        return Intake(
            conversation_id="research-conversation:" + run_ref,
            evidence=ConversationEvidence(
                evidence_ref="research-command:" + run_ref,
                conversation_id="research-conversation:" + run_ref,
                # The immutable launch admission retains the exact canonical
                # reference/version. Command prose is not user evidence and must
                # not duplicate opaque identities into narrative privacy input.
                original_expression="Owner-authorized research of accepted intent",
                role="research_command",
            ),
            working_state=working_state,
        )

    async def prepare_resume(self, record: AgentRunRecord, request: ResumeRequest) -> Intake:
        raise fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_HUMAN_RESUME_UNSUPPORTED")

    def step_identity(self, record: AgentRunRecord) -> str:
        return "research-action:" + str(record.working_state["iteration"])

    async def step(self, record: AgentRunRecord) -> StepResult:
        bind = getattr(self.tools, "for_run", None)
        if bind is not None:
            from copy import copy

            launch = await self.sessions.launch(
                record.principal, str(record.working_state["run_ref"])
            )
            if launch is None:
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_LAUNCH_UNAVAILABLE")
            execution = copy(self)
            execution.tools = bind(launch)
            with self._run_model_scope(launch):
                return await execution._bound_step(record)
        return await self._bound_step(record)

    async def _bound_step(self, record: AgentRunRecord) -> StepResult:
        if (
            self.focused_check is not None
            and record.snapshot.versions.capability_versions.get("focused-investigation") == "v0.1"
        ):
            from pib.model.guarded import model_dispatch_scope

            async def guard() -> None:
                launch = await self.sessions.launch(
                    record.principal, str(record.working_state["run_ref"])
                )
                if launch is None or launch.focused_scope is None or self.focused_check is None:
                    raise fail(ErrorCategory.AUTHORIZATION_DENIED, "FOCUSED_SPONSOR_UNAVAILABLE")
                await self.focused_check(record.principal, launch)

            async with model_dispatch_scope(guard):
                return await self._dispatch_step(record)
        return await self._dispatch_step(record)

    async def _dispatch_step(self, record: AgentRunRecord) -> StepResult:
        try:
            run_ref = str(record.working_state["run_ref"])
            completed = await self.sessions.completion(record.principal, run_ref)
            if completed is not None:
                launch = await self.sessions.launch(record.principal, run_ref)
                if launch is None or not await self.sessions.program_ready(launch.program):
                    raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_PROGRAM_UNAVAILABLE")
                authority = await self.authorization.authorize(
                    AuthorizationRequest(
                        principal=record.principal,
                        action="pii.research.execute",
                        resource_ref=run_ref,
                    )
                )
                if (
                    not authority.allowed
                    or launch.start.agent_run_id != record.snapshot.agent_run_id
                ):
                    raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_EXECUTION_DENIED")
                await self.tools.revalidate_evidence(record.principal, run_ref)
                if self.world_knowledge:
                    await self.world_knowledge.revalidate_run(record.principal, run_ref)
                return StepResult(
                    working_state=dict(record.working_state),
                    result_ref="research-result:" + run_ref,
                )
            if "personal_context_fingerprint" in record.working_state:
                if not (await self.capabilities.current()).enable_personalized_research:
                    raise fail(ErrorCategory.AUTHORIZATION_DENIED, "PERSONALIZED_RESEARCH_DISABLED")
                launch = await self.sessions.launch(
                    record.principal, str(record.working_state["run_ref"])
                )
                if (
                    launch is None
                    or not launch.program.execution_supported
                    or not (await self.sessions.program_ready(launch.program))
                ):
                    raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_PROGRAM_UNAVAILABLE")
                if (
                    record.snapshot.versions.capability_versions.get("research-personalization")
                    != "v0.1"
                ):
                    raise fail(
                        ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_PERSONALIZATION_UNAVAILABLE"
                    )
                if self.personal_state is None:
                    raise fail(ErrorCategory.AUTHORIZATION_DENIED, "PRIVATE_RESEARCH_UNAVAILABLE")
                working = await self.personal_state.restore(
                    record.principal, dict(record.working_state)
                )
                result = await self._step(record.model_copy(update={"working_state": working}))
                return result.model_copy(
                    update={
                        "working_state": await self.personal_state.checkpoint(
                            record.principal,
                            result.working_state,
                        )
                    }
                )
            return await self._step(record)
        except (ValidationError, ValueError, TypeError, KeyError) as error:
            if isinstance(self.model, LocalAcceptanceBudget):
                await self.model.stop_campaign("EXECUTION_FAILED")
            await self._record_output_rejection(record, error)
            raise fail(ErrorCategory.INVALID_STRUCTURED_OUTPUT, "RESEARCH_OUTPUT_INVALID") from None
        except BaseException:
            if isinstance(self.model, LocalAcceptanceBudget):
                await self.model.stop_campaign("EXECUTION_FAILED")
            raise

    async def _record_output_rejection(self, record: AgentRunRecord, error: Exception) -> None:
        """Keep the specific reason a research output was rejected; never mask the failure."""
        try:
            run_ref = str(record.working_state["run_ref"])
            reason = output_rejection_reason(error)
            await self.sessions.event(
                record.principal,
                run_ref,
                ResearchEvent(
                    event_ref=f"{run_ref}:{self.step_identity(record)}:output-rejected",
                    actor="runtime",
                    kind="research.output_rejected",
                    summary="Research output failed validation: " + reason,
                    occurred_at=utc_now(),
                    data={"reason": reason, "error_type": type(error).__name__},
                ),
            )
        except Exception:  # noqa: BLE001 - diagnostics must never replace the real failure
            return

    async def _directory_condition(
        self, source: CuratedSource, principal: Principal, run_ref: str, action_ref: str
    ) -> str:
        try:
            return self.source_directory.condition(source)
        except DirectoryConfigurationError:
            # Optional metadata is unavailable. Independent acquisition authority still runs.
            await self.sessions.event(
                principal,
                run_ref,
                ResearchEvent(
                    event_ref=action_ref + ":directory-revalidation-unavailable",
                    actor="runtime",
                    kind="curated-directory.lookup",
                    summary="Directory revalidation unavailable; source rights remain mandatory.",
                    occurred_at=utc_now(),
                    data={"status": "FAILED", "attempted": True, "stage": "inspection"},
                ),
            )
            return "LOOKUP_FAILED"

    async def _discover(
        self,
        record: AgentRunRecord,
        context: ResearchInput,
        decision: ResearchDecision,
        state: dict[str, Any],
        action_ref: str,
        operations: ResearchBudgetOperations,
        gate: ResearchOperationGate,
        context_check: Callable[[], Awaitable[None]],
        *,
        html_selection: bool = False,
    ) -> StepResult:
        requests = discovery_requests(decision, context.discovery_capabilities, action_ref)
        choices: tuple[ResearchDecision | DiscoveryChoice, ...] = (
            decision.discovery_choices if decision.action == "search_parallel" else (decision,)
        )
        principal, run_ref = record.principal, context.run_ref
        if private_discovery_arguments(requests, principal):
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, QUERY_REFUSAL_CODE)
        await context_check()
        outcomes: dict[str, ToolResponse | BaseException] = {}
        active = []
        for request, choice in zip(requests, choices, strict=True):
            repeated = any(
                h.request_fingerprint == discovery_fingerprint(request)
                and h.tool_status == SourceToolStatus.OK
                for h in context.history
            )
            if repeated and not choice.revalidation_reason:
                outcomes[request.operation_ref] = ToolResponse(
                    content=SearchResult(
                        status=SourceToolStatus.INVALID,
                        reason="Duplicate search prevented; use candidates or justify revalidation",
                    ).model_dump(mode="json"),
                    cost_usd=0,
                )
            else:
                active.append(request)
        # Narrow the predispatch batch if an exact successful request was suppressed.
        if len(active) == 1:
            active = [active[0].model_copy(update={"batch_ref": None, "batch_operation_refs": ()})]
        elif len(active) > 1:
            refs = tuple(request.operation_ref for request in active)
            active = [
                request.model_copy(update={"batch_operation_refs": refs}) for request in active
            ]
        entries = tuple(
            (
                RuntimeTool(
                    provider=self.tools,
                    repository=operations,
                    authorization=self.authorization,
                    gate=gate,
                    principal=principal,
                    agent_run_id=record.snapshot.agent_run_id,
                    versions=record.snapshot.versions,
                    policy=self.tools.policy(request.tool_name),
                    telemetry=self.telemetry,
                    revalidate=self.tools.revalidate,
                ),
                request,
            )
            for request in active
        )
        if len(entries) > 1:
            results = await execute_tool_batch(entries)
            outcomes.update(
                {
                    request.operation_ref: result
                    for (_, request), result in zip(entries, results, strict=True)
                }
            )
        elif entries:
            tool, request = entries[0]
            try:
                outcomes[request.operation_ref] = await tool.execute(request)
            except BaseException as error:
                outcomes[request.operation_ref] = error
        candidates = {str(item.url): item for item in context.candidates}
        history = [ResearchHistoryItem.model_validate(h) for h in state.get("history", [])]
        failure: BaseException | None = None
        for request, choice in zip(requests, choices, strict=True):
            capability = next(
                c for c in context.discovery_capabilities if c.tool_name == request.tool_name
            )
            outcome = outcomes[request.operation_ref]
            data: dict[str, Any] = {
                "operation_ref": request.operation_ref,
                "tool": request.tool_name,
                "discovery_capability_ref": capability.capability_ref,
            }
            if isinstance(decision, DirectoryResearchDecision) and decision.directory_gap_target:
                data["directory_gap_target"] = decision.directory_gap_target
                data["evidence_acquired"] = False
            if isinstance(outcome, BaseException):
                failure = failure or outcome
                data["status"] = "UNRESOLVED_OR_FAILED"
                data["error_code"] = (
                    outcome.error.code
                    if isinstance(outcome, PortError)
                    else ("DISCOVERY_OPERATION_UNRESOLVED")
                )
                summary = (
                    "Discovery failed; retained receipt/exposure requires Runtime disposition."
                )
            else:
                result = SearchResult.model_validate(outcome.content)
                suppressed = request.operation_ref not in {item.operation_ref for item in active}
                data.update(
                    {
                        "status": result.status,
                        "cost_usd": outcome.cost_usd,
                        "query": choice.query,
                        "duplicate_prevented": suppressed,
                        "candidate_count": len(result.candidates),
                        "missing_optional_titles": sum(
                            optional_metadata(c.title, 1000) is None for c in result.candidates
                        ),
                    }
                )
                for candidate in result.candidates:
                    key = str(candidate.url)
                    old = candidates.get(key)
                    candidates[key] = ResearchCandidate(
                        curated_source_id=old.curated_source_id if old else None,
                        url=candidate.url,
                        title=optional_metadata(candidate.title, 1000),
                        eligibility="ELIGIBLE" if candidate.source_rights_eligible else "DENIED",
                        reason=optional_metadata(candidate.admission_reason, 500),
                        discovery_capability_refs=tuple(
                            dict.fromkeys(
                                (
                                    *(old.discovery_capability_refs if old else ()),
                                    capability.capability_ref,
                                )
                            )
                        ),
                    )
                summary = result.reason
                history.append(
                    ResearchHistoryItem(
                        specializations=context.selected_specializations,
                        action_ref=request.operation_ref,
                        action="search",
                        summary=timeline_summary(decision.summary) + " Tool outcome: " + summary,
                        tool_status=result.status,
                        discovery_capability_ref=capability.capability_ref,
                        discovery_query=choice.query,
                        registry_options=choice.registry_options,
                        provider_options=choice.provider_options,
                        request_fingerprint=discovery_fingerprint(request),
                    )
                )
            await self.sessions.event(
                principal,
                run_ref,
                ResearchEvent(
                    event_ref=request.operation_ref + ":discovery",
                    actor="tool",
                    kind=request.tool_name,
                    summary=summary,
                    occurred_at=utc_now(),
                    data=timeline_data(data),
                ),
            )
        # Persisted individual receipts/events survive partial batch failure. Do not
        # synthesize a successful state checkpoint or invoke an evaluator after ambiguity.
        if failure is not None:
            raise failure
        await context_check()
        await gate.check()
        state["iteration"] = int(str(record.working_state["iteration"])) + len(requests)
        state["history"] = [item.model_dump(mode="json") for item in history[-40:]]
        state["candidates"] = [
            item.model_dump(mode="json")
            for item in bounded_candidates(list(candidates.values()), html_selection=html_selection)
        ]
        return StepResult(working_state=state)

    async def _step(self, record: AgentRunRecord) -> StepResult:
        try:
            return await self._research_step(record)
        except PortError as error:
            if (
                error.error.code.startswith("GAP_CAPACITY_")
                and record.working_state.get("gap_recovery_original") is not None
                and not record.working_state.get("gap_recovery_evaluated")
                and record.working_state.get("iteration")
                == record.working_state.get("gap_recovery_start_iteration")
                and error.error.operation_ref
                == str(record.working_state["run_ref"])
                + ":"
                + self.step_identity(record)
                + ":decide"
            ):
                # Never roll back newly acquired evidence or a fresh semantic judgment.
                sources = await self.sessions.observations(
                    record.principal, str(record.working_state["run_ref"])
                )
                if {o.observation_ref for o in sources} != set(
                    working_ref
                    for working_ref in cast(
                        list[str], record.working_state["gap_recovery_observation_refs"]
                    )
                ):
                    raise
                lookup = getattr(self.operations, "operation", None)
                if lookup is not None:
                    ref = (
                        str(record.working_state["run_ref"])
                        + ":"
                        + self.step_identity(record)
                        + ":propose"
                    )
                    prior = await lookup(record.principal, record.snapshot.agent_run_id, ref)
                    if prior is not None:
                        # Any attempted synthesis owns its outcome; no semantic rollback.
                        raise
                working = dict(record.working_state)
                working["gap_recovery_declined"] = error.error.code
                return await self._research_step(
                    record.model_copy(update={"working_state": working})
                )
            # Only our unpaid pre-dispatch checks may return to the original veto.
            # Provider/runtime failures and ambiguous charges retain normal failure semantics.
            if (
                error.error.code.startswith(("CORRECTION_CAPACITY_", "CORRECTION_SEQUENCE_"))
                and record.working_state.get("correction_original") is not None
            ):
                launch = await self.sessions.launch(
                    record.principal, str(record.working_state["run_ref"])
                )
                if launch is None:
                    raise
                if component_versions(launch.start).get("research-sequence-feasibility") == "v0.1":
                    if component_versions(launch.start).get(
                        "research-evidence-gap-recovery"
                    ) == "v0.3" and record.working_state.get("gap_recovery_declined"):
                        raise  # A finishing refusal cannot reopen closed qualified recovery.
                    getter = getattr(self.operations, "get", None)
                    safe = getattr(self.operations, "authority_wait_safe", None)
                    if (
                        getter is None
                        or safe is None
                        or not await safe(record.principal, record.snapshot.agent_run_id)
                    ):
                        raise
                    current = await getter(record.principal, record.snapshot.agent_run_id)
                    baseline = record.working_state.get("correction_sequence_counters")
                    if (
                        baseline
                        != [current.snapshot.usage.model_calls, current.snapshot.usage.tool_calls]
                        or current.snapshot.usage.reserved_tokens
                        or current.snapshot.usage.reserved_cost_usd
                    ):
                        raise
                    financial = await self.sessions.financial_status(
                        record.principal, str(record.working_state["run_ref"])
                    )
                    if financial.unresolved_operation_count or financial.unsettled_operation_count:
                        raise
                working = dict(record.working_state)
                if working.get("review_acquisition"):
                    working["review_acquisition_closed"] = error.error.code
                    return await self._research_step(
                        record.model_copy(update={"working_state": working})
                    )
                working["correction_declined"] = error.error.code
                return await self._research_step(
                    record.model_copy(update={"working_state": working})
                )
            raise

    async def _research_step(self, record: AgentRunRecord) -> StepResult:
        working: dict[str, Any] = dict(record.working_state)
        principal = record.principal
        run_ref = str(record.working_state["run_ref"])
        launch = await self.sessions.launch(principal, run_ref)
        if (
            launch is None
            or not launch.program.execution_supported
            or not await self.sessions.program_ready(launch.program)
        ):
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_PROGRAM_UNAVAILABLE")
        optional_versions = component_versions(launch.start)
        pinned_allocation = launch.tool_allocation
        if optional_versions.get("research-tool-allocation") != (
            pinned_allocation.version if pinned_allocation is not None else None
        ):
            raise fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_TOOL_ALLOCATION_MISMATCH")
        # Focused children have their own smaller limits and no acquisition route.
        allocation = pinned_allocation if launch.focused_scope is None else None
        # Failed page reads draw on the recovery quota only where recovery cannot
        # use it; component_versions admits the pin only with that pairing.
        inspection_retry = (
            allocation is not None
            and optional_versions.get(INSPECTION_RETRY) == INSPECTION_RETRY_VERSION
        )
        remedy_enabled = optional_versions.get("research-review-remedy") == "v0.1"
        acquisition_enabled = optional_versions.get("research-review-acquisition") == "v0.1"
        qualified_gap_enabled = optional_versions.get("research-evidence-gap-recovery") == "v0.3"
        acquisition_event = getattr(self.sessions, "recorded_event", None)
        acquisition_permission = getattr(self.tools, "inspection_available", None)
        review_acquisition = working.get("review_acquisition") is True
        if review_acquisition and not acquisition_enabled:
            raise fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_REMEDY_VERSION_MISMATCH")
        retained_remedy = (
            ReviewRemedyCheckpoint.model_validate(working["review_remedy"])
            if "review_remedy" in working
            else None
        )
        if review_acquisition and retained_remedy is None:
            raise fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_REMEDY_CHECKPOINT_MISMATCH")
        if retained_remedy is not None and not remedy_enabled:
            raise fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_REMEDY_VERSION_MISMATCH")
        bounded_correction = (
            optional_versions.get("research-revision") == "v0.2" and launch.focused_scope is None
        )
        bounded_privacy_available = self._bounded_privacy_available(
            launch, record, optional_versions
        )
        correction_feedback = (
            ResearchCorrectionFeedback.model_validate(working["correction_feedback"])
            if working.get("correction_feedback") is not None
            else None
        )
        if correction_feedback is not None and not bounded_correction:
            raise fail(ErrorCategory.INVALID_OPERATION, "CORRECTION_VERSION_MISMATCH")
        if correction_feedback is not None:
            original_correction = ResearchCompletion.model_validate(working["correction_original"])
            if (
                int(working["review_attempts"]) != 1
                or original_correction.disposition != "WITHHELD"
                or original_correction.proposal.outcome.run_ref != run_ref
                or original_correction.review.assessment_ref != correction_feedback.assessment_ref
                or fingerprint(original_correction.review.model_dump(mode="json"))
                != correction_feedback.assessment_fingerprint
                or original_correction.review.issues != correction_feedback.issues
            ):
                raise fail(ErrorCategory.INVALID_OPERATION, "CORRECTION_ORIGINAL_MISMATCH")
        settings = await self.capabilities.current()
        world_available = (
            launch.focused_scope is None
            and self.world_knowledge is not None
            and settings.enable_world_knowledge
            and optional_versions.get("world-knowledge") is not None
        )
        dialogue, _, _ = await self._dialogue(launch)
        advisory_context: AdvisoryContext | None = None
        if "personal_context_fingerprint" in working:
            advisory_context = await self._personal_context(launch)
            assert self.personal_state is not None
            await self.personal_state.check(principal, run_ref, advisory_context)
        capacity = launch.token_capacity
        demo_correction = (
            capacity is not None and capacity.version == ACADEMIC_DEMO_CORRECTION_PROFILE
        )
        attention_correction = optional_versions.get("attention-correction") == "v0.1" and (
            not demo_correction or advisory_context is None
        )
        if fingerprint([turn.model_dump(mode="json") for turn in dialogue]) != working.get(
            "dialogue_fingerprint"
        ):
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_DIALOGUE_EXPIRED_OR_CHANGED")

        specialization: SpecializationSession | None = None

        composing = False

        async def context_check() -> None:
            settings = await self.capabilities.current()
            if composing and not settings.enable_brief_composition:
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "BRIEF_COMPOSITION_DISABLED")
            if launch.start.input.get("execution_key") and not settings.enable_recurring_monitoring:
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RECURRING_MONITORING_DISABLED")
            if specialization is not None:
                await specialization.revalidate()
            if not await self.sessions.program_ready(launch.program):
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_PROGRAM_UNAVAILABLE")
            if "specialization_catalog" in working:
                pinned = SkillCatalogSnapshot.model_validate(working["specialization_catalog"])
                if fingerprint(pinned.model_dump(mode="json")) != working.get(
                    "specialization_catalog_fingerprint"
                ):
                    raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_SKILL_CATALOG_CHANGED")
                if not {d.skill_id for d in pinned.definitions}.issubset(
                    launch.program.specialization_skill_ids
                ):
                    raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_SKILL_GRANT_CHANGED")
                self.specialization_catalog.revalidate(
                    pinned,
                    tuple(
                        SkillRef.model_validate(ref)
                        for ref in working.get("selected_specializations", [])
                    ),
                )
            if launch.focused_scope is not None:
                if self.focused_check is None:
                    raise fail(ErrorCategory.AUTHORIZATION_DENIED, "FOCUSED_SPONSOR_UNAVAILABLE")
                await self.focused_check(principal, launch)
            if advisory_context is not None:
                if not settings.enable_personalized_research:
                    raise fail(ErrorCategory.AUTHORIZATION_DENIED, "PERSONALIZED_RESEARCH_DISABLED")
                assert self.personalization is not None and self.personal_state is not None
                if not await self.personalization.revalidate(principal, advisory_context):
                    raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "RESEARCH_PERSONALIZATION_STALE")
                await self.personal_state.check(principal, run_ref, advisory_context)
            if "continuity_epoch" in working:
                if not settings.enable_world_knowledge:
                    raise fail(ErrorCategory.AUTHORIZATION_DENIED, "WORLD_KNOWLEDGE_DISABLED")
                if self.world_knowledge is None or type(working.get("continuity_epoch")) is not int:
                    raise ValueError("continuity assembly receipt missing")
                expected_epoch = working["continuity_epoch"]
                if await self.sessions.world_commit_status(principal, run_ref) == "COMMITTED":
                    own = await self.sessions.completion(principal, run_ref)
                    if own and own.proposal.world_knowledge:
                        expected_epoch += len(own.proposal.world_knowledge.updates)
                if expected_epoch != await self.world_knowledge.repository.continuity_epoch(
                    principal
                ):
                    raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "WORLD_CONTINUITY_CHANGED")
            if self.world_knowledge and launch.focused_scope is None:
                await self.world_knowledge.revalidate_run(principal, run_ref)
            world_context = tuple(
                WorldRevision.model_validate(x) for x in working.get("world_context", [])
            )
            if world_context:
                if self.world_knowledge is None:
                    raise ValueError("world capability unavailable")
                await self.world_knowledge.revalidate_for_use(principal, world_context)
            current_dialogue, _, _ = await self._dialogue(launch)
            if fingerprint(
                [turn.model_dump(mode="json") for turn in current_dialogue]
            ) != working.get("dialogue_fingerprint"):
                raise fail(
                    ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_DIALOGUE_EXPIRED_OR_CHANGED"
                )
            current_history = (
                await self.research_history.assemble(
                    principal,
                    launch.admission.tracking_ref,
                    tuple(working.get("historical_refs", [])),
                )
                if self.research_history
                else ()
            )
            if working.get("historical_fingerprint", fingerprint([])) != fingerprint(
                [v.model_dump(mode="json") for v in current_history]
            ):
                raise fail(
                    ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_HISTORY_EXPIRED_OR_CHANGED"
                )

        async def retain_qualified_baseline(original: ResearchCompletion, reason: str) -> None:
            # A known decision may have settled, but never conceal an acquisition,
            # new judgment, or uncertain operation behind the old partial result.
            assert retained_remedy is not None
            getter = getattr(self.operations, "get", None)
            safe = getattr(self.operations, "authority_wait_safe", None)
            lookup = getattr(self.operations, "operation", None)
            if getter is None or safe is None or lookup is None:
                raise fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_REMEDY_CLOSURE_UNSAFE")
            current = await getter(principal, record.snapshot.agent_run_id)
            financial = await self.sessions.financial_status(principal, run_ref)
            if (
                not await safe(principal, record.snapshot.agent_run_id)
                or current.snapshot.usage.tool_calls != retained_remedy.tool_calls
                or current.snapshot.usage.reserved_tokens
                or current.snapshot.usage.reserved_cost_usd
                or financial.unresolved_operation_count
                or financial.unsettled_operation_count
            ):
                raise fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_REMEDY_CLOSURE_UNSAFE")
            for suffix in (
                ":propose",
                ":propose:reference-repair:1",
                ":review",
                ":review:audit-repair:1",
            ):
                ref = run_ref + ":" + self.step_identity(record) + suffix
                if await lookup(principal, record.snapshot.agent_run_id, ref) is not None:
                    raise fail(ErrorCategory.INVALID_OPERATION, "GAP_BASELINE_JUDGMENT_EXISTS")
            working.update(
                gap_recovery_declined=reason,
                gap_recovery_original=original.model_dump(mode="json"),
                gap_recovery_observation_refs=list(retained_remedy.observation_refs),
                gap_recovery_used=True,
            )
            working.setdefault("gap_recovery_actions", 0)

        await context_check()
        # A publication committed before a Runtime checkpoint is safe to recover.
        await self.tools.revalidate_evidence(principal, run_ref)
        completed = await self.sessions.completion(principal, run_ref)
        if completed:
            return StepResult(
                working_state=dict(record.working_state), result_ref="research-result:" + run_ref
            )
        gate = ResearchOperationGate(
            self.artifacts, self.authorization, principal, run_ref, record.snapshot.agent_run_id
        )
        await gate.check()
        if retained_remedy is not None:
            remedy_original = ResearchCompletion.model_validate(working["correction_original"])
            qualified_origin = qualified_gap_enabled and remedy_original.disposition == "QUALIFIED"
            actual_sources = await self.sessions.observations(principal, run_ref)
            if review_acquisition:
                # New evidence may have committed before the Runtime checkpoint.
                # Original rows must still match exactly; never bind the old
                # classification to the revised evidence/proposal.
                actual_sources = tuple(
                    o
                    for o in actual_sources
                    if o.observation_ref in retained_remedy.observation_refs
                )
            expected_decision = classify_review_remedy(
                remedy_original,
                actual_sources,
                revisions=retained_remedy.revisions,
                gap_used=retained_remedy.gap_used,
                focused=retained_remedy.focused,
                qualified_gap=qualified_gap_enabled,
            )
            if (
                remedy_original.proposal.outcome.run_ref != run_ref
                or remedy_original.disposition != ("QUALIFIED" if qualified_origin else "WITHHELD")
                or remedy_original.review.publication_disposition != remedy_original.disposition
                or retained_remedy.original_fingerprint
                != remedy_fingerprint(remedy_original.model_dump(mode="json"))
                or retained_remedy.focused != (launch.focused_scope is not None)
                or retained_remedy.decision != expected_decision
                or set(retained_remedy.observation_refs)
                != {o.observation_ref for o in actual_sources}
                or retained_remedy.observations_fingerprint
                != remedy_fingerprint(
                    [
                        o.model_dump(mode="json")
                        for o in sorted(actual_sources, key=lambda o: o.observation_ref)
                    ]
                )
            ):
                raise fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_REMEDY_CHECKPOINT_MISMATCH")
            if retained_remedy.decision.route == "RETAINED_ONLY":
                if (
                    correction_feedback is None
                    or int(working["review_attempts"]) != 1
                    or working.get("gap_recovery_used")
                ):
                    raise fail(
                        ErrorCategory.INVALID_OPERATION, "RESEARCH_REMEDY_CHECKPOINT_MISMATCH"
                    )
            elif review_acquisition:
                if acquisition_event is None:
                    raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "CORRECTION_SEQUENCE_UNKNOWN")
                acquisition_admission = await acquisition_event(
                    principal, run_ref, run_ref + ":review-acquisition-admission"
                )
                if (
                    retained_remedy.decision.route != "ACQUISITION_CANDIDATE"
                    or correction_feedback is not None
                    or working.get("gap_recovery_used") is not True
                    or int(working["review_attempts"]) != retained_remedy.revisions
                    or type(working.get("review_acquisition_limit")) is not int
                    or not 1 <= working["review_acquisition_limit"] <= 3
                    or not 0
                    <= int(working.get("gap_recovery_actions", 0))
                    <= working["review_acquisition_limit"]
                    or acquisition_admission is None
                    or acquisition_admission.kind != "research.remedy.acquisition-admission"
                    or acquisition_admission.data.get("maximum_new_tool_actions")
                    != working["review_acquisition_limit"]
                    or acquisition_admission.data.get("original_review_ref")
                    != retained_remedy.decision.review_ref
                ):
                    raise fail(
                        ErrorCategory.INVALID_OPERATION, "RESEARCH_REMEDY_CHECKPOINT_MISMATCH"
                    )
                if working.get("review_acquisition_closed"):
                    getter = getattr(self.operations, "get", None)
                    safe = getattr(self.operations, "authority_wait_safe", None)
                    if (
                        getter is None
                        or safe is None
                        or not await safe(principal, record.snapshot.agent_run_id)
                    ):
                        raise fail(
                            ErrorCategory.INVALID_OPERATION, "RESEARCH_REMEDY_CLOSURE_UNSAFE"
                        )
                    current = await getter(principal, record.snapshot.agent_run_id)
                    financial = await self.sessions.financial_status(principal, run_ref)
                    all_sources = await self.sessions.observations(principal, run_ref)
                    if (
                        {o.observation_ref for o in all_sources}
                        != set(retained_remedy.observation_refs)
                        or current.snapshot.usage.reserved_tokens
                        or current.snapshot.usage.reserved_cost_usd
                        or financial.unresolved_operation_count
                        or financial.unsettled_operation_count
                    ):
                        raise fail(
                            ErrorCategory.INVALID_OPERATION, "RESEARCH_REMEDY_CLOSURE_UNSAFE"
                        )
                    original_intent = await self.canonical.get_version(
                        principal,
                        str(launch.start.input["conversation_id"]),
                        launch.admission.intent.canonical_version,
                    )
                    if (
                        original_intent is None
                        or original_intent.canonical_ref != launch.admission.intent.canonical_ref
                        or remedy_original.proposal.outcome.intent != launch.admission.intent
                    ):
                        raise fail(
                            ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_CANONICAL_UNAVAILABLE"
                        )
                    await context_check()
                    await self.sessions.event(
                        principal,
                        run_ref,
                        ResearchEvent(
                            event_ref=run_ref + ":review-acquisition-closed",
                            actor="application",
                            kind="research.remedy.closed",
                            occurred_at=utc_now(),
                            summary="Acquisition closed; original partial and "
                            "known receipts retained."
                            if qualified_origin
                            else "Bounded acquisition closed without new evidence; "
                            "original veto retained.",
                            data={
                                "reason": working["review_acquisition_closed"],
                                "original_review_ref": retained_remedy.decision.review_ref,
                                "tool_actions": int(working.get("gap_recovery_actions", 0)),
                            },
                        ),
                    )
                    if int(working.get("gap_recovery_actions", 0)):
                        # An attempted investigation is not the original reviewed
                        # investigation. Stop with its veto/receipts intact; never
                        # publish that unchanged completion as the new outcome.
                        raise fail(
                            ErrorCategory.RESOURCE_LIMIT_REACHED,
                            "RESEARCH_ACQUISITION_NO_NEW_EVIDENCE",
                        )
                    if qualified_origin:
                        await retain_qualified_baseline(
                            remedy_original, str(working["review_acquisition_closed"])
                        )
                    else:
                        await self.sessions.finish(
                            principal, run_ref, original_intent, remedy_original
                        )
                        return StepResult(
                            working_state=working, result_ref="research-result:" + run_ref
                        )
            elif qualified_origin:
                closure = working.get("review_remedy_closure")
                permitted = (
                    {
                        "NO_AUTHORIZED_LEAD",
                        "SOURCE_PERMISSION_UNAVAILABLE",
                        "FEASIBILITY_UNKNOWN",
                        "FEASIBILITY_UNAFFORDABLE",
                    }
                    if expected_decision.route == "ACQUISITION_CANDIDATE"
                    else {expected_decision.reason}
                )
                if closure not in permitted:
                    raise fail(
                        ErrorCategory.INVALID_OPERATION, "RESEARCH_REMEDY_CHECKPOINT_MISMATCH"
                    )
                await retain_qualified_baseline(remedy_original, str(closure))
            else:
                # Phase 2A has no financial feasibility implementation or acquisition
                # enable switch. This checkpoint can only close the original veto.
                if (
                    correction_feedback is not None
                    or int(working["review_attempts"]) != retained_remedy.revisions
                    or bool(working.get("gap_recovery_used")) != retained_remedy.gap_used
                    or record.snapshot.usage.model_calls != retained_remedy.model_calls
                    or record.snapshot.usage.tool_calls != retained_remedy.tool_calls
                    or record.snapshot.usage.reserved_tokens
                    or record.snapshot.usage.reserved_cost_usd
                ):
                    raise fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_REMEDY_CLOSURE_UNSAFE")
                closure = working.get("review_remedy_closure")
                permitted_closures = (
                    {
                        "FEASIBILITY_UNAVAILABLE",
                        "NO_AUTHORIZED_LEAD",
                        "SOURCE_PERMISSION_UNAVAILABLE",
                        *(
                            {"FEASIBILITY_UNKNOWN", "FEASIBILITY_UNAFFORDABLE"}
                            if acquisition_enabled
                            else set()
                        ),
                    }
                    if retained_remedy.decision.route == "ACQUISITION_CANDIDATE"
                    else {retained_remedy.decision.reason}
                )
                if closure not in permitted_closures:
                    raise fail(
                        ErrorCategory.INVALID_OPERATION, "RESEARCH_REMEDY_CHECKPOINT_MISMATCH"
                    )
                lookup = getattr(self.operations, "operation", None)
                if lookup is not None:
                    for suffix in (
                        ":decide",
                        ":propose",
                        ":propose:reference-repair:1",
                        ":review",
                        ":review:audit-repair:1",
                    ):
                        if (
                            await lookup(
                                principal,
                                record.snapshot.agent_run_id,
                                run_ref + ":" + self.step_identity(record) + suffix,
                            )
                            is not None
                        ):
                            raise fail(
                                ErrorCategory.INVALID_OPERATION, "RESEARCH_REMEDY_CLOSURE_UNSAFE"
                            )
                original_intent = await self.canonical.get_version(
                    principal,
                    str(launch.start.input["conversation_id"]),
                    launch.admission.intent.canonical_version,
                )
                if (
                    original_intent is None
                    or original_intent.canonical_ref != launch.admission.intent.canonical_ref
                    or remedy_original.proposal.outcome.intent != launch.admission.intent
                ):
                    raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_CANONICAL_UNAVAILABLE")
                await context_check()
                await self.tools.revalidate_evidence(principal, run_ref)
                await self.sessions.event(
                    principal,
                    run_ref,
                    ResearchEvent(
                        event_ref=self.step_identity(record) + ":remedy-closed",
                        actor="application",
                        kind="research.remedy.closed",
                        summary="Original independent veto retained; no corrective dispatch.",
                        occurred_at=utc_now(),
                        data={
                            "route": retained_remedy.decision.route,
                            "reason": working["review_remedy_closure"],
                            "original_review_ref": retained_remedy.decision.review_ref,
                            "tool_actions": 0,
                        },
                    ),
                )
                await self.sessions.finish(principal, run_ref, original_intent, remedy_original)
                return StepResult(working_state=working, result_ref="research-result:" + run_ref)
        if working.get("correction_declined"):
            original = ResearchCompletion.model_validate(working["correction_original"])
            if (
                correction_feedback is None
                or original.disposition != "WITHHELD"
                or original.review.assessment_ref != correction_feedback.assessment_ref
                or fingerprint(original.review.model_dump(mode="json"))
                != correction_feedback.assessment_fingerprint
            ):
                raise fail(ErrorCategory.INVALID_OPERATION, "CORRECTION_ORIGINAL_MISMATCH")
            await self.sessions.event(
                principal,
                run_ref,
                ResearchEvent(
                    event_ref=self.step_identity(record) + ":correction-declined",
                    actor="application",
                    kind="research.correction.declined",
                    summary="Correction could not be admitted; original independent veto retained.",
                    occurred_at=utc_now(),
                    data={
                        "reason": working["correction_declined"],
                        "original_review_ref": original.review.assessment_ref,
                    },
                ),
            )
            original_intent = await self.canonical.get_version(
                principal,
                str(launch.start.input["conversation_id"]),
                launch.admission.intent.canonical_version,
            )
            if original_intent is None:
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_CANONICAL_UNAVAILABLE")
            await self.sessions.finish(principal, run_ref, original_intent, original)
            return StepResult(working_state=working, result_ref="research-result:" + run_ref)
        if self.specialization_session is not None:
            specialization = await self.specialization_session(
                principal, record.snapshot.agent_run_id
            )
            if specialization is not None and "specialization_catalog" in working:
                specialization.admit_catalog(
                    SkillCatalogSnapshot.model_validate(working["specialization_catalog"])
                )
        elif launch.program.specialization_skill_ids:
            # Legacy admitted Research grants use the same pre-action consumption boundary.
            key = record.snapshot.agent_run_id
            specialization = self._skill_sessions.get(key)
            if specialization is None:
                specialization = SpecializationSession(
                    self.specialization_catalog,
                    launch.program.specialization_skill_ids,
                    context_ref=key,
                    check=gate.check,
                    admitted_catalogs=(
                        SkillCatalogSnapshot.model_validate(working["specialization_catalog"]),
                    ),
                    load_record=(
                        lambda ref: cast(Any, self.operations).operation(principal, key, ref)
                    )
                    if hasattr(self.operations, "operation")
                    else None,
                )
                if len(self._skill_sessions) >= 128:
                    self._skill_sessions.pop(next(iter(self._skill_sessions)))
                self._skill_sessions[key] = specialization
        intent = await self.canonical.get_version(
            principal,
            str(launch.start.input["conversation_id"]),
            launch.admission.intent.canonical_version,
        )
        if intent is None or intent.canonical_ref != launch.admission.intent.canonical_ref:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_CANONICAL_UNAVAILABLE")
        action_ref = run_ref + ":" + self.step_identity(record)
        if working.get("gap_recovery_declined"):
            action_ref += ":gap-baseline"
        source_snapshot = None
        original_started = None
        describe_access = getattr(self.tools, "source_access", None)
        if (
            optional_versions.get("research-source-access") == "v0.1"
            and describe_access is not None
        ):
            lookup_event = getattr(self.sessions, "recorded_event", None)
            original_started = (
                await lookup_event(principal, run_ref, action_ref + ":started")
                if lookup_event is not None
                else None
            )
            try:
                if original_started is not None:
                    if (
                        original_started.kind != "action.started"
                        or original_started.actor != "runtime"
                        or original_started.data.get("iteration") != working["iteration"]
                    ):
                        raise PolicyUnavailable("Original source admission differs")
                    source_snapshot = SourceAccessSnapshot.model_validate(
                        original_started.data.get("source_access_snapshot")
                    )
                else:
                    access = await describe_access(await self.capabilities.current())
                    scope_projection = getattr(self.tools, "access_scopes", None)
                    scopes = (
                        ()
                        if access.catalogue == "NOT_ENUMERATED"
                        else scope_projection()
                        if scope_projection is not None
                        else self.tools.catalog()[1]
                    )
                    source_snapshot = SourceAccessSnapshot(
                        source_access=access,
                        source_scope_fingerprints=tuple(fingerprint(s.scope_ref) for s in scopes),
                        source_scopes_fingerprint=fingerprint(
                            [s.model_dump(mode="json") for s in scopes]
                        ),
                    )
            except (ValueError, PolicyUnavailable):
                raise fail(
                    ErrorCategory.PERSISTENCE_UNAVAILABLE, "SOURCE_ACCESS_SNAPSHOT_UNAVAILABLE"
                ) from None
        started = original_started or await self.sessions.event(
            principal,
            run_ref,
            ResearchEvent(
                event_ref=action_ref + ":started",
                actor="runtime",
                kind="action.started",
                summary="Research action admitted against the accepted intent and current limits.",
                occurred_at=utc_now(),
                data={
                    "iteration": record.working_state["iteration"],
                    **(
                        {"source_access_snapshot": source_snapshot.model_dump(mode="json")}
                        if source_snapshot is not None
                        else {}
                    ),
                },
            ),
        )
        sources = await self.sessions.observations(principal, run_ref)
        allowed_refs = set(working.get("observation_refs", []))
        if working.get("gap_recovery_declined"):
            allowed_refs &= set(working["gap_recovery_observation_refs"])
        sources = tuple(source for source in sources if source.observation_ref in allowed_refs)
        history = tuple(
            ResearchHistoryItem.model_validate(item) for item in working.get("history", [])
        )
        # Leave two Runtime steps available for finishing and independent feedback.
        maximum_actions = min(30, max(0, record.limits.max_steps - 2))
        settings = await self.capabilities.current()
        admitted_settings = launch.start.input.get("admin_capabilities", {})
        composition_available = (
            launch.focused_scope is None
            and isinstance(admitted_settings, dict)
            and admitted_settings.get("enable_brief_composition") is True
            and settings.enable_brief_composition
        )
        finishing_calls = finishing_model_calls(
            reference_repair=optional_versions.get("research-reference-repair") in {"v0.1", "v0.2"},
            audit_repair=optional_versions.get("research-review-audit-repair") == "v0.1",
            composition=composition_available,
            attention=settings.enable_attention_intelligence
            and optional_versions.get("attention") is not None,
            composition_attempts=self.composition_attempts,
            correction=bounded_correction
            and advisory_context is None
            and not review_acquisition
            and not working.get("gap_recovery_original")
            and int(working["review_attempts"]) == 0,
        )
        selector_calls = (
            finishing_selection_calls(
                specialization,
                world=world_available,
                composition=composition_available,
                attention=settings.enable_attention_intelligence
                and optional_versions.get("attention") is not None,
            )
            if bounded_correction
            else 0
        )
        finishing_calls += selector_calls
        remaining = max(
            0,
            min(
                maximum_actions - int(working["iteration"]),
                record.limits.max_tool_calls - record.snapshot.usage.tool_calls,
                record.limits.max_model_calls - record.snapshot.usage.model_calls - finishing_calls,
            ),
        )
        initial_retry_credit = (
            retry_credit(working, allocation.recovery_tool_calls)
            if inspection_retry and allocation is not None
            else 0
        )
        if allocation is not None and not working.get("gap_recovery_used"):
            remaining = min(
                remaining,
                max(
                    0,
                    allocation.initial_tool_calls
                    + initial_retry_credit
                    - record.snapshot.usage.tool_calls,
                ),
            )
        if correction_feedback is not None:
            remaining = 0  # Retained evidence only; independently enforced below before dispatch.
        gap_original_value = (
            working.get("correction_original")
            if review_acquisition
            else working.get("gap_recovery_original")
        )
        gap_original = (
            ResearchCompletion.model_validate(gap_original_value)
            if gap_original_value is not None
            else None
        )
        denial_guard = (
            optional_versions.get(DENIAL_GUARD) == DENIAL_GUARD_VERSION
            and gap_original is None
            and correction_feedback is None
            and not working.get("gap_recovery_declined")
        )
        # Find travels only on denial-guarded (scoped) tool arguments.
        inspection_find = (
            denial_guard and optional_versions.get(INSPECTION_FIND) == INSPECTION_FIND_VERSION
        )
        host_denials = (
            denial_guard
            and optional_versions.get(INSPECTION_HOST_DENIALS) == INSPECTION_HOST_DENIALS_VERSION
        )
        if gap_original is not None:
            if (
                optional_versions.get("research-evidence-gap-recovery")
                not in {"v0.1", "v0.2", "v0.3"}
                or working.get("gap_recovery_used") is not True
                or gap_original.proposal.outcome.run_ref != run_ref
                or (not review_acquisition and not material_gaps(gap_original.review))
            ):
                raise fail(ErrorCategory.INVALID_OPERATION, "EVIDENCE_GAP_STATE_MISMATCH")
            remaining = recovery_remaining(
                used=True,
                actions=int(working.get("gap_recovery_actions", 0)),
                ordinary_remaining=remaining,
            )
            if allocation is not None:
                remaining = min(
                    remaining,
                    max(
                        0,
                        allocation.recovery_tool_calls
                        - int(working.get("gap_recovery_actions", 0))
                        - initial_retry_credit,  # Already spent by failed reads.
                    ),
                )
            if review_acquisition:
                remaining = min(
                    remaining,
                    working["review_acquisition_limit"]
                    - int(working.get("gap_recovery_actions", 0)),
                )
        retained_allowance = None
        if denial_guard or optional_versions.get("research-sequence-feasibility") == "v0.1":
            # Read the immutable event before attempting to append changed usage.
            # This is reconstruction only; every new claim uses live accounting.
            lookup_allowance = getattr(self.sessions, "recorded_event", None)
            if lookup_allowance is not None:
                retained_allowance = await lookup_allowance(
                    principal, run_ref, action_ref + ":allowance"
                )
        allowance = retained_allowance or await self.sessions.event(
            principal,
            run_ref,
            ResearchEvent(
                event_ref=action_ref + ":allowance",
                actor="runtime",
                kind="execution.allowance",
                summary="Investigation allowance retains enabled finishing model calls.",
                occurred_at=utc_now(),
                data={
                    "finishing_model_calls": finishing_calls,
                    "finishing_selection_calls": selector_calls,
                    "remaining_actions": remaining,
                    "limits": record.limits.model_dump(mode="json"),
                    "usage": record.snapshot.usage.model_dump(mode="json"),
                },
            ),
        )
        if (
            denial_guard
            or remedy_enabled
            or optional_versions.get("research-sequence-feasibility") == "v0.1"
        ):
            # A crash after paid completion but before the route checkpoint must
            # reconstruct identical model inputs. Reuse this action's original
            # context allowance, never its authority to dispatch: every new
            # operation still faces live Runtime/financial/source admission.
            admitted_remaining = allowance.data.get("remaining_actions")
            if (
                allowance.kind != "execution.allowance"
                or allowance.actor != "runtime"
                or allowance.data.get("limits") != record.limits.model_dump(mode="json")
                or type(admitted_remaining) is not int
                or not 0 <= admitted_remaining <= 30
            ):
                raise fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_REMEDY_ALLOWANCE_MISMATCH")
            remaining = admitted_remaining
        refresh = getattr(self.tools, "refresh", None)
        if refresh is not None:
            await refresh()
        discovery_available, source_scopes = self.tools.catalog()
        source_access = None
        if source_snapshot is not None:
            source_access = source_snapshot.source_access
            try:
                replay_scopes = getattr(self.tools, "replay_scopes", None)
                if source_snapshot.source_scope_fingerprints:
                    if replay_scopes is None:
                        raise PolicyUnavailable("Source metadata projection unavailable")
                    source_scopes = replay_scopes(
                        source_snapshot.source_scope_fingerprints, source_access.observed_at
                    )
                else:
                    source_scopes = ()
                if fingerprint([s.model_dump(mode="json") for s in source_scopes]) != (
                    source_snapshot.source_scopes_fingerprint
                ):
                    raise PolicyUnavailable("Admitted source metadata differs")
            except (ValueError, PolicyUnavailable):
                raise fail(
                    ErrorCategory.PERSISTENCE_UNAVAILABLE, "SOURCE_ACCESS_SNAPSHOT_UNAVAILABLE"
                ) from None
        remaining_cost = max(
            0.0,
            record.limits.max_cost_usd
            - record.snapshot.usage.cost_usd
            - record.snapshot.usage.reserved_cost_usd,
        )
        discovery_capabilities = tuple(
            c for c in self.tools.discovery_catalog() if c.max_cost_usd <= remaining_cost
        )
        directory = None
        conditions: dict[str, str] = {}
        enabled = working.get("directory_enabled", self.source_directory.enabled)
        if enabled:
            current_directory, lookup_status = self.source_directory.lookup()
            if not self.source_directory.enabled:
                # Removal of optional configuration cannot erase the admitted snapshot.
                lookup_status = "FAILED"
        else:
            current_directory, lookup_status = DirectorySnapshot(), "DISABLED"
        if "curated_sources" in working:
            directory = DirectorySnapshot.model_validate(working["curated_sources"])
            if fingerprint(directory.model_dump(mode="json")) != working.get(
                "curated_sources_fingerprint"
            ):
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "CURATED_DIRECTORY_SNAPSHOT_CHANGED")
            if "curated_source_selection" in working:
                refs = working["curated_source_selection"]
                if (
                    len(refs) > 4
                    or len(set(refs)) != len(refs)
                    or not set(refs).issubset({s.source_id for s in directory.sources})
                    or fingerprint(refs) != working.get("curated_source_selection_fingerprint")
                ):
                    raise fail(
                        ErrorCategory.AUTHORIZATION_DENIED, "CURATED_DIRECTORY_SELECTION_CHANGED"
                    )
            try:
                conditions = {
                    source.source_id: self.source_directory.condition(
                        source, current_snapshot=current_directory
                    )
                    if lookup_status not in {"FAILED", "DISABLED"}
                    else "LOOKUP_FAILED"
                    for source in directory.sources
                }
            except DirectoryConfigurationError:
                lookup_status = "FAILED"
                conditions = {s.source_id: "LOOKUP_FAILED" for s in directory.sources}
        lookup_data = {
            "status": lookup_status,
            "attempted": lookup_status != "DISABLED",
            "admission_status": working.get("directory_lookup_at_admission", "LEGACY"),
            "offered_count": len(directory.sources) if directory and enabled else 0,
            "conditions": conditions,
        }
        await self.sessions.event(
            principal,
            run_ref,
            ResearchEvent(
                # Availability may change after a crash before the step checkpoint.
                # Each distinct observed outcome has its own immutable event identity.
                event_ref=action_ref + ":directory-lookup:" + fingerprint(lookup_data),
                actor="runtime",
                kind="curated-directory.lookup",
                summary="Optional source directory lookup: " + lookup_status,
                occurred_at=utc_now(),
                data=lookup_data,
            ),
        )
        metadata_loader = getattr(self.sessions, "inspection_metadata", None)
        metadata = (
            await metadata_loader(principal, run_ref)
            if metadata_loader is not None and any(h.inspection for h in history)
            else {}
        )
        model_history = (
            project_history(history, metadata) if any(h.inspection for h in history) else history
        )
        if optional_versions.get("research-inspection-feedback") == "v0.1" and (
            model_history != history
        ):
            lookup = getattr(self.operations, "operation", None)
            if lookup is not None:
                for suffix in (
                    ":decide",
                    ":propose",
                    ":propose:reference-repair:1",
                    ":review",
                    ":review:audit-repair:1",
                ):
                    prior = await lookup(
                        principal, record.snapshot.agent_run_id, action_ref + suffix
                    )
                    if prior is not None:
                        # Never reinterpret a retained/ambiguous paid operation using
                        # compacted or previously unattributed source context.
                        raise fail(
                            ErrorCategory.AUTHORIZATION_DENIED,
                            "RESEARCH_LEGACY_FEEDBACK_CONTEXT_UNAVAILABLE",
                        )
        raw_windows = tuple(
            ResearchInspectionWindow.model_validate(item)
            for item in working.get("inspection_windows", [])
        )
        context = ResearchInput(
            locator_judgment_version="v0.1"
            if optional_versions.get("research-locator-judgment") == "v0.1"
            else None,
            pdf_inspection_version="v0.1"
            if optional_versions.get("pdf-inspection") == "v0.1"
            else None,
            inspection_feedback_version=optional_versions.get("research-inspection-feedback")
            if optional_versions.get("research-inspection-feedback") in {"v0.1", "v0.2"}
            else None,
            gap_recovery=gap_original.review.sufficiency if gap_original else None,
            gap_requirement_refs=(
                acquisition_requirement_refs(gap_original, retained_remedy.decision)
                if review_acquisition and retained_remedy is not None
                else material_gap_references(gap_original.review)
            )
            if gap_original
            and optional_versions.get("research-evidence-gap-recovery") in {"v0.2", "v0.3"}
            else None,
            gap_recovery_closure=GapRecoveryClosure.model_validate(working["gap_recovery_closure"])
            if working.get("gap_recovery_closure")
            else None,
            # Advice is the immutable admitted snapshot, not a mutable lookup result.
            # Keep decision/replay inputs stable across optional configuration outages.
            # Current lifecycle and independent rights are checked at tool dispatch.
            curated_sources=directory if enabled else None,
            curated_source_conditions={s.source_id: "PINNED_METADATA" for s in directory.sources}
            if directory and enabled
            else {},
            curated_source_selection=tuple(working["curated_source_selection"])
            if "curated_source_selection" in working and enabled
            else None,
            directory_gap_search_available=not working.get("directory_gap_search_used", False)
            if directory and enabled
            else None,
            specialization_catalog=self.specialization_catalog.eligible_snapshot(
                SkillCatalogSnapshot.model_validate(working["specialization_catalog"])
            )
            if "specialization_catalog" in working
            else None,
            selected_specializations=tuple(
                SkillRef.model_validate(ref) for ref in working.get("selected_specializations", [])
            ),
            focused_scope=launch.focused_scope,
            advisory=json.loads(json.dumps(advisory_context.model_payload()))
            if advisory_context
            else None,
            world_authority_version="v0.1"
            if world_available and optional_versions.get("world-review-authority") == "v0.1"
            else None,
            new_world_identity_refs=allocated_world_refs(run_ref) if world_available else (),
            world_knowledge_available=world_available,
            world_context=tuple(
                WorldRevision.model_validate(x) for x in working.get("world_context", [])
            ),
            intent=intent,
            run_ref=run_ref,
            historical_context=(
                await self.research_history.assemble(
                    principal,
                    launch.admission.tracking_ref,
                    tuple(working.get("historical_refs", [])),
                )
                if self.research_history
                else ()
            ),
            observations=sources,
            discovery_available=discovery_available and bool(discovery_capabilities),
            discovery_capabilities=discovery_capabilities,
            source_scopes=source_scopes,
            source_access=source_access,
            original_dialogue=dialogue,
            dialogue_status=working.get("dialogue_status", "UNAVAILABLE"),
            dialogue_limitations=tuple(working.get("dialogue_limitations", [])),
            inspection_windows=model_inspection_windows(raw_windows, sources),
            candidates=tuple(
                ResearchCandidate.model_validate(item) for item in working.get("candidates", [])
            ),
            history=model_history,
            evaluator_objections=tuple(working.get("objections", [])),
            correction_feedback=correction_feedback,
            correction_context=(
                correction_context(
                    intent,
                    ResearchCompletion.model_validate(working["correction_original"]),
                    sources,
                )
                if correction_feedback is not None
                and optional_versions.get("research-correction-context") == "v0.1"
                else None
            ),
            remaining_actions=remaining,
            observed_at=started.occurred_at,
        )
        context = context.model_copy(
            update={
                "historical_source_leads": historical_source_leads(context.historical_context),
            }
        )
        operations = ResearchBudgetOperations(self.operations, self.sessions, launch, gate)

        async def metadata_check() -> None:
            revalidate = getattr(self.tools, "revalidate_locator_metadata", None)
            if revalidate is None:
                raise fail(
                    ErrorCategory.AUTHORIZATION_DENIED, "SNAPSHOT_LOCATOR_METADATA_UNAVAILABLE"
                )
            await revalidate(source_scopes)

        locator_check = (
            metadata_check if optional_versions.get("snapshot-locator-metadata") == "v0.1" else None
        )
        guarded = _AuthorizedResearchModel(
            self.model,
            gate,
            self.tools,
            principal,
            run_ref,
            context_check,
            metadata_check=locator_check,
        )
        if launch.focused_scope is not None:
            await context_check()
            permits = {
                p.observation_ref: p for p in await self.sessions.permits(principal, run_ref)
            }
            body = context.model_dump(mode="json")
            # System-issued source authority is metadata, not private user evidence.
            bindings: dict[tuple[str | int, ...], str] = {
                ("run_ref",): run_ref,
                **{
                    ("intent", *path): value
                    for path, value in canonical_bindings(intent).items()
                    if path != ("authority_fingerprint",)
                },
            }
            # The focused scope is the exact immutable admitted launch, not a model proposal.
            scope = launch.focused_scope
            assert scope is not None
            for field in ("child_ref", "thread_ref", "turn_ref", "context_fingerprint"):
                bindings[("focused_scope", field)] = getattr(scope, field)
            for field in ("owner_scope", "tracking_ref", "brief_ref", "edit_token"):
                bindings[("focused_scope", "fence", field)] = getattr(scope.fence, field)
            for field in ("parent_intent", "current_intent"):
                bindings[("focused_scope", "fence", field, "canonical_ref")] = getattr(
                    scope.fence, field
                ).canonical_ref
            for index, ref in enumerate(scope.interpretation_basis_refs):
                bindings[("focused_scope", "interpretation_basis_refs", index)] = ref
            for index, history_item in enumerate(history):
                bindings[("history", index, "action_ref")] = history_item.action_ref
                for j, ref in enumerate(history_item.observation_refs):
                    if ref not in {source.observation_ref for source in sources}:
                        raise ValueError("history observation outside admitted sources")
                    bindings[("history", index, "observation_refs", j)] = ref
            for index, source_scope in enumerate(source_scopes):
                for field in ("scope_ref", "rights_ref", "license_ref"):
                    bindings[("source_scopes", index, field)] = getattr(source_scope, field)
            if context.source_access is not None:
                digest = context.source_access.policy_digest
                if digest is not None:
                    bindings[("source_access", "policy_digest")] = digest
            for index, dialogue_turn in enumerate(dialogue):
                bindings[("original_dialogue", index, "evidence_ref")] = dialogue_turn.evidence_ref
            for index, source in enumerate(sources):
                permit = permits.get(source.observation_ref)
                if permit is None:
                    raise fail(ErrorCategory.AUTHORIZATION_DENIED, "FOCUSED_SOURCE_PERMIT_MISSING")
                bindings.update(
                    {
                        ("observations", index, *path): value
                        for path, value in observation_bindings(source, permit).items()
                    }
                )
            for index, window in enumerate(context.inspection_windows):
                bindings[("inspection_windows", index, "observation_ref")] = window.observation_ref
            builder = TaskPrivacyBuilder()
            # Mixed task data is never labeled public wholesale. Every original
            # field remains screened, split only at authoritative source boundaries.
            for field, role in (
                ("observations", "RESEARCH_EVIDENCE"),
                ("world_context", "SHARED_WORLD"),
            ):
                values = body.pop(field)
                for index, item in enumerate(values):
                    item_bindings = {
                        path[2:]: value
                        for path, value in bindings.items()
                        if path[:2] == (field, index)
                    }
                    boundary = (
                        public_research_boundary(
                            sources[index], permits[sources[index].observation_ref], internal=True
                        )
                        if field == "observations"
                        else shared_world_boundary(context.world_context[index])
                    )
                    builder.add(role, item, item_bindings, boundary=boundary)
            residual_bindings = {
                path: value
                for path, value in bindings.items()
                if path[0] not in {"observations", "world_context"}
            }
            builder.add("RESEARCH_INPUT", body, residual_bindings)
            document = builder.build(
                "FOCUSED_CONTEXT", fingerprint(context.model_dump(mode="json"))
            )
            if not (
                await self.privacy.permit_task_context(principal, document)
                if isinstance(self.privacy, TypedTaskPrivacyReview)
                else isinstance(self.privacy, TaskPrivacyReview)
                and await self.privacy.permit_task_output(principal, context.model_dump_json())
            ):
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "FOCUSED_CONTEXT_DENIED")
        correction_privacy_active = (
            bounded_privacy_available
            and advisory_context is not None
            and correction_feedback is not None
            and gap_original is None
            and not review_acquisition
        )
        privacy_parents: dict[str, RuntimeOperationRecord] = {}
        if advisory_context is not None or launch.focused_scope is not None:
            # Screen before the durable model ledger and independent critic.
            from pib.model.guarded import RevalidatingModel

            async def screen_research(
                request: ModelRequest, response: ModelResponse, output_type: type[BaseModel]
            ) -> None:
                assert self.privacy is not None
                if launch.focused_scope is not None and isinstance(
                    self.privacy, TypedTaskPrivacyReview
                ):
                    from pib.application.task_privacy_outputs import research_output_document

                    document = selection_privacy_document(request, response, output_type)
                    if document is None:
                        document = research_output_document(output_type, response.output, context)
                    permitted = await self.privacy.permit_task_context(principal, document)
                else:

                    async def permit_output() -> bool:
                        if contains_research_secret_or_payment_data(response.output):
                            return False
                        if not isinstance(self.privacy, TaskPrivacyReview):
                            return False
                        from pib.adapters.model.local_knowledge_privacy import LocalKnowledgePrivacy

                        if type(self.privacy) is LocalKnowledgePrivacy and issubclass(
                            output_type,
                            (ResearchPublication, WorldResearchSynthesis, ResearchReviewResponse),
                        ):
                            from pib.application.task_privacy_outputs import (
                                research_output_document,
                            )

                            document = research_output_document(
                                output_type, response.output, context, preserve_original=True
                            )
                            return await self.privacy.permit_task_output(
                                principal, json.dumps(response.output), document=document
                            )
                        return await self.privacy.permit_task_output(
                            principal, json.dumps(response.output)
                        )

                    if correction_privacy_active:
                        from pib.adapters.model.local_knowledge_privacy import LocalKnowledgePrivacy

                        assert type(self.privacy) is LocalKnowledgePrivacy and sequence is not None
                        child_ref = request.operation_ref + ":post-response:1"
                        parent = await operations.register_model_child(
                            principal,
                            record.snapshot.agent_run_id,
                            request.operation_ref,
                            child_ref,
                            fingerprint(response.model_dump(mode="json")),
                        )
                        privacy_parents[child_ref] = parent
                        sequence.privacy_parents[child_ref] = request.operation_ref
                        marker = parent.attribution["model_child"]
                        assert isinstance(marker, dict)
                        child_gateway = DurableModelGateway(
                            provider=guarded,
                            repository=operations,
                            principal=principal,
                            agent_run_id=record.snapshot.agent_run_id,
                            conversation_id=record.conversation_id,
                            versions=record.snapshot.versions,
                            telemetry=self.telemetry,
                            timeout_seconds=record.limits.operation_timeout_seconds,
                            output_capacity_policy=record.limits.output_capacity_policy,
                            input_token_price_usd=launch.program.input_token_price_usd,
                            output_token_price_usd=launch.program.output_token_price_usd,
                            admission_check=correction_request_admission,
                            funded_sequence_roles=funded_sequence_roles,
                            parent_operation={
                                "operation_ref": parent.operation_ref,
                                "request_fingerprint": parent.request_fingerprint,
                                "response_fingerprint": str(marker["response_fingerprint"]),
                            },
                        )
                        with self.privacy.task_model_scope(
                            _BoundPrivacyModel(sequence.wrap(child_gateway), child_ref)
                        ):
                            permitted = await permit_output()
                    else:
                        permitted = await permit_output()
                if not permitted:
                    raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_PRIVATE_OUTPUT_DENIED")

            personal_model: ModelPort = RevalidatingModel(
                guarded, context_check, typed_screen=screen_research, preserve_receipt=True
            )
        else:
            personal_model = guarded
        qualified_baseline = qualified_gap_enabled and bool(working.get("gap_recovery_declined"))
        sequence = None
        acquisition_tool_cost = 0.0
        acquisition_bound_unknown = False
        if review_acquisition:
            try:
                acquisition_tool_cost = max(
                    self.tools.policy(name).max_cost_usd
                    for name in {
                        "research.inspect",
                        *(c.tool_name for c in context.discovery_capabilities),
                    }
                )
            except (PortError, ValueError):
                acquisition_bound_unknown = True
        if optional_versions.get("research-sequence-feasibility") == "v0.1" and (
            correction_feedback is not None or gap_original is not None
        ):
            sequence = ResearchSequence(
                finishing_roles(
                    reference_repair=optional_versions.get("research-reference-repair")
                    in {"v0.1", "v0.2"},
                    audit_repair=optional_versions.get("research-review-audit-repair") == "v0.1",
                    selectors=selector_calls,
                    composition=composition_available,
                    composition_attempts=self.composition_attempts,
                    attention=settings.enable_attention_intelligence
                    and optional_versions.get("attention") is not None,
                    attention_correction=attention_correction,
                ),
                record.limits.output_capacity_policy,
                provider=record.snapshot.versions.model_provider,
                input_price=launch.program.input_token_price_usd,
                output_price=launch.program.output_token_price_usd,
                scope=sequence_scope(
                    principal,
                    record.snapshot.agent_run_id,
                    record.limits,
                    record.snapshot.versions.model_dump(mode="json"),
                ),
                funding=fingerprint(launch.program.model_dump(mode="json")),
                context=fingerprint(
                    [context.model_dump(mode="json"), working.get("correction_original")]
                ),
                # Historical qualified-gap paths remain opaque; only the explicit
                # reviewer-acquisition pin supplies a bounded executable envelope.
                unknown=(advisory_context is not None and not correction_privacy_active)
                or launch.focused_scope is not None
                or (gap_original is not None and not review_acquisition and not qualified_baseline)
                or acquisition_bound_unknown,
                acquisition_actions=remaining
                if review_acquisition and not qualified_baseline
                else 0,
                tool_cost_usd=acquisition_tool_cost,
                privacy_screening=correction_privacy_active,
            )
        if sequence is not None and qualified_baseline:
            # No producer/review can execute when the exact original completion is retained.
            # Attention evaluation and every other enabled finishing role remain.
            sequence.finish_synthesis()
            sequence.roles["evaluation"] -= 1 + int(
                optional_versions.get("research-review-audit-repair") == "v0.1"
            )
        correction_review_pending = True

        def funded_sequence_roles(
            request: ModelRequest, output_type: type[BaseModel]
        ) -> dict[str, int]:
            assert sequence is not None
            return sequence.pending_roles(request.operation_ref, operation_role(output_type))

        async def correction_request_admission(
            request: ModelRequest, output_type: type[BaseModel]
        ) -> RemainingSequence | None:
            if sequence is not None:
                lookup = getattr(self.operations, "operation", None)
                getter = getattr(self.operations, "get", None)
                safe = getattr(self.operations, "authority_wait_safe", None)
                if lookup is None or getter is None or safe is None:
                    raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "CORRECTION_SEQUENCE_UNKNOWN")
                prior = await lookup(principal, record.snapshot.agent_run_id, request.operation_ref)
                if prior is not None:
                    return None  # Existing durable identities own replay/ambiguity.
                if review_acquisition and sequence.tool_calls:
                    available = getattr(self.tools, "inspection_available", None)
                    if available is None or not any(
                        [await available(str(c.url)) for c in context.candidates]
                    ):
                        raise fail(
                            ErrorCategory.RESOURCE_LIMIT_REACHED,
                            "CORRECTION_SEQUENCE_NO_AUTHORIZED_LEAD",
                        )
                plan = sequence.demand(request, output_type)
                current = await getter(principal, record.snapshot.agent_run_id)
                financial = await self.sessions.financial_status(principal, run_ref)
                parent = privacy_parents.get(request.operation_ref)
                if parent is not None:
                    live_parent = await lookup(
                        principal, record.snapshot.agent_run_id, parent.operation_ref
                    )
                    pending_tokens = parent.attribution.get("token_reservation")
                    pending_cost = parent.attribution.get("cost_reservation")
                    pending_safe = (
                        live_parent == parent
                        and parent.status == OperationStatus.STARTED
                        and sequence.active.get(parent.operation_ref) is not None
                        and sequence.active.get(request.operation_ref) == "privacy"
                        and type(pending_tokens) is int
                        and isinstance(pending_cost, (int, float))
                        and current.snapshot.usage.reserved_tokens == pending_tokens
                        and abs(current.snapshot.usage.reserved_cost_usd - pending_cost) < 1e-9
                        and financial.unresolved_operation_count == 1
                        and financial.unsettled_operation_count == 1
                    )
                else:
                    pending_safe = (
                        await safe(principal, record.snapshot.agent_run_id)
                        and not current.snapshot.usage.reserved_tokens
                        and not current.snapshot.usage.reserved_cost_usd
                        and not financial.unresolved_operation_count
                        and not financial.unsettled_operation_count
                    )
                if not pending_safe:
                    raise fail(
                        ErrorCategory.RESOURCE_LIMIT_REACHED, "CORRECTION_SEQUENCE_UNRESOLVED"
                    )
                quote = quote_model_request(
                    request,
                    output_type,
                    record.snapshot.versions.model_provider,
                    launch.program.input_token_price_usd,
                    launch.program.output_token_price_usd,
                )
                programme_remaining = await self.sessions.remaining_budget(principal, launch)
                decision_reason = "FIT"
                try:
                    check_sequence_capacity(current, plan, quote.tokens, quote.cost_usd)
                    if quote.cost_usd + plan.tail_cost_usd > programme_remaining:
                        raise fail(
                            ErrorCategory.RESOURCE_LIMIT_REACHED, "SEQUENCE_CAPACITY_PROGRAMME"
                        )
                except PortError as error:
                    if not error.error.code.startswith("SEQUENCE_CAPACITY_"):
                        raise
                    decision_reason = error.error.code
                    # Only this preclaim refusal is eligible for unpaid decline.
                    raise fail(
                        ErrorCategory.RESOURCE_LIMIT_REACHED,
                        "CORRECTION_SEQUENCE_"
                        + error.error.code.removeprefix("SEQUENCE_CAPACITY_"),
                    ) from None
                finally:
                    usage = current.snapshot.usage
                    await self.sessions.event(
                        principal,
                        run_ref,
                        ResearchEvent(
                            event_ref=request.operation_ref + ":sequence-feasibility",
                            actor="application",
                            kind="research.sequence.feasibility",
                            occurred_at=utc_now(),
                            summary="Conditional sequence feasibility; no future funds held.",
                            data={
                                "version": plan.version,
                                "plan": {"record_fingerprint": plan.plan_fingerprint},
                                "scope": {"record_fingerprint": plan.scope_fingerprint},
                                "funding": {"record_fingerprint": plan.funding_fingerprint},
                                "review_ref": correction_feedback.assessment_ref
                                if correction_feedback
                                else retained_remedy.decision.review_ref
                                if review_acquisition and retained_remedy
                                else None,
                                "reason": decision_reason,
                                "estimate_kind": "EXACT_CURRENT_PLUS_ROLE_CEILINGS",
                                "current": {"tokens": quote.tokens, "cost_usd": quote.cost_usd},
                                "tail": {
                                    "tokens": plan.tail_tokens,
                                    "cost_usd": plan.tail_cost_usd,
                                    "model_calls": plan.tail_model_calls,
                                    **(
                                        {
                                            "tool_calls": plan.tail_tool_calls,
                                            "steps": plan.tail_steps,
                                        }
                                        if review_acquisition
                                        else {}
                                    ),
                                },
                                "token_shortfall": max(
                                    0,
                                    usage.input_tokens
                                    + usage.output_tokens
                                    + usage.reserved_tokens
                                    + quote.tokens
                                    + plan.tail_tokens
                                    - current.limits.max_total_tokens,
                                ),
                                "run_shortfall": {
                                    "cost_usd": max(
                                        0,
                                        usage.cost_usd
                                        + usage.reserved_cost_usd
                                        + quote.cost_usd
                                        + plan.tail_cost_usd
                                        - current.limits.max_cost_usd,
                                    )
                                },
                                "programme_shortfall": {
                                    "cost_usd": max(
                                        0, quote.cost_usd + plan.tail_cost_usd - programme_remaining
                                    )
                                },
                            },
                        ),
                    )
                return plan
            if (
                gap_original is not None
                and not working.get("gap_recovery_declined")
                and correction_review_pending
                # A retained correction after the gap's fresh review owns its own
                # optional refusal. Do not roll back acquired evidence/judgments.
                # Already admitted legacy runs retain their original routing.
                and not (
                    correction_feedback is not None
                    and optional_versions.get("research-correction-context") == "v0.1"
                )
            ):
                lookup = getattr(self.operations, "operation", None)
                prior = (
                    await lookup(principal, record.snapshot.agent_run_id, request.operation_ref)
                    if lookup
                    else None
                )
                if prior is not None:
                    return None  # Existing durable operation identities own replay/ambiguity.
                getter = getattr(self.operations, "get", None)
                current = (
                    await getter(principal, record.snapshot.agent_run_id) if getter else record
                )
                proposed = (
                    await lookup(principal, record.snapshot.agent_run_id, action_ref + ":propose")
                    if lookup
                    else None
                )
                completed_repairs = 0
                if lookup:
                    for suffix in (
                        ":propose:reference-repair:1",
                        ":review",
                        ":review:audit-repair:1",
                    ):
                        receipt = await lookup(
                            principal, record.snapshot.agent_run_id, action_ref + suffix
                        )
                        completed_repairs += int(
                            receipt is not None and receipt.status == OperationStatus.SUCCEEDED
                        )
                primary = request.operation_ref in {
                    action_ref + ":propose",
                    action_ref + ":propose:reference-repair:1",
                    action_ref + ":review",
                    action_ref + ":review:audit-repair:1",
                }
                needed = correction_request_headroom(
                    finishing=finishing_calls,
                    # v0.2 reconciles live bindings just as retained correction does.
                    # Legacy admissions retain their original capacity decisions.
                    selectors_before=selector_calls
                    if optional_versions.get("research-finishing-capacity") == "v0.2"
                    else 0,
                    selectors_pending=finishing_selection_calls(
                        specialization,
                        world=world_available,
                        composition=composition_available,
                        attention=settings.enable_attention_intelligence
                        and optional_versions.get("attention") is not None,
                    )
                    if optional_versions.get("research-finishing-capacity") == "v0.2"
                    else 0,
                    synthesis_done=proposed is not None
                    and proposed.status == OperationStatus.SUCCEEDED,
                    primary=primary,
                    selector=optional_versions.get("research-finishing-capacity") == "v0.2"
                    and request.operation_ref.startswith("specialization:"),
                    completed_repairs=completed_repairs,
                )
                gap_reason = correction_capacity_reason(current, needed, additional_steps=0)
                bound = input_bytes(request, output_type)
                usage = current.snapshot.usage
                cost = (
                    bound * launch.program.input_token_price_usd
                    + request.max_output_tokens * launch.program.output_token_price_usd
                )
                if bound > 240000:
                    gap_reason = "INPUT_BOUND"
                elif (
                    usage.input_tokens
                    + usage.output_tokens
                    + usage.reserved_tokens
                    + bound
                    + request.max_output_tokens
                    > current.limits.max_total_tokens
                ):
                    gap_reason = "TOKEN_RESERVATION"
                elif usage.cost_usd + usage.reserved_cost_usd + cost > current.limits.max_cost_usd:
                    gap_reason = "COST_RESERVATION"
                remaining_budget = getattr(self.sessions, "remaining_budget", None)
                if remaining_budget and await remaining_budget(principal, launch) < cost:
                    gap_reason = "PROGRAMME_HEADROOM"
                if gap_reason:
                    raise fail(
                        ErrorCategory.RESOURCE_LIMIT_REACHED,
                        "GAP_CAPACITY_" + gap_reason,
                        request.operation_ref,
                    )
                return None
            if correction_feedback is None or not correction_review_pending:
                return None
            lookup = getattr(self.operations, "operation", None)
            if lookup is not None:
                prior = await lookup(principal, record.snapshot.agent_run_id, request.operation_ref)
                if prior is not None:
                    return None  # Durable replay/ambiguity is owned by the existing claim boundary.
            current = record
            getter = getattr(self.operations, "get", None)
            if getter is not None:
                current = await getter(principal, record.snapshot.agent_run_id)
            proposed = (
                await lookup(principal, record.snapshot.agent_run_id, action_ref + ":propose")
                if lookup is not None
                else None
            )
            synthesis_done = proposed is not None and proposed.status == OperationStatus.SUCCEEDED
            completed_repairs = 0
            if lookup is not None:
                for suffix in (":propose:reference-repair:1", ":review", ":review:audit-repair:1"):
                    receipt = await lookup(
                        principal, record.snapshot.agent_run_id, action_ref + suffix
                    )
                    completed_repairs += int(
                        receipt is not None and receipt.status == OperationStatus.SUCCEEDED
                    )
            pending_selectors = finishing_selection_calls(
                specialization,
                world=world_available,
                composition=composition_available,
                attention=settings.enable_attention_intelligence
                and optional_versions.get("attention") is not None,
            )
            required = correction_request_headroom(
                finishing=finishing_calls,
                selectors_before=selector_calls,
                selectors_pending=pending_selectors,
                synthesis_done=synthesis_done,
                primary=request.operation_ref
                in {
                    action_ref + ":propose",
                    action_ref + ":review",
                    action_ref + ":propose:reference-repair:1",
                    action_ref + ":review:audit-repair:1",
                },
                selector=request.operation_ref.startswith("specialization:"),
                completed_repairs=completed_repairs,
            )
            reason = correction_capacity_reason(current, required, additional_steps=0)
            bound = input_bytes(request, output_type)
            usage = current.snapshot.usage
            cost = (
                bound * launch.program.input_token_price_usd
                + request.max_output_tokens * launch.program.output_token_price_usd
            )
            if bound > 240000:
                reason = "INPUT_BOUND"
            elif (
                usage.input_tokens
                + usage.output_tokens
                + usage.reserved_tokens
                + bound
                + request.max_output_tokens
                > current.limits.max_total_tokens
            ):
                reason = "TOKEN_RESERVATION"
            elif usage.cost_usd + usage.reserved_cost_usd + cost > current.limits.max_cost_usd:
                reason = "COST_RESERVATION"
            remaining_budget = getattr(self.sessions, "remaining_budget", None)
            if remaining_budget is not None and cost > await remaining_budget(principal, launch):
                reason = "PROGRAMME_RESERVATION"
            if reason is not None:
                raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "CORRECTION_CAPACITY_" + reason)

            return None

        if allocation is not None and not working.get("gap_recovery_used"):

            async def initial_tool_admission(
                operation: RuntimeOperationRecord,
            ) -> RemainingSequence | None:
                # A phase quota, not a financial forecast of the finishing journey.
                # The existing atomic Runtime claim repeats this tool-headroom check.
                lookup = getattr(self.operations, "operation", None)
                getter = getattr(self.operations, "get", None)
                if lookup is None or getter is None:
                    raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "TOOL_ALLOCATION_UNAVAILABLE")
                if await lookup(principal, record.snapshot.agent_run_id, operation.operation_ref):
                    return None  # Durable receipts own replay and ambiguity.
                assert allocation is not None
                plan = RemainingSequence(
                    scope_fingerprint=sequence_scope(
                        principal,
                        record.snapshot.agent_run_id,
                        record.limits,
                        record.snapshot.versions.model_dump(mode="json"),
                    ),
                    plan_fingerprint=fingerprint(
                        [
                            allocation.model_dump(mode="json"),
                            "initial",
                            *(
                                [INSPECTION_RETRY, INSPECTION_RETRY_VERSION, initial_retry_credit]
                                if inspection_retry
                                else []
                            ),
                        ]
                    ),
                    funding_fingerprint=fingerprint(launch.program.model_dump(mode="json")),
                    operation_ref=operation.operation_ref,
                    tail_tokens=0,
                    tail_cost_usd=0,
                    tail_model_calls=0,
                    # Failed reads already spent part of the recovery quota.
                    tail_tool_calls=allocation.recovery_tool_calls - initial_retry_credit,
                )
                current = await getter(principal, record.snapshot.agent_run_id)
                check_sequence_capacity(current, plan, 0, 0, model_calls=0, tool_calls=1)
                return plan

            operations.tool_admission = initial_tool_admission

        if review_acquisition and sequence is not None:

            async def tool_sequence_admission(
                operation: RuntimeOperationRecord,
            ) -> RemainingSequence | None:
                lookup = getattr(self.operations, "operation", None)
                getter = getattr(self.operations, "get", None)
                safe = getattr(self.operations, "authority_wait_safe", None)
                if lookup is None or getter is None or safe is None:
                    raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "CORRECTION_SEQUENCE_UNKNOWN")
                prior = await lookup(
                    principal, record.snapshot.agent_run_id, operation.operation_ref
                )
                if prior is not None:
                    return None  # Existing receipts retain replay and ambiguity ownership.
                assert sequence is not None
                value = operation.attribution.get("cost_reservation")
                if not isinstance(value, (int, float)) or isinstance(value, bool):
                    raise fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_RESERVATION_INVALID")
                cost = float(value)
                plan = sequence.tool_demand(operation.operation_ref, cost)
                current = await getter(principal, record.snapshot.agent_run_id)
                financial = await self.sessions.financial_status(principal, run_ref)
                owned_pending = 0
                for ref in sequence.claimed_tools:
                    sibling = await lookup(principal, record.snapshot.agent_run_id, ref)
                    if (
                        sibling is not None
                        and sibling.status == OperationStatus.STARTED
                        and operation.attribution.get("batch_ref")
                        and sibling.attribution.get("batch_ref")
                        == operation.attribution["batch_ref"]
                        and sibling.attribution.get("batch_operation_refs")
                        == operation.attribution.get("batch_operation_refs")
                        and not sibling.attribution.get("dispatch_started")
                    ):
                        owned_pending += 1
                if (
                    financial.unresolved_operation_count != owned_pending
                    or financial.unsettled_operation_count != owned_pending
                    or current.snapshot.usage.reserved_tokens
                    or (
                        not owned_pending
                        and not await safe(principal, record.snapshot.agent_run_id)
                    )
                ):
                    raise fail(
                        ErrorCategory.RESOURCE_LIMIT_REACHED, "CORRECTION_SEQUENCE_UNRESOLVED"
                    )
                try:
                    check_sequence_capacity(current, plan, 0, cost, model_calls=0, tool_calls=1)
                    if cost + plan.tail_cost_usd > await self.sessions.remaining_budget(
                        principal, launch
                    ):
                        raise fail(
                            ErrorCategory.RESOURCE_LIMIT_REACHED, "SEQUENCE_CAPACITY_PROGRAMME"
                        )
                except PortError as error:
                    raise fail(
                        ErrorCategory.RESOURCE_LIMIT_REACHED,
                        "CORRECTION_SEQUENCE_"
                        + error.error.code.removeprefix("SEQUENCE_CAPACITY_"),
                    ) from None
                return plan

            operations.tool_admission = tool_sequence_admission
            operations.tool_claimed = sequence.claim_tool

        model: ModelPort = DurableModelGateway(
            provider=personal_model,
            repository=operations,
            principal=principal,
            agent_run_id=record.snapshot.agent_run_id,
            conversation_id=record.conversation_id,
            versions=record.snapshot.versions,
            telemetry=self.telemetry,
            timeout_seconds=record.limits.operation_timeout_seconds,
            output_capacity_policy=record.limits.output_capacity_policy,
            admission_check=correction_request_admission
            if correction_feedback is not None or gap_original is not None
            else None,
            funded_sequence_roles=funded_sequence_roles if correction_privacy_active else None,
            input_token_price_usd=launch.program.input_token_price_usd,
            output_token_price_usd=launch.program.output_token_price_usd,
        )
        if sequence is not None:
            model = sequence.wrap(model)
        if context.correction_context is not None:
            model = _OptionalCorrectionModel(
                model, self.operations, principal, record.snapshot.agent_run_id
            )
        if locator_check is not None:
            # Successful durable replay bypasses the raw provider guard. Check
            # before/after replay without changing request bytes or operation IDs.
            model = _AuthorizedResearchModel(
                model,
                gate,
                self.tools,
                principal,
                run_ref,
                context_check,
                metadata_check=locator_check,
            )
        if launch.start.input.get("purpose") == "fulfilment":
            current_capabilities = await self.capabilities.current()
            if not current_capabilities.enable_recurring_monitoring:
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RECURRING_MONITORING_DISABLED")
            planning_version = launch.start.input.get("fulfilment_version", FULFILMENT_VERSION)
            response_version = launch.start.input.get("fulfilment_response_version")
            if planning_version != FULFILMENT_VERSION and (
                planning_version != DEMO_FULFILMENT_VERSION or not self.demo_cadence
            ):
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "FULFILMENT_VERSION_UNAVAILABLE")
            if response_version is not None and (
                planning_version != DEMO_FULFILMENT_VERSION
                or response_version != DEMO_FULFILMENT_RESPONSE_VERSION
            ):
                raise fail(
                    ErrorCategory.VERSION_INCOMPATIBLE, "FULFILMENT_RESPONSE_VERSION_UNAVAILABLE"
                )
            capabilities = fulfilment_capabilities(
                brief_composition=current_capabilities.enable_brief_composition,
                source_inspection=bool(source_scopes)
                or (
                    all(
                        (
                            source_access.public_fetch,
                            source_access.public_inspect,
                            source_access.public_store,
                        )
                    )
                    if source_access is not None
                    else all(
                        getattr(current_capabilities, name)
                        for name in (
                            "allow_fetch_all_public",
                            "allow_inspect_all_public",
                            "allow_store_all_public",
                        )
                    )
                ),
                historical_context=self.research_history is not None,
                source_discovery=discovery_available,
                demo_cadence=planning_version == DEMO_FULFILMENT_VERSION,
            )
            fulfilment_proposal = await assess_fulfilment(
                model,
                json.dumps(
                    {
                        **json.loads(research_input_json(context)),
                        "available_fulfilment_capabilities": capabilities.available_capabilities,
                        "fulfilment_capability_catalogue": capabilities.model_dump(mode="json"),
                        "operating_limits": record.limits.model_dump(mode="json"),
                        "operating_approval_expires_at": launch.program.expires_at.isoformat(),
                    }
                ),
                action_ref + ":fulfilment",
                version=str(planning_version),
                response_version=str(response_version) if response_version is not None else None,
                max_output_tokens=record.limits.max_output_tokens,
                specialization=specialization,
            )
            if not set(fulfilment_proposal.basis_refs).issubset(set(intent.provenance_refs)):
                raise ValueError("fulfilment fulfilment_proposal has foreign provenance")
            await self.sessions.event(
                principal,
                run_ref,
                ResearchEvent(
                    event_ref=run_ref + ":fulfilment",
                    actor="researcher",
                    kind="fulfilment.assessed",
                    summary=fulfilment_proposal.explanation[:2000],
                    occurred_at=utc_now(),
                    data={
                        "version": planning_version,
                        **({"response_version": response_version} if response_version else {}),
                        "capability_catalogue_version": capabilities.version,
                        "proposal": fulfilment_proposal.model_dump(mode="json"),
                    },
                ),
            )
            return StepResult(working_state=working, result_ref="fulfilment-result:" + run_ref)
        compact_prompts: dict[str, Any] = (
            {"decision_prompt_version": COMPACT_PROMPT_VERSION}
            if optional_versions.get(COMPACT_CAPABILITY) == "v0.1"
            else {}
        )
        agent = ResearchAgent(
            **compact_prompts,
            quotation_delivery=optional_versions.get("brief-selected-writing") == "v0.2",
            evidence_isolation=optional_versions.get("research-evidence-isolation") == "v0.1",
            quote_source_span=optional_versions.get("research-quote-source-span") == "v0.1",
            quote_reference_repair=optional_versions.get("research-reference-repair") == "v0.2",
            reference_repair=optional_versions.get("research-reference-repair") in {"v0.1", "v0.2"},
            specialization=specialization,
            qualification_provenance_version="v0.3"
            if optional_versions.get("attention-qualifications") == "v0.9"
            else "v0.2"
            if optional_versions.get("attention-qualifications") == "v0.8"
            else "v0.1",
            qualification_provenance=optional_versions.get("attention-qualifications")
            in {"v0.1", "v0.2", "v0.3", "v0.4", "v0.5", "v0.6", "v0.7", "v0.8", "v0.9"},
            world_attention_boundary=(optional_versions.get("world-attention-boundary") == "v0.1"),
            model=model,
            max_output_tokens=record.limits.max_output_tokens,
            inspection_denial_guard=denial_guard,
            world_synthesis_version=(
                "v0.3" if optional_versions.get("world-synthesis") == "v0.3" else "v0.2"
            ),
        )
        denials = (
            tuple(
                InspectionDenial.model_validate(item)
                for item in working.get("inspection_denials", [])
            )
            if denial_guard
            else ()
        )
        rechecked_urls = (
            set(working.get("inspection_rechecked_urls", [])) if denial_guard else set()
        )
        inspection_policy_key = (
            fingerprint(
                [
                    launch.program.source_policy_ref,
                    context.source_access.model_dump(
                        mode="json", exclude={"observed_at", "settings_version", "catalogue"}
                    )
                    if context.source_access is not None
                    else None,
                ]
            )
            if denial_guard
            else ""
        )
        if working.get("gap_recovery_declined"):
            decision = ResearchDecision(
                action="finish",
                skill="synthesis",
                summary="Recovery closed before acquisition; retain the original review and all "
                "known receipts for normal publication checks."
                if qualified_baseline
                else "Unpaid recovery admission refused; deliver the original independently "
                "reviewed qualified result with its original evidence.",
                specializations=context.selected_specializations,
            )
        elif correction_feedback is not None:
            # The model authors the correction in synthesis. Application restricts its
            # available capabilities to retained evidence, without paying for tool choice.
            decision = ResearchDecision(
                action="finish",
                skill="synthesis",
                summary="One retained-evidence correction of the independent objections.",
                specializations=context.selected_specializations,
            )
        else:
            decision = await agent.decide(
                context,
                operation_ref=action_ref + ":decide",
                inspection_denials=candidate_denials(
                    context.candidates,
                    denials,
                    inspection_policy_key,
                    rechecked_urls,
                    host_denials=host_denials,
                )
                if denial_guard
                else None,
                inspection_find=inspection_find,
                inspection_host_denials=host_denials,
            )
        find = decision_find(decision) if inspection_find else None
        inspect_request: InspectRequest | None = None
        denied_match = None
        recheck = False
        url_key = request_key = ""
        host_key: str | None = None
        if decision.action == "inspect":
            inspect_request = InspectRequest.model_validate(
                {
                    "url": decision.url,
                    "offset": decision.offset,
                    "max_characters": 6000,
                    "section": decision.section,
                    "pdf_version": "v0.1"
                    if optional_versions.get("pdf-inspection") == "v0.1"
                    else None,
                    "extraction_version": "v0.2"
                    if optional_versions.get("html-inspection") == "v0.2"
                    else None,
                    "feedback_version": context.inspection_feedback_version,
                }
            )
            if find is not None:
                # The phrase is part of request identity for denials and feedback.
                inspect_request = ScopedInspectRequest.model_validate(
                    {
                        **inspect_request.model_dump(mode="json"),
                        "denial_scope_version": DENIAL_GUARD_VERSION,
                        "find_version": INSPECTION_FIND_VERSION,
                        "find": find,
                    }
                )
            if denial_guard:
                url_key = fingerprint(inspection_url(inspect_request.url))
                request_key = fingerprint(inspection_parameters(inspect_request))
                if host_denials:
                    host_key = fingerprint(url_host(inspect_request.url))
                matches = [
                    denial
                    for denial in denials
                    if denial.matches(url_key, request_key, inspection_policy_key, host_key)
                ]
                if matches:
                    denied_match = next(
                        (denial for denial in reversed(matches) if denial.scope), matches[-1]
                    )
                    recheck = (
                        isinstance(decision, GuardedResearchDecision)
                        and decision.recheck_denial == "ROBOTS_UNAVAILABLE"
                        and denied_match.scope == "ROBOTS_UNAVAILABLE"
                        and denied_match.request_key == request_key
                        and url_key not in rechecked_urls
                    )
        declined_inspection = denied_match is not None and not recheck
        query_refusal = optional_versions.get(QUERY_REFUSAL) == QUERY_REFUSAL_VERSION
        # Decided before any retention, so refused text never enters action keys.
        refused_query = (
            query_refusal
            and decision.action in {"search", "search_parallel"}
            and private_discovery_arguments(
                discovery_requests(decision, context.discovery_capabilities, action_ref),
                record.principal,
            )
        )
        action_keys = (
            [
                "search:" + " ".join(choice.query.casefold().split())
                for choice in decision.discovery_choices
            ]
            if decision.action == "search_parallel"
            else ["search:" + " ".join((decision.query or "").casefold().split())]
            if decision.action == "search"
            else [
                f"inspect:{decision.url}:{decision.offset}:{decision.section}"
                + (f":find:{' '.join(find.casefold().split())}" if find is not None else "")
            ]
            if decision.action == "inspect" and not declined_inspection
            else []
        )
        if refused_query:
            action_keys = []
        if gap_original is not None and optional_versions.get("research-evidence-gap-recovery") in {
            "v0.2",
            "v0.3",
        }:
            closure_reason = None
            if working.get("gap_recovery_declined"):
                closure_reason = "ADMISSION_REFUSED"
            elif decision.action == "finish":
                closure_reason = "ACTION_ALLOWANCE_EXHAUSTED" if remaining == 0 else "MODEL_STOP"
            elif decision.action not in {"search", "search_parallel", "inspect"}:
                closure_reason = "UNSUPPORTED_ACTION"
            else:
                refs = getattr(decision, "requirement_refs", ())
                allowed = {ref for ref in context.gap_requirement_refs or () if ref}
                if not refs or len(set(refs)) != len(refs) or not set(refs) <= allowed:
                    closure_reason = "INVALID_REQUIREMENT_REFERENCE"
                elif len(set(action_keys)) != len(action_keys) or any(
                    key in working.get("investigation_action_keys", []) for key in action_keys
                ):
                    closure_reason = "DUPLICATE_ACTION"
                elif len(action_keys) > remaining:
                    closure_reason = "ACTION_ALLOWANCE_EXHAUSTED"
                elif review_acquisition and decision.action == "inspect":
                    if decision.url not in {c.url for c in context.candidates}:
                        closure_reason = "UNRETAINED_CANDIDATE"
                    elif acquisition_permission is None or not await acquisition_permission(
                        str(decision.url)
                    ):
                        closure_reason = "SOURCE_PERMISSION_UNAVAILABLE"
            if closure_reason is not None:
                closure = GapRecoveryClosure.model_validate(
                    {
                        "reason": closure_reason,
                        "unused_actions": remaining,
                        "tool_actions": int(working.get("gap_recovery_actions", 0)),
                    }
                )
                working["gap_recovery_closure"] = closure.model_dump(mode="json")
                context = context.model_copy(update={"gap_recovery_closure": closure})
                if (
                    not closure.tool_actions
                    and not working.get("gap_recovery_declined")
                    and not review_acquisition
                ):
                    # No rollback of acquisition or attempted fresh judgment, including
                    # a receipt whose paid outcome is ambiguous after an interruption.
                    actual = await self.sessions.observations(principal, run_ref)
                    if {o.observation_ref for o in actual} != set(
                        working["gap_recovery_observation_refs"]
                    ):
                        raise fail(ErrorCategory.INVALID_OPERATION, "GAP_BASELINE_EVIDENCE_CHANGED")
                    lookup = getattr(self.operations, "operation", None)
                    if lookup is not None:
                        for suffix in (
                            ":propose",
                            ":propose:reference-repair:1",
                            ":review",
                            ":review:audit-repair:1",
                        ):
                            if (
                                await lookup(
                                    principal, record.snapshot.agent_run_id, action_ref + suffix
                                )
                                is not None
                            ):
                                raise fail(
                                    ErrorCategory.INVALID_OPERATION, "GAP_BASELINE_JUDGMENT_EXISTS"
                                )
                    working["gap_recovery_declined"] = closure_reason
                decision = ResearchDecision(
                    action="finish",
                    skill="synthesis",
                    summary=f"Targeted recovery closed: {closure_reason}; "
                    f"{remaining} unused action(s). "
                    "Retain supported evidence and disclose remaining gaps.",
                    specializations=context.selected_specializations,
                )
                action_keys = []
        elif gap_original is not None and decision.action != "finish":
            allowed_gaps = set(material_gaps(gap_original.review))
            if (
                decision.action not in {"search", "search_parallel", "inspect"}
                or not decision.gaps
                or not set(decision.gaps) <= allowed_gaps
                or len(action_keys) > remaining
                or len(set(action_keys)) != len(action_keys)
                or any(key in working.get("investigation_action_keys", []) for key in action_keys)
            ):
                decision = ResearchDecision(
                    action="finish",
                    skill="synthesis",
                    summary="Targeted recovery cannot admit this repeated or out-of-scope action; "
                    "retain supported evidence and disclose remaining gaps.",
                    specializations=context.selected_specializations,
                )
                action_keys = []
        if correction_feedback is not None and decision.action != "finish":
            raise fail(ErrorCategory.INVALID_OPERATION, "CORRECTION_TOOL_DISPATCH_DENIED")
        if review_acquisition and sequence is not None:
            sequence.finish_acquisition_decision(len(action_keys), generated=remaining > 0)
            if decision.action == "finish":
                sequence.finish_acquisition()
        if specialization is not None:
            binding = next(
                (
                    b
                    for b in specialization.bindings
                    if b.task_scope == "investigation" and not b.evaluator
                ),
                None,
            )
            if binding is not None:
                context = context.model_copy(
                    update={
                        "specialization_catalog": binding.catalog,
                        "selected_specializations": binding.references,
                    }
                )
        selected = tuple(
            dict.fromkeys((*context.selected_specializations, *decision.specializations))
        )
        if context.specialization_catalog is not None:
            (specialization.catalog if specialization else self.specialization_catalog).revalidate(
                context.specialization_catalog, selected
            )
            # Expertise was selected and loaded before this substantive decision.
            # Retain exact instruction attribution before authorized tool dispatch.
            if "specialization_catalog" in working:
                working["selected_specializations"] = [
                    ref.model_dump(mode="json") for ref in selected
                ]
            context = context.model_copy(update={"selected_specializations": selected})
        await context_check()
        await self.sessions.event(
            principal,
            run_ref,
            ResearchEvent(
                event_ref=action_ref
                + (
                    ":baseline-retained"
                    if working.get("gap_recovery_declined")
                    else ":correction-started"
                    if correction_feedback is not None
                    else ":decision"
                ),
                actor="researcher",
                kind="research.gap-recovery.baseline-retained"
                if working.get("gap_recovery_declined")
                else "research.correction.started"
                if correction_feedback is not None
                else "research.decision",
                summary=timeline_summary(decision.summary),
                occurred_at=utc_now(),
                data=timeline_data(
                    {
                        "action": decision.action,
                        "skill": decision.skill,
                        "specializations": [ref.model_dump(mode="json") for ref in selected],
                        "gaps": list(decision.gaps),
                        **(
                            {
                                "requirement_refs": list(getattr(decision, "requirement_refs", ())),
                                "recovery_status": working.get("gap_recovery_closure", {}).get(
                                    "reason", "ACTION_ADMITTED"
                                ),
                            }
                            if gap_original
                            and optional_versions.get("research-evidence-gap-recovery")
                            in {"v0.2", "v0.3"}
                            else {}
                        ),
                    }
                ),
            ),
        )
        state: dict[str, Any] = dict(working)
        if optional_versions.get("research-evidence-gap-recovery") in {"v0.1", "v0.2", "v0.3"}:
            state["investigation_action_keys"] = list(
                dict.fromkeys(
                    [
                        *working.get("investigation_action_keys", []),
                        *action_keys,
                    ]
                )
            )
        if gap_original is not None:
            state["gap_recovery_actions"] = int(working.get("gap_recovery_actions", 0)) + len(
                action_keys
            )
        state["iteration"] = int(state["iteration"]) + 1
        if denial_guard:
            state.pop("inspection_previous_decline", None)
        if query_refusal:
            state.pop("search_previous_refusal", None)
        next_history = list(history)
        if isinstance(decision, DirectoryResearchDecision):
            state["curated_source_selection"] = list(decision.curated_source_ids)
            state["curated_source_selection_fingerprint"] = fingerprint(
                list(decision.curated_source_ids)
            )
            context = context.model_copy(
                update={"curated_source_selection": decision.curated_source_ids}
            )
            assert directory is not None
            await self.sessions.event(
                principal,
                run_ref,
                ResearchEvent(
                    event_ref=action_ref + ":directory-guidance",
                    actor="researcher",
                    kind="curated-directory.guidance",
                    summary="Advisory suggestions selected; no evidence acquired by selection.",
                    occurred_at=utc_now(),
                    data=timeline_data(
                        {
                            "guidance_exposed": True,
                            "selected_count": len(decision.curated_source_ids),
                            "selected": [
                                {
                                    "source_id": s.source_id,
                                    "metadata_version": s.metadata_version,
                                    "content_sha256": s.digest,
                                    "origin_group": s.origin_group,
                                }
                                for s in directory.sources
                                if s.source_id in decision.curated_source_ids
                            ],
                            "gaps": list(decision.gaps),
                            "gap_search_available": context.directory_gap_search_available,
                            "directory_gap_target": decision.directory_gap_target,
                            "evidence_acquired": False,
                        }
                    ),
                ),
            )
            if decision.directory_gap_target:
                if state.get("directory_gap_search_used", False):
                    reason = (
                        "Directory-assisted gap search already used; "
                        "ordinary exploration remains available."
                    )
                    await self.sessions.event(
                        principal,
                        run_ref,
                        ResearchEvent(
                            event_ref=action_ref + ":directory-gap-limited",
                            actor="runtime",
                            kind="curated-directory.gap-search-limited",
                            summary=reason,
                            occurred_at=utc_now(),
                            data={"dispatched": False},
                        ),
                    )
                    next_history.append(
                        ResearchHistoryItem(
                            action_ref=action_ref,
                            action="error",
                            summary=reason,
                        )
                    )
                    state["history"] = [h.model_dump(mode="json") for h in next_history[-40:]]
                    return StepResult(working_state=state)
                state["directory_gap_search_used"] = True
        if decision.action == "retrieve_knowledge":
            if self.world_knowledge is None or decision.knowledge_query is None:
                raise ValueError("world capability unavailable")
            await context_check()
            provider = WorldResearchTool(self.world_knowledge, principal, run_ref)
            response = await RuntimeTool(
                provider=provider,
                repository=operations,
                authorization=self.authorization,
                gate=gate,
                principal=principal,
                agent_run_id=record.snapshot.agent_run_id,
                versions=record.snapshot.versions,
                policy=ToolPolicy(max_cost_usd=0, timeout_seconds=30),
                telemetry=self.telemetry,
                revalidate=provider.revalidate,
            ).execute(
                ToolRequest(
                    operation_ref=tool_operation_ref(action_ref, "research.retrieve_knowledge"),
                    tool_name="research.retrieve_knowledge",
                    tool_version=WORLD_RETRIEVAL_VERSION,
                    information_boundary="OWNER",
                    arguments=decision.knowledge_query.model_dump(mode="json"),
                )
            )
            values = response.content["revisions"]
            if not isinstance(values, list):
                raise ValueError("world receipt invalid")
            try:
                consulted = merge_world_context(
                    context.world_context, tuple(WorldRevision.model_validate(x) for x in values)
                )
            except ValueError:
                raise fail(
                    ErrorCategory.RESOURCE_LIMIT_REACHED, "WORLD_CONTEXT_BOUND_OR_CHANGED"
                ) from None
            state["world_context"] = [item.model_dump(mode="json") for item in consulted]
            next_history.append(
                ResearchHistoryItem(
                    action_ref=action_ref,
                    action="retrieve_knowledge",
                    specializations=context.selected_specializations,
                    summary=decision.summary,
                )
            )
            state["history"] = [x.model_dump(mode="json") for x in next_history[-40:]]
            await self.sessions.event(
                principal,
                run_ref,
                ResearchEvent(
                    event_ref=action_ref + ":knowledge",
                    actor="knowledge",
                    kind="knowledge.retrieved",
                    summary="Retrieved authorized prior understanding for investigation.",
                    occurred_at=utc_now(),
                    data={"revision_count": len(values)},
                ),
            )
            return StepResult(working_state=state)
        if refused_query:
            # Nothing is sent. The refused text never enters history or events.
            finish_refusal = remaining <= 1 or working.get("search_previous_refusal") is True
            await self.sessions.event(
                principal,
                run_ref,
                ResearchEvent(
                    event_ref=action_ref + ":query-refusal",
                    actor="runtime",
                    kind="research.search.declined",
                    summary="Search declined before dispatch; the query was not sent.",
                    occurred_at=utc_now(),
                    data={
                        "version": QUERY_REFUSAL_VERSION,
                        "code": QUERY_REFUSAL_CODE,
                        "finishes_investigation": finish_refusal,
                    },
                ),
            )
            next_history.append(
                ResearchHistoryItem(
                    action_ref=action_ref + ":query-refusal",
                    action="search",
                    summary=QUERY_REFUSED_SUMMARY,
                    specializations=context.selected_specializations,
                )
            )
            if not finish_refusal:
                state["search_previous_refusal"] = True
                state["history"] = [item.model_dump(mode="json") for item in next_history[-40:]]
                return StepResult(working_state=state)
            decision = ResearchDecision(
                action="finish",
                skill="synthesis",
                summary="Investigation closed after a declined search; disclose remaining gaps.",
                specializations=context.selected_specializations,
            )
        if decision.action in {"search", "search_parallel"}:
            return await self._discover(
                record,
                context,
                decision,
                state,
                action_ref,
                operations,
                gate,
                context_check,
                html_selection=optional_versions.get("html-inspection") == "v0.2",
            )
        if denied_match is not None:
            reason = (
                "Bounded recheck of an unavailable robots policy."
                if recheck
                else "Inspection declined before dispatch because the prior denial still applies."
            )
            finish_decline = declined_inspection and (
                remaining <= 1 or working.get("inspection_previous_decline") is True
            )
            await self.sessions.event(
                principal,
                run_ref,
                ResearchEvent(
                    event_ref=action_ref + ":inspection-guard",
                    actor="runtime",
                    kind=(
                        "research.inspection.recheck" if recheck else "research.inspection.declined"
                    ),
                    summary=reason,
                    occurred_at=utc_now(),
                    data={
                        "version": DENIAL_GUARD_VERSION,
                        "prior_action_ref": denied_match.action_ref,
                        "scope": denied_match.scope or "EXACT_REQUEST",
                        "same_request": denied_match.request_key == request_key,
                        "finishes_investigation": finish_decline,
                        **({"host_wide": denied_match.url_key != url_key} if host_denials else {}),
                    },
                ),
            )
            if declined_inspection:
                next_history.append(
                    ResearchHistoryItem(
                        action_ref=action_ref + ":inspection-guard",
                        action="inspect",
                        summary=reason,
                        specializations=context.selected_specializations,
                    )
                )
                if not finish_decline:
                    state["inspection_previous_decline"] = True
                    state["history"] = [item.model_dump(mode="json") for item in next_history[-40:]]
                    return StepResult(working_state=state)
                decision = ResearchDecision(
                    action="finish",
                    skill="synthesis",
                    summary=(
                        "Investigation closed after a declined inspection; disclose remaining gaps."
                    ),
                    specializations=context.selected_specializations,
                )
        if decision.action == "inspect":
            assert inspect_request is not None
            await context_check()
            curated = directory.for_url(str(decision.url)) if directory else None
            if curated is None and directory is not None:
                candidate = next((c for c in context.candidates if c.url == decision.url), None)
                if candidate is not None and candidate.curated_source_id:
                    curated = next(
                        (
                            s
                            for s in directory.sources
                            if s.source_id == candidate.curated_source_id
                        ),
                        None,
                    )
                    if curated is None:
                        raise fail(
                            ErrorCategory.AUTHORIZATION_DENIED, "CURATED_SOURCE_LINEAGE_INVALID"
                        )
            condition = (
                await self._directory_condition(curated, principal, run_ref, action_ref)
                if curated
                else "AVAILABLE"
            )
            if curated is not None and condition not in {
                "AVAILABLE",
                "UPDATED_METADATA",
                "LOOKUP_FAILED",
            }:
                reason = "Curated source condition: " + condition + "; replan investigation."
                await self.sessions.event(
                    principal,
                    run_ref,
                    ResearchEvent(
                        event_ref=action_ref + ":curated-source",
                        actor="runtime",
                        kind="curated-source.blocked",
                        summary=reason,
                        occurred_at=utc_now(),
                        data={**curated.attribution(), "condition": condition},
                    ),
                )
                next_history.append(
                    ResearchHistoryItem(
                        action_ref=action_ref,
                        action="inspect",
                        summary=reason,
                        tool_status=SourceToolStatus.DENIED,
                        curated_source_attribution=curated.attribution(),
                    )
                )
                state["history"] = [item.model_dump(mode="json") for item in next_history[-40:]]
                return StepResult(working_state=state)

            async def check_curated_source() -> None:
                if review_acquisition and (
                    acquisition_permission is None
                    or not await acquisition_permission(str(decision.url))
                ):
                    raise fail(
                        ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_ACQUISITION_SOURCE_DENIED"
                    )
                if curated is not None:
                    current_condition = await self._directory_condition(
                        curated, principal, run_ref, action_ref
                    )
                    if current_condition not in {"AVAILABLE", "UPDATED_METADATA", "LOOKUP_FAILED"}:
                        await self.sessions.event(
                            principal,
                            run_ref,
                            ResearchEvent(
                                event_ref=action_ref + ":curated-source-revoked",
                                actor="runtime",
                                kind="curated-source.blocked",
                                summary="Selected curated source became " + current_condition,
                                occurred_at=utc_now(),
                                data={**curated.attribution(), "condition": current_condition},
                            ),
                        )
                        raise fail(
                            ErrorCategory.AUTHORIZATION_DENIED, "CURATED_SOURCE_NO_LONGER_AVAILABLE"
                        )

            async def revalidate_inspection(request: ToolRequest, response: ToolResponse) -> None:
                await self.tools.revalidate(request, response)
                await check_curated_source()

            name = "research.inspect"
            arguments = inspect_request.model_dump(mode="json")
            if denial_guard:
                arguments = ScopedInspectRequest.model_validate(
                    {
                        **arguments,
                        "denial_scope_version": DENIAL_GUARD_VERSION,
                        # Tool-only argument; the agent's input schema is unchanged.
                        "challenge_version": ACCESS_CHALLENGE_VERSION
                        if optional_versions.get(ACCESS_CHALLENGE) == ACCESS_CHALLENGE_VERSION
                        else None,
                        "host_denial_version": INSPECTION_HOST_DENIALS_VERSION
                        if host_denials
                        else None,
                    }
                ).model_dump(mode="json")
            request = ToolRequest(
                operation_ref=tool_operation_ref(action_ref, name),
                tool_name=name,
                tool_version="v0.1",
                arguments=arguments,
            )
            operation_ref = request.operation_ref
            tool = RuntimeTool(
                provider=self.tools,
                repository=operations,
                authorization=self.authorization,
                gate=InspectionGate(gate, check_curated_source),
                principal=principal,
                agent_run_id=record.snapshot.agent_run_id,
                versions=record.snapshot.versions,
                policy=self.tools.policy(name),
                telemetry=self.telemetry,
                revalidate=revalidate_inspection,
            )
            response = await tool.execute(request)
            await context_check()
            await gate.check()
            data: dict[str, Any] = {
                **({"curated_source_attribution": curated.attribution()} if curated else {}),
                "operation_ref": operation_ref,
                "tool": name,
                "cost_usd": response.cost_usd,
                "discovery_capability_ref": next(
                    (
                        c.capability_ref
                        for c in context.discovery_capabilities
                        if c.tool_name == name
                    ),
                    None,
                ),
                "registry_options": decision.registry_options.model_dump(mode="json")
                if decision.registry_options
                else None,
            }
            observed_refs: tuple[str, ...] = ()
            result: SearchResult | InspectionResult
            result_inspection = InspectionResult.model_validate(response.content)
            result = result_inspection
            if denial_guard:
                if result.status == SourceToolStatus.DENIED:
                    denials += (
                        InspectionDenial(
                            action_ref=action_ref,
                            url_key=url_key,
                            request_key=request_key,
                            policy_key=inspection_policy_key,
                            scope=result.denial_scope,
                            host_key=fingerprint(result.denied_host)
                            if host_denials and result.denied_host
                            else None,
                        ),
                    )
                elif result.status == SourceToolStatus.OK and result.observation:
                    denials = tuple(
                        denial
                        for denial in denials
                        if not denial.matches(url_key, request_key, inspection_policy_key, host_key)
                    )
                state["inspection_denials"] = [denial.model_dump(mode="json") for denial in denials]
                if recheck:
                    state["inspection_rechecked_urls"] = sorted(rechecked_urls | {url_key})
            if result.status == SourceToolStatus.OK and result_inspection.observation:
                observation = result_inspection.observation
                if (
                    result_inspection.retention_until is None
                    or result_inspection.rights_ref is None
                ):
                    raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_SOURCE_PERMIT_MISSING")
                permit = SourcePermit(
                    snapshot=result_inspection.snapshot,
                    pdf=result_inspection.pdf,
                    extraction_version=result_inspection.extraction_version,
                    observation_ref=observation.observation_ref,
                    rights_ref=result_inspection.rights_ref,
                    expires_at=min(
                        result_inspection.retention_until,
                        (await self.sessions.live_record(principal, run_ref)).expires_at,
                    )
                    if launch.focused_scope
                    or result_inspection.snapshot is not None
                    or any(
                        p.basis == "ADMIN_PUBLIC" for p in result_inspection.operation_permissions
                    )
                    else result_inspection.retention_until,
                    display_excerpt=result_inspection.display_excerpt,
                    operation_permissions=result_inspection.operation_permissions,
                    offset=result_inspection.text_offset or 0,
                    source_type=result_inspection.source_type or "text",
                    truncated=result_inspection.truncated,
                    attribution_notice=result_inspection.attribution_notice,
                    license_url=result_inspection.license_url,
                    source_mapping_url=result_inspection.source_mapping_url,
                    acquisition_origin=result_inspection.acquisition_origin,
                    source_lineage=tuple(str(url) for url in result_inspection.source_lineage),
                    lineage_rights_refs=result_inspection.lineage_rights_refs,
                )
                await self.sessions.store_source(principal, run_ref, observation, permit)
                observed_refs = (observation.observation_ref,)
                state["observation_refs"] = list(
                    dict.fromkeys([*allowed_refs, observation.observation_ref])
                )
                windows = {item.observation_ref: item for item in raw_windows}
                windows[observation.observation_ref] = ResearchInspectionWindow(
                    pdf=permit.pdf,
                    extraction_version=permit.extraction_version,
                    observation_ref=observation.observation_ref,
                    offset=permit.offset,
                    total_characters=result_inspection.total_characters
                    or len(observation.excerpt or ""),
                    sections=result_inspection.sections,
                    source_type=permit.source_type,
                    truncated=permit.truncated,
                    # Stripping excerpt-edge whitespace can shorten this length.
                    # Continuing here may overlap, but cannot skip unseen text.
                    continuation_offset=min(
                        result_inspection.total_characters or len(observation.excerpt or ""),
                        permit.offset + len(observation.excerpt or ""),
                    )
                    if (
                        permit.offset + len(observation.excerpt or "")
                        < result_inspection.total_characters
                        if permit.pdf and result_inspection.total_characters is not None
                        else permit.truncated
                    )
                    else None,
                )
                state["inspection_windows"] = [
                    item.model_dump(mode="json") for item in windows.values()
                ]
                data.update(
                    {
                        "observation_ref": observation.observation_ref,
                        "source_url": str(observation.source_url),
                        "offset": permit.offset,
                        "source_type": permit.source_type,
                        "rights_ref": permit.rights_ref,
                        "truncated": permit.truncated,
                        "sections": list(result_inspection.sections),
                        "license_url": str(permit.license_url) if permit.license_url else None,
                        "acquisition_origin": permit.acquisition_origin,
                    }
                )
                candidates = {str(item.url): item for item in context.candidates}
                for locator in result_inspection.nav_candidates:
                    candidate = ResearchCandidate(
                        navigation_locator=True
                        if optional_versions.get("html-inspection") == "v0.2"
                        else None,
                        curated_source_id=curated.source_id if curated else None,
                        url=locator.url,
                        title=locator.label,
                        eligibility="ELIGIBLE",
                        reason="Independent original-page navigation locator; not evidence.",
                    )
                    if optional_versions.get("html-inspection") == "v0.2":
                        candidates.setdefault(str(locator.url), candidate)
                    else:
                        candidates[str(locator.url)] = candidate
                state["candidates"] = [
                    item.model_dump(mode="json")
                    for item in bounded_candidates(
                        list(candidates.values()),
                        html_selection=optional_versions.get("html-inspection") == "v0.2",
                    )
                ]
                data["nav_candidates"] = [
                    locator.model_dump(mode="json") for locator in result_inspection.nav_candidates
                ]
            data["status"] = result.status
            data["reason"] = result.reason
            if inspection_retry:
                # Only a dispatched read reaches here; curated blocks return earlier.
                record_inspection_outcome(state, result.status, result.failure_category)
            if denial_guard and result.denial_scope is not None:
                data["denial_scope"] = result.denial_scope
            if curated is not None:
                data["directory_use"] = "INSPECTION_ATTEMPT"
                data["suggestion_selected"] = curated.source_id in state.get(
                    "curated_source_selection", []
                )
                data["evidence_acquired"] = bool(observed_refs)
            await self.sessions.event(
                principal,
                run_ref,
                ResearchEvent(
                    event_ref=action_ref + ":tool",
                    actor="tool",
                    kind=name,
                    summary=result.reason,
                    occurred_at=utc_now(),
                    data=timeline_data(data),
                ),
            )
            inspection_key, attempt = None, None
            if context.inspection_feedback_version and result.status != SourceToolStatus.OK:
                inspection_key, attempt = inspection_feedback(
                    inspect_request,
                    result_inspection,
                    history,
                    operation_ref,
                )
            next_history.append(
                ResearchHistoryItem(
                    action_ref=action_ref,
                    action=decision.action,
                    specializations=context.selected_specializations,
                    summary=timeline_summary(decision.summary) + " Tool outcome: " + result.reason,
                    request_fingerprint=inspection_key,
                    inspection=attempt,
                    tool_status=result.status,
                    curated_source_attribution=curated.attribution() if curated else None,
                    discovery_capability_ref=data["discovery_capability_ref"],
                    discovery_query=None,
                    registry_options=decision.registry_options,
                    observation_refs=observed_refs,
                )
            )
            state["history"] = [item.model_dump(mode="json") for item in next_history[-40:]]
            return StepResult(working_state=state)
        next_history.append(
            ResearchHistoryItem(
                action_ref=action_ref,
                action="finish",
                summary=decision.summary,
                specializations=context.selected_specializations,
            )
        )
        context = context.model_copy(
            update={
                "history": project_history(tuple(next_history[-40:]), metadata)
                if any(h.inspection for h in next_history)
                else tuple(next_history[-40:])
            }
        )
        if optional_versions.get("brief-selected-writing") == "v0.2":
            proposed_permits = await self.sessions.permits(principal, run_ref)
            quote_authority = getattr(self.tools, "quotation_exception_refs", None)
            eligible = await quote_authority(proposed_permits) if quote_authority else frozenset()
            context = QuotationResearchInput.model_validate(
                {
                    **context.model_dump(mode="python"),
                    "quotation_sources": {
                        permit.observation_ref: (
                            "DISPLAY_GRANT"
                            if permit.display_excerpt
                            else "EXCEPTION_REVIEW_REQUIRED"
                        )
                        for permit in proposed_permits
                        if permit.display_excerpt or permit.observation_ref in eligible
                    },
                }
            )
        if review_acquisition and not qualified_baseline:
            if {o.observation_ref for o in sources} == set(
                working["gap_recovery_observation_refs"]
            ):
                state["review_acquisition_closed"] = "NO_NEW_EVIDENCE"
                state["history"] = [item.model_dump(mode="json") for item in next_history[-40:]]
                return await self._research_step(record.model_copy(update={"working_state": state}))
        proposal = (
            gap_original.proposal
            if working.get("gap_recovery_declined") and gap_original is not None
            else await agent.propose(context, operation_ref=action_ref + ":propose")
        )
        if sequence is not None:
            sequence.finish_synthesis()
        # An exhausted investigation can first consume expertise during synthesis.
        if specialization is not None:
            binding = next(
                (
                    b
                    for b in specialization.bindings
                    if b.task_scope == "investigation" and not b.evaluator
                ),
                None,
            )
            if binding is not None:
                selected = binding.references
                context = context.model_copy(
                    update={
                        "specialization_catalog": binding.catalog,
                        "selected_specializations": selected,
                    }
                )
                if "specialization_catalog" in working:
                    working["selected_specializations"] = [
                        r.model_dump(mode="json") for r in selected
                    ]
        expected_investigation = research_investigation_binding(context)[1]
        if context.specialization_catalog is not None or specialization is not None:
            await self.sessions.event(
                principal,
                run_ref,
                ResearchEvent(
                    event_ref=action_ref + ":review:context",
                    actor="application",
                    kind="research.review-context",
                    summary="Exact skill context admitted for independent review.",
                    occurred_at=utc_now(),
                    data={
                        "investigation_fingerprint": expected_investigation,
                        "catalog_fingerprint": fingerprint(
                            context.specialization_catalog.model_dump(mode="json")
                        )
                        if context.specialization_catalog is not None
                        else None,
                        "selected": [ref.model_dump(mode="json") for ref in selected],
                        **(
                            {
                                "empty_catalog": context.specialization_catalog.model_dump(
                                    mode="json"
                                )
                            }
                            if context.specialization_catalog is not None
                            and not context.specialization_catalog.definitions
                            else {}
                        ),
                        **(
                            {"selection_operation_ref": binding.selection_operation_ref}
                            if specialization is not None and binding is not None
                            else {}
                        ),
                    },
                ),
            )
        if getattr(agent, "briefing_alignments", None):
            await self.sessions.event(
                principal,
                run_ref,
                ResearchEvent(
                    event_ref=action_ref + ":review:briefing-alignment",
                    actor="application",
                    kind="research.briefing-alignment",
                    summary="Briefing findings aligned to the outcome findings before review.",
                    occurred_at=utc_now(),
                    data={"version": "v0.1", **agent.briefing_alignments},
                ),
            )
        if agent.quote_reconciliations:
            await self.sessions.event(
                principal,
                run_ref,
                ResearchEvent(
                    event_ref=action_ref + ":review:quote-reconciliation",
                    actor="application",
                    kind="research.quote-reconciliation",
                    summary="Exact source-span reconciliation recorded for independent review.",
                    occurred_at=utc_now(),
                    data={
                        "version": "v0.1",
                        "fingerprint": fingerprint(agent.quote_reconciliations),
                    },
                ),
            )
        if agent.evidence_isolation_context:
            await self.sessions.event(
                principal,
                run_ref,
                ResearchEvent(
                    event_ref=action_ref + ":review:evidence-isolation",
                    actor="application",
                    kind="research.evidence-isolation",
                    summary="Evidence isolation recorded for independent review.",
                    occurred_at=utc_now(),
                    data={
                        "version": "v0.1",
                        "fingerprint": fingerprint(agent.evidence_isolation_context),
                    },
                ),
            )
        review_event = await self.sessions.event(
            principal,
            run_ref,
            ResearchEvent(
                event_ref=action_ref + ":review-started",
                actor="evaluator",
                kind="evaluation.retained.context"
                if working.get("gap_recovery_declined")
                else "evaluation.started",
                summary="Retain prior independent review; no evaluator dispatch."
                if working.get("gap_recovery_declined")
                else "Independent source-to-claim and accepted-need assessment.",
                occurred_at=utc_now(),
                data={"proposal_ref": proposal.outcome.outcome_ref},
            ),
        )
        review = (
            gap_original.review
            if working.get("gap_recovery_declined") and gap_original
            else await ResearchReviewer(
                quotation_delivery=optional_versions.get("brief-selected-writing") == "v0.2",
                checkpoint_references=optional_versions.get("research-checkpoint-references")
                == "v0.1",
                audit_repair=optional_versions.get("research-review-audit-repair") == "v0.1",
                model=model,
                quote_layout=optional_versions.get("supporting-quote-whitespace") == "v0.2",
                repair_categories=bounded_correction,
                specialization=specialization,
                max_output_tokens=min(5000, record.limits.max_output_tokens),
                sufficiency_review=optional_versions.get("evidence-sufficiency")
                == SUFFICIENCY_VERSION,
            ).review(
                intent,
                proposal,
                sources,
                quote_reconciliations=tuple(agent.quote_reconciliations),
                evidence_isolation_context=agent.evidence_isolation_context,
                advisory=context.advisory,
                focused_scope=launch.focused_scope,
                operation_ref=action_ref + ":review",
                assessed_at=review_event.occurred_at,
                history=context.history,
                investigation=context,
                historical_context=context.historical_context,
                original_dialogue=context.original_dialogue,
                qualification_provenance_version="v0.3"
                if optional_versions.get("attention-qualifications") == "v0.9"
                else "v0.2"
                if optional_versions.get("attention-qualifications") == "v0.8"
                else "v0.1",
                qualification_provenance=optional_versions.get("attention-qualifications")
                in {"v0.1", "v0.2", "v0.3", "v0.4", "v0.5", "v0.6", "v0.7", "v0.8", "v0.9"},
                attention_selection_available=(
                    optional_versions.get("attention-research-boundary") == "v0.1"
                ),
                dialogue_status=context.dialogue_status,
                dialogue_limitations=context.dialogue_limitations,
                world_knowledge_available=context.world_knowledge_available,
                continuity_review=optional_versions.get("world-review") in {"v0.5", "v0.6", "v0.7"},
                continuity_review_version=(
                    "v0.7"
                    if optional_versions.get("world-review") == "v0.7"
                    else "v0.6"
                    if optional_versions.get("world-review") == "v0.6"
                    else "v0.5"
                ),
            )
        )
        if (
            review.sufficiency_version
            and not working.get("gap_recovery_declined")
            and review.investigation_fingerprint != expected_investigation
        ):
            raise fail(ErrorCategory.INVALID_OPERATION, "RESEARCH_REVIEW_CONTEXT_MISMATCH")
        await self.sessions.event(
            principal,
            run_ref,
            ResearchEvent(
                event_ref=action_ref + ":review-result",
                actor="evaluator",
                kind="evaluation.retained"
                if working.get("gap_recovery_declined")
                else "evaluation.completed",
                summary=timeline_summary(review.summary),
                occurred_at=utc_now(),
                data={
                    **timeline_data(
                        {
                            "verdict": review.verdict,
                            "disposition": review.publication_disposition,
                            "issues": [issue.model_dump(mode="json") for issue in review.issues],
                            **(
                                {"coverage": review.sufficiency.model_dump(mode="json")}
                                if review.sufficiency is not None
                                and context.curated_sources is not None
                                else {}
                            ),
                        }
                    ),
                    "verdict": review.verdict,
                    "disposition": review.publication_disposition,
                },
            ),
        )
        correction_review_pending = False
        if (
            remedy_enabled
            and retained_remedy is None
            and correction_feedback is None
            and (
                review.publication_disposition == "WITHHELD"
                or (
                    qualified_gap_enabled
                    and review.publication_disposition == "QUALIFIED"
                    and material_gaps(review)
                    and not state.get("gap_recovery_used")
                )
            )
        ):
            original = ResearchCompletion(
                proposal=proposal,
                review=review,
                disposition=review.publication_disposition,
            )
            remedy = classify_review_remedy(
                original,
                sources,
                revisions=int(state["review_attempts"]),
                gap_used=bool(state.get("gap_recovery_used")),
                focused=launch.focused_scope is not None,
                qualified_gap=qualified_gap_enabled,
            )
            latest = record
            get_current = getattr(self.operations, "get", None)
            if get_current is not None:
                latest = await get_current(principal, record.snapshot.agent_run_id)
            checkpoint = remedy_checkpoint(
                remedy,
                original,
                sources,
                revisions=int(state["review_attempts"]),
                gap_used=bool(state.get("gap_recovery_used")),
                focused=launch.focused_scope is not None,
                model_calls=latest.snapshot.usage.model_calls,
                tool_calls=latest.snapshot.usage.tool_calls,
            )
            state["review_remedy"] = checkpoint.model_dump(mode="json")
            state["correction_original"] = original.model_dump(mode="json")
            await self.sessions.event(
                principal,
                run_ref,
                ResearchEvent(
                    event_ref=action_ref + ":remedy-classified",
                    actor="application",
                    kind="research.remedy.classified",
                    occurred_at=utc_now(),
                    summary="Independent objections classified; publication authority unchanged.",
                    data={
                        "route": remedy.route,
                        "reason": remedy.reason,
                        "original_review_ref": remedy.review_ref,
                        "requirement_refs": list(remedy.requirement_refs),
                    },
                ),
            )
            if remedy.route != "RETAINED_ONLY":
                closure_reason = str(remedy.reason)
                if remedy.route == "ACQUISITION_CANDIDATE":
                    # Reviewer text and bounded source_scopes cannot mint a lead.
                    # Cached eligibility is metadata, not current authority.
                    # A historical denial cannot replace today's URL check.
                    leads = context.candidates
                    inspect_available = getattr(self.tools, "inspection_available", None)
                    closure_reason = "NO_AUTHORIZED_LEAD"
                    if leads and inspect_available is None:
                        closure_reason = "SOURCE_PERMISSION_UNAVAILABLE"
                    elif inspect_available is not None:
                        for lead in leads:
                            if await inspect_available(str(lead.url)):
                                closure_reason = "FEASIBILITY_UNAVAILABLE"
                                break
                    if acquisition_enabled:
                        retained_admission = (
                            await acquisition_event(
                                principal, run_ref, run_ref + ":review-acquisition-admission"
                            )
                            if acquisition_event is not None
                            else None
                        )
                        if acquisition_event is None:
                            closure_reason = "FEASIBILITY_UNKNOWN"
                        action_limit = min(
                            3,
                            allocation.recovery_tool_calls if allocation is not None else 3,
                            maximum_actions - int(state["iteration"]),
                            latest.limits.max_steps - latest.snapshot.usage.steps - 1,
                            latest.limits.max_tool_calls - latest.snapshot.usage.tool_calls,
                        )
                        if retained_admission is not None:
                            if (
                                retained_admission.kind != "research.remedy.acquisition-admission"
                                or retained_admission.data.get("original_review_ref")
                                != remedy.review_ref
                                or type(retained_admission.data.get("maximum_new_tool_actions"))
                                is not int
                                or not 1 <= retained_admission.data["maximum_new_tool_actions"] <= 3
                            ):
                                raise fail(
                                    ErrorCategory.INVALID_OPERATION,
                                    "RESEARCH_REMEDY_CHECKPOINT_MISMATCH",
                                )
                            action_limit = retained_admission.data["maximum_new_tool_actions"]
                        elif closure_reason == "FEASIBILITY_UNAVAILABLE":
                            if (
                                advisory_context is not None
                                or record.limits.output_capacity_policy is None
                            ):
                                closure_reason = "FEASIBILITY_UNKNOWN"
                            elif action_limit < 1:
                                closure_reason = "FEASIBILITY_UNAFFORDABLE"
                        if retained_admission is not None or (
                            closure_reason == "FEASIBILITY_UNAVAILABLE" and action_limit > 0
                        ):
                            await self.sessions.event(
                                principal,
                                run_ref,
                                retained_admission
                                or ResearchEvent(
                                    event_ref=run_ref + ":review-acquisition-admission",
                                    actor="application",
                                    kind="research.remedy.acquisition-admission",
                                    occurred_at=utc_now(),
                                    summary="One bounded acquisition opportunity; each operation "
                                    "requires live sequence admission.",
                                    data={
                                        "original_review_ref": remedy.review_ref,
                                        "maximum_new_tool_actions": action_limit,
                                        "feasibility": "CONDITIONAL_PREDISPATCH_CHECK",
                                    },
                                ),
                            )
                            state.update(
                                review_acquisition=True,
                                review_acquisition_limit=action_limit,
                                gap_recovery_used=True,
                                gap_recovery_actions=0,
                                gap_recovery_start_iteration=state["iteration"],
                                gap_recovery_observation_refs=[o.observation_ref for o in sources],
                                correction_sequence_counters=[
                                    latest.snapshot.usage.model_calls,
                                    latest.snapshot.usage.tool_calls,
                                ],
                                history=[
                                    item.model_dump(mode="json") for item in next_history[-40:]
                                ],
                            )
                            return StepResult(working_state=state)
                state["review_remedy_closure"] = closure_reason
                if original.disposition == "QUALIFIED":
                    # No acquisition was admitted. Preserve the same-step finishing
                    # opportunity, including Composer/Fidelity, at the inclusive limit.
                    return await self._research_step(
                        record.model_copy(update={"working_state": state})
                    )
                if (
                    record.snapshot.usage.steps >= record.limits.max_steps
                    and original.disposition == "WITHHELD"
                ):
                    # Closing an inert route must not require a new Runtime step
                    # beyond the inclusive allowance of this already admitted step.
                    await context_check()
                    await self.tools.revalidate_evidence(principal, run_ref)
                    # This branch has legitimately settled propose/review receipts
                    # in the current step. Do not reject those; re-read actual
                    # accounting and fence unsettled or intervening work instead.
                    closing = (
                        await get_current(principal, record.snapshot.agent_run_id)
                        if get_current is not None
                        else latest
                    )
                    usage = closing.snapshot.usage
                    if (
                        usage.reserved_tokens
                        or usage.reserved_cost_usd
                        or usage.model_calls != checkpoint.model_calls
                        or usage.tool_calls != checkpoint.tool_calls
                        or usage.tool_calls != record.snapshot.usage.tool_calls
                    ):
                        raise fail(
                            ErrorCategory.INVALID_OPERATION, "RESEARCH_REMEDY_CLOSURE_UNSAFE"
                        )
                    await self.sessions.event(
                        principal,
                        run_ref,
                        ResearchEvent(
                            event_ref=action_ref + ":remedy-closed",
                            actor="application",
                            kind="research.remedy.closed",
                            occurred_at=utc_now(),
                            summary="Original independent veto retained; no corrective dispatch.",
                            data={
                                "route": remedy.route,
                                "reason": closure_reason,
                                "original_review_ref": remedy.review_ref,
                                "tool_actions": 0,
                            },
                        ),
                    )
                    await self.sessions.finish(principal, run_ref, intent, original)
                    return StepResult(working_state=state, result_ref="research-result:" + run_ref)
                return StepResult(working_state=state)
        if correction_feedback is not None:
            await self.sessions.event(
                principal,
                run_ref,
                ResearchEvent(
                    event_ref=action_ref + ":decision",
                    actor="researcher",
                    kind="research.decision",
                    summary="Retained-evidence correction submitted to independent review.",
                    occurred_at=utc_now(),
                    data={
                        "action": "finish",
                        "skill": "synthesis",
                        "specializations": [
                            ref.model_dump(mode="json") for ref in context.selected_specializations
                        ],
                    },
                ),
            )
            await self.sessions.event(
                principal,
                run_ref,
                ResearchEvent(
                    event_ref=action_ref + ":correction-completed",
                    actor="application",
                    kind="research.correction.completed",
                    summary="The complete correction received fresh independent review.",
                    occurred_at=utc_now(),
                    data={
                        "original_review_ref": correction_feedback.assessment_ref,
                        "review_ref": review.assessment_ref,
                        "disposition": review.publication_disposition,
                    },
                ),
            )
        if (
            optional_versions.get("research-evidence-gap-recovery") in {"v0.1", "v0.2", "v0.3"}
            and not state.get("gap_recovery_used")
            and launch.focused_scope is None
            and correction_feedback is None
            and material_gaps(review)
            and proposal.outcome.findings
        ):
            current = record
            getter = getattr(self.operations, "get", None)
            if getter is not None:
                current = await getter(principal, record.snapshot.agent_run_id)
            required = (
                finishing_model_calls(
                    composition=composition_available,
                    attention=settings.enable_attention_intelligence
                    and optional_versions.get("attention") is not None,
                    composition_attempts=self.composition_attempts,
                    audit_repair=optional_versions.get("research-review-audit-repair") == "v0.1",
                    reference_repair=optional_versions.get("research-reference-repair")
                    in {"v0.1", "v0.2"},
                )
                + (
                    finishing_selection_calls(
                        specialization,
                        world=world_available,
                        composition=composition_available,
                        attention=settings.enable_attention_intelligence
                        and optional_versions.get("attention") is not None,
                    )
                    if optional_versions.get("research-finishing-capacity") == "v0.2"
                    else selector_calls
                )
                + 2
            )  # One decision/tool, then full synthesis and fresh review.
            gap_reason = correction_capacity_reason(current, required, additional_steps=3)
            if optional_versions.get("research-sequence-feasibility") == "v0.1":
                # This increment admits no acquisition plan or funding assumption.
                gap_reason = gap_reason or "FEASIBILITY_UNKNOWN"
            # The finish decision also consumes an iteration. Remaining Runtime
            # steps cannot grant acquisition beyond the inclusive action bound.
            if optional_versions.get(
                "research-finishing-capacity"
            ) == "v0.2" and maximum_actions <= int(state["iteration"]):
                gap_reason = gap_reason or "ACTION_HEADROOM"
            if current.snapshot.usage.tool_calls >= current.limits.max_tool_calls:
                gap_reason = gap_reason or "TOOL_HEADROOM"
            if advisory_context is not None:
                gap_reason = gap_reason or "PRIVACY_WRAPPER_CAPACITY_UNKNOWN"
            remaining_budget = getattr(self.sessions, "remaining_budget", None)
            if remaining_budget is not None and await remaining_budget(principal, launch) <= 0:
                gap_reason = gap_reason or "PROGRAMME_HEADROOM"
            state["gap_recovery_used"] = True  # Durable even when declined; never reset on resume.
            await self.sessions.event(
                principal,
                run_ref,
                ResearchEvent(
                    event_ref=action_ref + ":gap-recovery-admission",
                    actor="application",
                    kind="research.gap-recovery.admission",
                    occurred_at=utc_now(),
                    summary="One targeted evidence-gap pass available."
                    if gap_reason is None
                    else "Retain qualified result; targeted recovery lacks permitted capacity.",
                    data={
                        "reason": gap_reason or "ADMITTED",
                        "review_ref": review.assessment_ref,
                        "maximum_new_tool_actions": 3,
                        "gaps": list(material_gaps(review)),
                    },
                ),
            )
            if gap_reason is None:
                state["gap_recovery_original"] = ResearchCompletion(
                    proposal=proposal,
                    review=review,
                    disposition=review.publication_disposition,
                ).model_dump(mode="json")
                state["gap_recovery_actions"] = 0
                state["gap_recovery_start_iteration"] = state["iteration"]
                state["gap_recovery_observation_refs"] = [o.observation_ref for o in sources]
                state["history"] = [item.model_dump(mode="json") for item in next_history[-40:]]
                return StepResult(working_state=state)
        if gap_original is not None:
            state["gap_recovery_evaluated"] = not working.get("gap_recovery_declined")
            await self.sessions.event(
                principal,
                run_ref,
                ResearchEvent(
                    event_ref=action_ref + ":gap-recovery-completed",
                    actor="application",
                    kind="research.gap-recovery.completed",
                    occurred_at=utc_now(),
                    summary=(
                        "Original qualified review retained without new acquisition or judgment."
                        if optional_versions.get("research-evidence-gap-recovery")
                        in {"v0.2", "v0.3"}
                        else "Original qualified review retained after unpaid admission refusal."
                    )
                    if working.get("gap_recovery_declined")
                    else "Bounded follow-up received fresh independent evaluation; "
                    "remaining limitations retained.",
                    data={
                        **(
                            {"closure": working["gap_recovery_closure"]}
                            if working.get("gap_recovery_closure")
                            else {}
                        ),
                        "tool_actions": state["gap_recovery_actions"],
                        "review_ref": review.assessment_ref,
                        "disposition": review.publication_disposition,
                        "remaining_gaps": list(material_gaps(review)),
                        "declined": working.get("gap_recovery_declined"),
                    },
                ),
            )
        if bounded_correction and review.publication_disposition == "WITHHELD":
            correction_reason = None
            feedback = None
            privacy_envelope = None
            if (
                remedy_enabled and state.get("gap_recovery_used")
            ) or not research_correction_eligible(review, revisions=int(state["review_attempts"])):
                correction_reason = (
                    "ATTEMPT_EXHAUSTED"
                    if int(state["review_attempts"])
                    else "ISSUE_CLASS_OR_CONTINUITY"
                )
            else:
                try:
                    feedback = ResearchCorrectionFeedback(
                        assessment_ref=review.assessment_ref,
                        assessment_fingerprint=fingerprint(review.model_dump(mode="json")),
                        issues=review.issues,
                    )
                except ValueError:
                    correction_reason = "FEEDBACK_OVERFLOW"
                if (
                    correction_reason is None
                    and optional_versions.get("research-correction-context") == "v0.1"
                ):
                    try:
                        correction_context(
                            intent,
                            ResearchCompletion(
                                proposal=proposal,
                                review=review,
                                disposition=review.publication_disposition,
                            ),
                            sources,
                        )
                    except CorrectionContextOverflow:
                        correction_reason = "CONTEXT_BOUND"
                current = record
                getter = getattr(self.operations, "get", None)
                if getter is not None:
                    current = await getter(principal, record.snapshot.agent_run_id)
                required = finishing_model_calls(
                    reference_repair=optional_versions.get("research-reference-repair")
                    in {"v0.1", "v0.2"},
                    audit_repair=optional_versions.get("research-review-audit-repair") == "v0.1",
                    composition=composition_available,
                    attention=settings.enable_attention_intelligence
                    and optional_versions.get("attention") is not None,
                    composition_attempts=self.composition_attempts,
                )
                required += finishing_selection_calls(
                    specialization,
                    world=world_available,
                    composition=composition_available,
                    attention=settings.enable_attention_intelligence
                    and optional_versions.get("attention") is not None,
                )
                correction_reason = correction_reason or correction_capacity_reason(
                    current, required
                )
                if advisory_context is not None:
                    if not bounded_privacy_available or gap_original is not None:
                        if correction_reason is None:
                            if not demo_correction:
                                correction_reason = "PRIVACY_WRAPPER_CAPACITY_UNKNOWN"
                            elif optional_versions.get("research-correction-privacy") != "v0.1":
                                correction_reason = "PRIVACY_CORRECTION_NOT_ADMITTED"
                            elif gap_original is not None:
                                correction_reason = "PRIVACY_CORRECTION_ROUTE_UNSUPPORTED"
                            else:
                                correction_reason = "PRIVACY_WRAPPER_TOPOLOGY_UNSUPPORTED"
                    elif correction_reason is None:
                        roles = finishing_roles(
                            reference_repair=optional_versions.get("research-reference-repair")
                            in {"v0.1", "v0.2"},
                            audit_repair=optional_versions.get("research-review-audit-repair")
                            == "v0.1",
                            selectors=finishing_selection_calls(
                                specialization,
                                world=world_available,
                                composition=composition_available,
                                attention=settings.enable_attention_intelligence
                                and optional_versions.get("attention") is not None,
                            ),
                            composition=composition_available,
                            composition_attempts=self.composition_attempts,
                            attention=settings.enable_attention_intelligence
                            and optional_versions.get("attention") is not None,
                            attention_correction=attention_correction,
                        )
                        privacy_envelope = (
                            ResearchSequence(
                                roles,
                                current.limits.output_capacity_policy,
                                provider=current.snapshot.versions.model_provider,
                                input_price=launch.program.input_token_price_usd,
                                output_price=launch.program.output_token_price_usd,
                                scope=sequence_scope(
                                    principal,
                                    current.snapshot.agent_run_id,
                                    current.limits,
                                    current.snapshot.versions.model_dump(mode="json"),
                                ),
                                funding=fingerprint(launch.program.model_dump(mode="json")),
                                context=fingerprint(
                                    [
                                        proposal.model_dump(mode="json"),
                                        review.model_dump(mode="json"),
                                    ]
                                ),
                                privacy_screening=True,
                            )
                            .remaining(action_ref + ":correction-admission")
                            .model_copy(update={"tail_steps": 1})
                        )
                        safe = getattr(self.operations, "authority_wait_safe", None)
                        financial = await self.sessions.financial_status(principal, run_ref)
                        if (
                            safe is None
                            or not await safe(principal, current.snapshot.agent_run_id)
                            or current.snapshot.usage.reserved_tokens
                            or current.snapshot.usage.reserved_cost_usd
                            or financial.unresolved_operation_count
                            or financial.unsettled_operation_count
                        ):
                            correction_reason = "CORRECTION_SEQUENCE_UNRESOLVED"
                        else:
                            try:
                                check_sequence_capacity(
                                    current,
                                    privacy_envelope,
                                    0,
                                    0,
                                    model_calls=0,
                                )
                                if privacy_envelope.tail_cost_usd > (
                                    await self.sessions.remaining_budget(principal, launch)
                                ):
                                    correction_reason = "CORRECTION_SEQUENCE_PROGRAMME"
                                if correction_reason is None and isinstance(
                                    self.model, LocalAcceptanceBudget
                                ):
                                    assert current.limits.output_capacity_policy is not None
                                    await self.model.preflight_sequence(
                                        ProspectiveModelTail(
                                            role_calls={**roles, "privacy": sum(roles.values())},
                                            policy=current.limits.output_capacity_policy,
                                            input_price_usd=launch.program.input_token_price_usd,
                                            output_price_usd=launch.program.output_token_price_usd,
                                            cost_usd=privacy_envelope.tail_cost_usd,
                                        )
                                    )
                            except PortError as error:
                                if error.error.code.startswith("CORRECTION_SEQUENCE_FUNDED_"):
                                    correction_reason = error.error.code
                                elif error.error.code.startswith("SEQUENCE_CAPACITY_"):
                                    correction_reason = "CORRECTION_SEQUENCE_" + (
                                        error.error.code.removeprefix("SEQUENCE_CAPACITY_")
                                    )
                                else:
                                    raise
                remaining_budget = getattr(self.sessions, "remaining_budget", None)
                if (
                    correction_reason is None
                    and remaining_budget is not None
                    and await remaining_budget(principal, launch) <= 0
                ):
                    correction_reason = "PROGRAMME_HEADROOM"
            await self.sessions.event(
                principal,
                run_ref,
                ResearchEvent(
                    event_ref=action_ref + ":correction-admission",
                    actor="application",
                    kind="research.correction.admission",
                    summary="One retained-evidence correction admitted."
                    if correction_reason is None
                    else "Correction declined; independent publication veto retained.",
                    occurred_at=utc_now(),
                    data={
                        "reason": correction_reason or "ADMITTED",
                        "original_review_ref": review.assessment_ref,
                        "maximum_new_tools": 0,
                        "future_request_feasibility": "CONDITIONAL_RUNTIME_ADMISSION",
                        **(
                            {
                                "privacy_contract": "research-correction-privacy-v0.1",
                                "envelope": privacy_envelope.model_dump(mode="json"),
                                "privacy_calls_bound": privacy_envelope.tail_model_calls // 2,
                                "capacity_policy_ref": current.limits.output_capacity_policy.digest,
                                "privacy_input_bytes_bound": (
                                    current.limits.output_capacity_policy.privacy.max_input_bytes
                                ),
                                "privacy_output_tokens_bound": (
                                    current.limits.output_capacity_policy.privacy.max_output_tokens
                                ),
                                "privacy_prompt_version": "local-task-privacy-v0.2",
                                "privacy_schema_version": "local-knowledge-privacy-decision-v0.1",
                            }
                            if privacy_envelope is not None
                            and current.limits.output_capacity_policy is not None
                            else {}
                        ),
                    },
                ),
            )
            if correction_reason is None:
                assert feedback is not None
                state["review_attempts"] = 1
                if optional_versions.get("research-sequence-feasibility") == "v0.1":
                    state["correction_sequence_counters"] = [
                        current.snapshot.usage.model_calls,
                        current.snapshot.usage.tool_calls,
                    ]
                state["correction_feedback"] = feedback.model_dump(mode="json")
                state["correction_original"] = ResearchCompletion(
                    proposal=proposal, review=review, disposition=review.publication_disposition
                ).model_dump(mode="json")
                state["objections"] = []  # Full structured feedback replaces clipped prose.
                next_history.append(
                    ResearchHistoryItem(
                        action_ref=action_ref + ":review",
                        action="review",
                        summary=review.summary,
                        specializations=context.selected_specializations,
                    )
                )
                state["history"] = [item.model_dump(mode="json") for item in next_history[-40:]]
                return StepResult(working_state=state)
        if not bounded_correction and research_revision_allowed(
            review, revisions=int(state["review_attempts"]), remaining_actions=remaining
        ):
            state["review_attempts"] = int(state["review_attempts"]) + 1
            state["objections"] = [
                issue.summary
                for issue in review.issues
                if issue.severity in {"MATERIAL", "CRITICAL"}
            ] or [review.summary]
            if len(state["objections"]) > 20:
                state["objections"] = state["objections"][:19] + [
                    "Additional material objections remain in the full independent review; "
                    "this follow-up context is bounded, not an approval."
                ]
            next_history.append(
                ResearchHistoryItem(
                    action_ref=action_ref + ":review",
                    action="review",
                    summary=review.summary,
                    specializations=context.selected_specializations,
                )
            )
            state["history"] = [item.model_dump(mode="json") for item in next_history[-40:]]
            return StepResult(working_state=state)
        await self.tools.revalidate_evidence(principal, run_ref)
        await context_check()
        await self.sessions.event(
            principal,
            run_ref,
            ResearchEvent(
                event_ref=action_ref + ":publication",
                actor="publication",
                kind="publication.decision",
                summary=timeline_summary(review.summary),
                occurred_at=utc_now(),
                data={
                    "disposition": review.publication_disposition,
                    "assessment_ref": review.assessment_ref,
                    "input_fingerprint": review.input_fingerprint,
                },
            ),
        )
        completion = ResearchCompletion(
            proposal=proposal, review=review, disposition=review.publication_disposition
        )
        if launch.focused_scope is not None:
            await self.sessions.finish(principal, run_ref, intent, completion)
            return StepResult(working_state=state, result_ref="research-result:" + run_ref)
        composition = None
        selection = None
        semantic_meaning = optional_versions.get("attention-meaning") == "v0.1"
        reviewed_meaning = None
        brief_input = None
        admitted_capabilities = launch.start.input.get("admin_capabilities", {})
        composition_enabled = (
            isinstance(admitted_capabilities, dict)
            and admitted_capabilities.get("enable_brief_composition") is True
            and (await self.capabilities.current()).enable_brief_composition
        )
        if completion.disposition != "WITHHELD" and composition_enabled:
            metadata = (
                publication_source_catalog(sources, await self.sessions.permits(principal, run_ref))
                if semantic_meaning
                else None
            )
            brief_input = composition_input(
                intent, completion, sources, publication_sources=metadata
            )
        if (
            composition_enabled
            and (await self.capabilities.current()).enable_attention_intelligence
            and optional_versions.get("attention") is not None
            and completion.disposition != "WITHHELD"
        ):
            if self.attention is None:
                raise ValueError("approved attention capability unavailable")
            deadline = await self.attention.repository.deadline(principal, run_ref)
            assert brief_input is not None
            incremental_communication = (
                not semantic_meaning
                and optional_versions.get("brief-selected-writing") == INCREMENTAL_WRITING_VERSION
            )
            if incremental_communication:
                brief_input = brief_input.model_copy(
                    update={"reviewed_investigation_summary": completion.review.summary}
                )
            need = AttentionNeed(
                tracking_ref=launch.admission.tracking_ref,
                edit_token=launch.admission.expected_edit_token,
                brief=brief_input,
                occurrence_ref=str(launch.start.input["execution_key"])
                if launch.start.input.get("execution_key")
                else None,
            )

            async def attention_correction_event(status: str, data: dict[str, object]) -> None:
                await self.sessions.event(
                    principal,
                    run_ref,
                    ResearchEvent(
                        event_ref=action_ref + ":attention-correction-" + status,
                        actor="attention",
                        kind="attention.correction." + status,
                        summary="Bounded Attention correction: " + status + ".",
                        occurred_at=completion.review.assessed_at,
                        data=data,
                    ),
                )

            async def attention_correction_admission() -> None:
                if advisory_context is not None:
                    raise fail(
                        ErrorCategory.RESOURCE_LIMIT_REACHED,
                        "ATTENTION_CORRECTION_PRIVACY_WRAPPER_CAPACITY_UNKNOWN",
                    )
                lookup = getattr(self.operations, "operation", None)
                getter = getattr(self.operations, "get", None)
                if lookup is None or getter is None:
                    raise fail(
                        ErrorCategory.RESOURCE_LIMIT_REACHED,
                        "ATTENTION_CORRECTION_CAPACITY_UNKNOWN",
                    )
                prior = await lookup(
                    principal,
                    record.snapshot.agent_run_id,
                    "atd_"
                    + fingerprint([principal.model_dump(), run_ref + ":attention"])[:32]
                    + ":correct",
                )
                if prior is not None:
                    return  # Existing durable identity owns replay and ambiguous charges.
                current = await getter(principal, record.snapshot.agent_run_id)
                pending = finishing_selection_calls(
                    specialization, world=False, composition=True, attention=False
                )
                reason = correction_capacity_reason(
                    current, 2 + 2 * self.composition_attempts + pending, additional_steps=0
                )
                if reason is not None:
                    raise fail(
                        ErrorCategory.RESOURCE_LIMIT_REACHED, "ATTENTION_CORRECTION_" + reason
                    )
                await context_check()

            try:
                attention_decision = await self.attention.evaluate(
                    principal,
                    (need,),
                    model=model,
                    specialization=specialization,
                    correction=attention_correction,
                    correction_admission=attention_correction_admission,
                    correction_event=attention_correction_event,
                    operation_key=run_ref + ":attention",
                    runtime_run_ref=record.snapshot.agent_run_id,
                    expires_at=deadline,
                    committed_world=tuple(
                        WorldRevision.model_validate(x) for x in working.get("world_context", [])
                    ),
                    max_output_tokens=record.limits.max_output_tokens,
                    semantic_meaning=semantic_meaning,
                    commitment_authority=optional_versions.get(COMMITMENT_AUTHORITY_CAPABILITY)
                    == COMMITMENT_AUTHORITY_VERSION,
                    qualifications=not semantic_meaning
                    and optional_versions.get("attention-qualifications")
                    in {"v0.1", "v0.2", "v0.3", "v0.4", "v0.5", "v0.6", "v0.7", "v0.8", "v0.9"},
                    qualification_shared_scope=not semantic_meaning
                    and optional_versions.get("attention-qualification-prompt")
                    in {
                        "attention-proposal-v0.5",
                        "attention-proposal-v0.6",
                        "attention-proposal-v0.7",
                        "attention-proposal-v0.8",
                    },
                    qualification_partitions=not semantic_meaning
                    and optional_versions.get("attention-qualifications")
                    in {"v0.6", "v0.7", "v0.8", "v0.9"},
                    incremental_communication=incremental_communication,
                    qualification_mechanical_coverage=not semantic_meaning
                    and optional_versions.get("attention-qualifications") == "v0.9",
                    qualification_source_scopes=not semantic_meaning
                    and optional_versions.get("attention-qualifications")
                    in {"v0.7", "v0.8", "v0.9"},
                )
                selection = attention_selection(need, attention_decision)
                if semantic_meaning:
                    assert isinstance(attention_decision.proposal, AttentionProposalV04)
                    reviewed_meaning = next(
                        m
                        for m in attention_decision.proposal.communication_meanings
                        if m.need_ref == need.need_ref
                    )
            except Exception as error:
                await self.tools.revalidate_evidence(principal, run_ref)
                await context_check()
                await self.sessions.event(
                    principal,
                    run_ref,
                    ResearchEvent(
                        event_ref=action_ref + ":attention-failed",
                        actor="attention",
                        kind="attention.failed",
                        summary="Attention failed; research retained without a final brief.",
                        occurred_at=completion.review.assessed_at,
                        data={
                            "stage": "attention",
                            "failure_category": error.error.code
                            if isinstance(error, PortError)
                            else "INDEPENDENT_REVIEW_VETO"
                            if str(error) == "attention independent review veto"
                            else type(error).__name__,
                            "research_disposition": completion.disposition,
                            "brief_outcome": "NOT_PUBLISHED",
                        },
                    ),
                )
                await self.sessions.finish(principal, run_ref, intent, completion)
                raise

        if (
            composition_enabled
            and completion.disposition != "WITHHELD"
            and (selection is None or selection.communicate)
        ):

            async def admit_composer_rights_revision() -> str | None:
                await self.tools.revalidate_evidence(principal, run_ref)
                await context_check()
                getter = getattr(self.operations, "get", None)
                if getter is None:
                    return "CAPACITY_UNKNOWN"
                current = await getter(principal, record.snapshot.agent_run_id)
                pending = finishing_selection_calls(
                    specialization, world=False, composition=True, attention=False
                )
                reason = correction_capacity_reason(current, 2 + pending, additional_steps=0)
                remaining = getattr(self.sessions, "remaining_budget", None)
                if reason is None and remaining is not None:
                    if await remaining(principal, launch) <= 0:
                        reason = "PROGRAMME_HEADROOM"
                return reason

            reader_pin = (
                optional_versions.get("brief-reader-composition") if selection is None else None
            )
            reader_versions = READER_COMPOSITION_VERSIONS[reader_pin] if reader_pin else None
            selected_profile = selected_writing_profile(
                selection,
                qualified_rendering=optional_versions.get("brief-qualified-rendering") == "v0.1"
                and optional_versions.get("brief-rendering") == "v0.2",
                admitted=optional_versions.get("brief-selected-writing"),
            )
            incremental_profile = (
                selected_profile == "brief-selected-writing:" + INCREMENTAL_WRITING_VERSION
            )
            # Event bodies participate in durable replay fingerprints. Retained
            # admissions must keep their original event shape as well as prompts.
            snapshot = launch.start.input.get("research_capabilities")
            pinned = snapshot.get("versions") if isinstance(snapshot, dict) else None
            writing_attribution = (
                {
                    "writing_profile": selected_profile
                    or ("brief-reader-composition:" + reader_pin if reader_pin else "legacy")
                }
                if isinstance(pinned, dict)
                and pinned.get("brief-selected-writing")
                in ("v0.1", "v0.2", INCREMENTAL_WRITING_VERSION)
                else {}
            )
            composition_started_ref = action_ref + ":composition-started"
            recorded_event = getattr(self.sessions, "recorded_event", None)
            previous_start = (
                await recorded_event(principal, run_ref, composition_started_ref)
                if recorded_event is not None
                else None
            )
            # The first admission records current controls. A later Admin edit
            # must not change the audit snapshot of this already-started attempt.
            composition_settings = (
                previous_start.data["admin_capabilities"]
                if previous_start is not None
                else (await self.capabilities.current()).model_dump(
                    mode="json", exclude={"continue_after_review_rejection"}
                )
            )
            await self.sessions.event(
                principal,
                run_ref,
                ResearchEvent(
                    event_ref=composition_started_ref,
                    actor="composer",
                    kind="brief.composition.started",
                    summary="Final brief composition admitted.",
                    occurred_at=utc_now(),
                    data={
                        "admin_capabilities": composition_settings,
                        "historical_approval_ref": launch.program.brief_composition_approval_ref,
                        "composer_version": "brief-composer-v0.1",
                        **writing_attribution,
                        "prompt_version": INCREMENTAL_WRITING_PROMPT
                        if incremental_profile
                        else QUOTED_WRITING_PROMPT
                        if selected_profile == "brief-selected-writing:v0.2"
                        else SELECTED_WRITING_PROMPT
                        if selected_profile is not None
                        else reader_versions[0]
                        if reader_versions is not None
                        else "brief-composition-v0.12"
                        if selection is None
                        and optional_versions.get("brief-qualification-rendering") == "v0.1"
                        else "brief-composition-v0.10"
                        if semantic_meaning
                        else "brief-composition-v0.11"
                        if selection
                        and optional_versions.get("brief-qualified-rendering") == "v0.1"
                        else "brief-composition-v0.9"
                        if selection and optional_versions.get("brief-rendering") == "v0.2"
                        else "brief-composition-v0.8"
                        if selection and optional_versions.get("brief-rendering") == "v0.1"
                        else "brief-composition-v0.7"
                        if selection and optional_versions.get("attention-qualifications") == "v0.9"
                        else "brief-composition-v0.6"
                        if selection and selection.qualification_catalog_version
                        else "brief-composition-v0.5"
                        if selection and selection.version == "brief-selection-v0.3"
                        else "brief-composition-v0.4"
                        if selection and selection.version == "brief-selection-v0.2"
                        else "brief-composition-v0.3"
                        if selection is not None
                        else "brief-composition-v0.2"
                        if proposal.world_knowledge is not None
                        else "brief-composition-v0.1",
                        "fidelity_version": INCREMENTAL_FIDELITY
                        if incremental_profile
                        else QUOTED_FIDELITY
                        if selected_profile == "brief-selected-writing:v0.2"
                        else reader_versions[1]
                        if reader_versions is not None
                        else "brief-fidelity-v0.14"
                        if selection is None
                        and optional_versions.get("brief-qualification-rendering") == "v0.1"
                        else "brief-fidelity-v0.12"
                        if semantic_meaning
                        else "brief-fidelity-v0.13"
                        if selection
                        and optional_versions.get("brief-qualified-rendering") == "v0.1"
                        else "brief-fidelity-v0.11"
                        if selection and optional_versions.get("brief-rendering") == "v0.2"
                        else "brief-fidelity-v0.10"
                        if selection and optional_versions.get("brief-rendering") == "v0.1"
                        else "brief-fidelity-v0.9"
                        if selection and optional_versions.get("attention-qualifications") == "v0.9"
                        else "brief-fidelity-v0.8"
                        if selection and selection.qualification_catalog_version
                        else "brief-fidelity-v0.7"
                        if selection and selection.version == "brief-selection-v0.3"
                        else "brief-fidelity-v0.6"
                        if selection and selection.version == "brief-selection-v0.2"
                        else "brief-fidelity-v0.5"
                        if selection is not None
                        else "brief-fidelity-v0.4"
                        if proposal.world_knowledge is not None
                        else FIDELITY_VERSION,
                    },
                ),
            )
            try:
                assert brief_input is not None
                composing = True
                reader_composition = reader_versions is not None
                presentation = None
                if reader_composition and advisory_context is not None:
                    assert self.personalization is not None
                    presentation = await presentation_context(
                        self.personalization, principal, advisory_context
                    )
                # Also fence successful durable replay, which never reaches the provider guard.
                from pib.model.guarded import RevalidatingModel

                composer_model = (
                    RevalidatingModel(model, context_check) if reader_composition else model
                )
                composition_permits = (
                    await self.sessions.permits(principal, run_ref)
                    if selected_profile == "brief-selected-writing:v0.2"
                    or optional_versions.get("brief-source-rights-correction") == "v0.1"
                    else ()
                )
                quote_authority = getattr(self.tools, "quotation_exception_refs", None)
                reviewed_quote_delivery = (
                    optional_versions.get(QUOTATION_DELIVERY_CAPABILITY)
                    == QUOTATION_DELIVERY_VERSION
                )
                quote_candidates: tuple[BriefQuotation, ...] = ()
                if selected_profile == "brief-selected-writing:v0.2" and selection is not None:
                    brief_input = brief_input.model_copy(
                        update={"delivery_instructions": completion.review.delivery_instructions}
                    )
                    quote_candidates = quotation_candidates(
                        brief_input.outcome.findings,
                        selection,
                        brief_input.assessments,
                        sources,
                        display_refs=frozenset(
                            p.observation_ref for p in composition_permits if p.display_excerpt
                        ),
                        exception_refs=await quote_authority(composition_permits)
                        if quote_authority
                        else frozenset(),
                        delivery_instructions=brief_input.delivery_instructions
                        if reviewed_quote_delivery
                        else None,
                    )
                composition = await BriefComposer(
                    composer_model,
                    reader_composition=reader_composition,
                    reader_composition_version=reader_pin or "v0.1",
                    selected_writing_version=optional_versions.get("brief-selected-writing"),
                    qualification_rendering=optional_versions.get("brief-qualification-rendering")
                    == "v0.1",
                    specialization=specialization,
                    max_output_tokens=min(5000, record.limits.max_output_tokens),
                    max_attempts=self.composition_attempts,
                    rendering_contract_enabled=optional_versions.get("brief-rendering")
                    in {"v0.1", "v0.2"},
                    rendering_package_version=(
                        "brief-rendering-package-v0.4"
                        if optional_versions.get("brief-qualified-rendering") == "v0.1"
                        else "brief-rendering-package-v0.2"
                        if optional_versions.get("brief-rendering") == "v0.2"
                        else "brief-rendering-package-v0.1"
                    ),
                    mechanical_coverage_enabled=not semantic_meaning
                    and optional_versions.get("attention-qualifications") == "v0.9",
                ).compose(
                    brief_input,
                    operation_ref=action_ref + ":brief",
                    now=utc_now,
                    selection=selection,
                    communication_meaning=reviewed_meaning,
                    presentation_guidance=presentation,
                    quotation_candidates=quote_candidates,
                    reviewed_quote_delivery=reviewed_quote_delivery,
                    restricted_source_passages=restricted_passages(sources, composition_permits)
                    if optional_versions.get("brief-source-rights-correction") == "v0.1"
                    else (),
                    admit_rights_revision=admit_composer_rights_revision,
                )
                composing = False
            except Exception:
                # Persist a truthful failure without swallowing uncertain charges.
                await self.sessions.event(
                    principal,
                    run_ref,
                    ResearchEvent(
                        event_ref=action_ref + ":composition-failed",
                        actor="composer",
                        kind="brief.composition.failed",
                        summary="Final composition failed; no final brief was published.",
                        occurred_at=utc_now(),
                    ),
                )
                composing = False
                # Retain evaluated research independently of final communication.
                # Its publication fence still applies; the failed Runtime state
                # and missing final record prevent any successful-final claim.
                await self.tools.revalidate_evidence(principal, run_ref)
                await context_check()
                await self.sessions.finish(principal, run_ref, intent, completion)
                raise
            if composition.attempts[-1].rendering_conflict is not None:
                conflict = composition.attempts[-1].rendering_conflict
                await self.sessions.event(
                    principal,
                    run_ref,
                    ResearchEvent(
                        event_ref=action_ref + ":rendering-conflict",
                        actor="composer",
                        kind="brief.rendering.unrenderable",
                        summary="Rendering conflict preserved for bounded Attention reassessment.",
                        occurred_at=utc_now(),
                        data={
                            "package_fingerprint": conflict.package_fingerprint,
                            "affected_refs": list(conflict.affected_refs),
                        },
                    ),
                )
            await self.sessions.event(
                principal,
                run_ref,
                ResearchEvent(
                    event_ref=action_ref + ":composition-completed",
                    actor="fidelity" if composition.attempts[-1].fidelity else "composer",
                    kind="brief.composition.completed",
                    summary="Composition and Fidelity passed; durable publication is unconfirmed."
                    if composition.disposition == "PUBLISHED"
                    else "Composition, Fidelity or rights checks withheld final publication.",
                    occurred_at=utc_now(),
                    data={
                        "disposition": "ELIGIBLE"
                        if composition.disposition == "PUBLISHED"
                        else "WITHHELD",
                        **(
                            {
                                **writing_attribution,
                                "prompt_version": composition.prompt_version,
                                "fidelity_version": composition.fidelity_version,
                            }
                            if writing_attribution
                            else {}
                        ),
                        "application_veto": composition.application_veto,
                        "attempts": len(composition.attempts),
                        "input_fingerprint": composition.input_fingerprint,
                        "review_refs": [
                            item.fidelity.review_ref
                            for item in composition.attempts
                            if item.fidelity
                        ],
                    },
                ),
            )
        if composition is None:
            await self.sessions.finish(principal, run_ref, intent, completion)
        else:
            await self.tools.revalidate_evidence(principal, run_ref)
            await context_check()
            quoted = {
                quote.observation_ref
                for quote in composition.attempts[-1].quotations
                if quote.basis == "INDIA_DEMO_FAIR_DEALING"
            }
            if composition.disposition == "PUBLISHED" and quoted:
                check_quotes = getattr(self.tools, "quotation_exception_refs", None)
                if not check_quotes or not quoted.issubset(
                    await check_quotes(await self.sessions.permits(principal, run_ref))
                ):
                    raise fail(
                        ErrorCategory.AUTHORIZATION_DENIED, "BRIEF_QUOTATION_AUTHORITY_REVOKED"
                    )
            await self.sessions.finish(principal, run_ref, intent, completion, composition)
        state["history"] = [item.model_dump(mode="json") for item in next_history[-40:]]
        if completion.disposition == "WITHHELD" and isinstance(self.model, LocalAcceptanceBudget):
            await self.model.stop_campaign("SEMANTIC_VETO")
        return StepResult(working_state=state, result_ref="research-result:" + run_ref)
