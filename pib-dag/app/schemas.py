"""Domain contracts for the PIB-DAG pipeline.

Extracted directly from PIB's core contracts (CanonicalIntent, SourceObservation,
ResearchFinding, IndependentResearchReview, FinalBriefContent, UserProfile) with zero vendor lock-in.
"""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any, Literal
from pydantic import BaseModel, ConfigDict, Field


def utc_now_iso() -> str:
    return datetime.now(UTC).isoformat()


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SupportStatus(StrEnum):
    SUPPORTED = "SUPPORTED"
    CONTRADICTED = "CONTRADICTED"
    INSUFFICIENT = "INSUFFICIENT"


class ReviewDisposition(StrEnum):
    ACCEPT = "ACCEPT"
    QUALIFY = "QUALIFY"
    WITHHOLD = "WITHHOLD"


class RetrievalMode(StrEnum):
    NAIVE_RAG = "naive_rag"
    HYBRID_RERANKED = "hybrid_reranked"


# ---------------------------------------------------------------------------
# User Authentication, Location Context & Progressive Personalization Memory
# ---------------------------------------------------------------------------
class LearnedUserTrait(Contract):
    """A personalization trait progressively learned from the user's queries."""

    trait_id: str
    category: Literal[
        "domain_affinity",
        "methodology_preference",
        "entity_focus",
        "jurisdiction_signal",
    ]
    trait_text: str
    confidence: float = Field(default=0.85, ge=0.0, le=1.0)
    source_query: str = ""
    learned_at: str = Field(default_factory=utc_now_iso)


class UserProfile(Contract):
    """Persistent user profile with auto-captured location, role, budget, and learned traits."""

    user_id: str
    username: str
    display_name: str
    role: Literal["user", "admin"] = "user"
    expertise_level: str = "Graduate ML Engineer"
    location_city: str = "Bengaluru"
    location_country: str = "India"
    timezone: str = "Asia/Kolkata"
    currency: str = "INR"
    locale: str = "en-IN"
    preferred_domains: list[str] = Field(default_factory=list)
    domain_query_counts: dict[str, int] = Field(default_factory=dict)
    learned_traits: list[LearnedUserTrait] = Field(default_factory=list)
    active_interests: list[str] = Field(
        default_factory=lambda: ["Hybrid RAG", "Cross-Encoder Reranking", "FP8 Quantization", "KV-Cache Paging"]
    )
    negative_exclusions: list[str] = Field(
        default_factory=lambda: ["Hiring News", "Marketing Press Releases", "Unverified Social Rumors"]
    )
    briefing_cadence: str = "Every Monday & Thursday at 08:00 IST"
    seen_observation_refs: list[str] = Field(default_factory=list)
    pinned_topics: list[str] = Field(default_factory=list)
    disliked_topics: list[str] = Field(default_factory=list)
    memory_consent: bool = True
    daily_budget_usd: float = 2.00
    total_spend_usd: float = 0.0
    queries_count: int = 0
    created_at: str = Field(default_factory=utc_now_iso)
    updated_at: str = Field(default_factory=utc_now_iso)


# ---------------------------------------------------------------------------
# Node 1: Intent Formation & Canonicalization
# ---------------------------------------------------------------------------
class ClarificationQuestion(Contract):
    question_id: str
    question_text: str
    options: list[str] = Field(default_factory=list)
    reason: str = ""


class CanonicalIntent(Contract):
    intent_id: str
    user_id: str = "ajay"
    raw_query: str
    core_question: str
    objective: str
    domain: str = "general"
    constraints: list[str] = Field(default_factory=list)
    time_scope: str = "current"
    required_aspects: list[str] = Field(default_factory=list)
    jurisdiction_context: str = "Bengaluru, India (Asia/Kolkata, INR)"
    target_expertise: str = "Graduate ML Engineer"
    applied_profile_traits: list[str] = Field(default_factory=list)
    fidelity_passed: bool = True
    fidelity_notes: str = "Preserves all user constraints without silent narrowing."
    prompt_version: str = "v2"
    complexity_tier: Literal["SIMPLE_SINGLE_HOP", "COMPLEX_MULTI_AGENT_FANOUT"] = "SIMPLE_SINGLE_HOP"
    decomposed_sub_tasks: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Node 2 & 3: Search Discovery (Locators) & Source Inspection (Evidence)
# ---------------------------------------------------------------------------
class SearchCandidate(Contract):
    """Search hits are locators only, never evidence."""

    candidate_id: str
    query: str
    url: str
    title: str
    snippet: str
    provider: str = "corpus_or_web"
    trust_tier: Literal["CURATED_BASELINE", "TRUSTED_SOURCE_OF_TRUTH", "OPEN_WEB_UNVERIFIED"] = "OPEN_WEB_UNVERIFIED"


class SourceObservation(Contract):
    """Inspected original source passage with cryptographic SHA-256 provenance."""

    observation_ref: str
    url: str
    title: str
    domain: str = "general"
    content_sha256: str
    excerpt: str
    fetched_at: str = Field(default_factory=utc_now_iso)
    source_type: str = "inspected_document"
    license_class: Literal["PUBLIC_OPEN", "SYNTHESIS_PERMITTED", "METADATA_ONLY"] = "PUBLIC_OPEN"
    vector_score: float = 0.0
    bm25_score: float = 0.0
    rerank_score: float = 0.0
    novelty_score: float = 1.0
    age_decay_penalty: float = 0.0
    feedback_boost: float = 0.0
    composite_rank_score: float = 0.0
    why_surfaced: str = ""


# ---------------------------------------------------------------------------
# Node 4: Research Synthesis
# ---------------------------------------------------------------------------
class EvidenceAssessment(Contract):
    assessment_ref: str
    observation_ref: str
    claim: str
    support: SupportStatus
    rationale: str


class ResearchFinding(Contract):
    finding_ref: str
    claim: str
    citation_observation_refs: list[str] = Field(default_factory=list)
    uncertainty: str | None = None
    confidence: float = 0.85


class SubAgentReport(Contract):
    """Telemetry and aspect-coverage score for a complexity-spawned specialist sub-agent."""

    agent_id: str
    role_title: str
    sub_task: str
    citations_used: list[str] = Field(default_factory=list)
    finding_summary: str = ""
    aspect_coverage_score: float = Field(default=0.90, ge=0.0, le=1.0)
    latency_ms: float = 0.0
    tokens_used: int = 0


class ResearchOutcome(Contract):
    findings: list[ResearchFinding] = Field(default_factory=list)
    comparison_table: list[dict[str, str]] = Field(default_factory=list)
    assessments: list[EvidenceAssessment] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    unmet_requirements: list[str] = Field(default_factory=list)
    researcher_model: str = "default"
    complexity_tier: Literal["SIMPLE_SINGLE_HOP", "COMPLEX_MULTI_AGENT_FANOUT"] = "SIMPLE_SINGLE_HOP"
    sub_agents_spawned: int = 1
    mean_sub_agent_score: float = 0.90
    sub_agent_reports: list[SubAgentReport] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Node 5: Independent Evaluator (LLM-as-a-Judge + Deterministic Citation Gate)
# ---------------------------------------------------------------------------
class EvaluationIssue(Contract):
    severity: Literal["CRITICAL", "MATERIAL", "MINOR"]
    code: str
    message: str
    affected_refs: list[str] = Field(default_factory=list)


class IndependentEvaluation(Contract):
    disposition: ReviewDisposition
    faithfulness_score: float = Field(ge=0.0, le=1.0)
    coverage_score: float = Field(ge=0.0, le=1.0)
    citation_precision: float = Field(ge=0.0, le=1.0)
    hallucination_rate: float = Field(ge=0.0, le=1.0)
    deterministic_citation_Check_passed: bool = True
    topical_relevance_passed: bool = True
    issues: list[EvaluationIssue] = Field(default_factory=list)
    judge_model: str = "independent-judge"
    review_summary: str = ""


# ---------------------------------------------------------------------------
# Node 6: Brief Composer & Fidelity Check
# ---------------------------------------------------------------------------
class BriefFindingItem(Contract):
    finding_ref: str
    text: str
    citations: list[str] = Field(default_factory=list)
    uncertainty: str | None = None
    why_surfaced: str = ""
    relevance_score: float = 0.0
    novelty_score: float = 1.0
    composite_rank_score: float = 0.0


class FinalBriefContent(Contract):
    brief_id: str
    owner_user_id: str = "ajay"
    personalized_for: str = ""
    title: str
    summary: str
    findings: list[BriefFindingItem] = Field(default_factory=list)
    comparison_table: list[dict[str, str]] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    uncertainties: list[str] = Field(default_factory=list)
    unmet_requirements: list[str] = Field(default_factory=list)
    disposition: ReviewDisposition
    fidelity_verified: bool = True
    topical_relevance_verified: bool = True
    personalization_mode: Literal["PERSONALIZED", "STATELESS_BASELINE"] = "PERSONALIZED"
    source_policy: Literal["TRUSTED_DOMAIN_ALLOWLIST", "OPEN_INTERNET"] = "TRUSTED_DOMAIN_ALLOWLIST"
    trusted_hosts_applied: list[str] = Field(default_factory=list)
    rejected_untrusted_count: int = 0
    complexity_tier: Literal["SIMPLE_SINGLE_HOP", "COMPLEX_MULTI_AGENT_FANOUT"] = "SIMPLE_SINGLE_HOP"
    sub_agents_spawned: int = 1
    mean_sub_agent_score: float = 0.90
    sub_agent_reports: list[SubAgentReport] = Field(default_factory=list)
    is_cached_from_previous_search: bool = False
    previous_run_id: str | None = None
    previous_search_timestamp: str | None = None
    evidence_delta_summary: str = ""
    user_feedback: Literal["HELPFUL", "NEEDS_IMPROVEMENT"] | None = None
    feedback_comment: str | None = None
    published_at: str = Field(default_factory=utc_now_iso)


# ---------------------------------------------------------------------------
# Execution & Observability State across the DAG
# ---------------------------------------------------------------------------
class NodeMetric(Contract):
    node_name: str
    status: Literal["PENDING", "RUNNING", "COMPLETED", "SKIPPED", "FAILED"]
    latency_ms: float = 0.0
    tokens_in: int = 0
    tokens_out: int = 0
    cost_usd: float = 0.0
    model_used: str = "deterministic"
    prompt_id: str = "deterministic_rule"
    system_prompt: str = ""
    rendered_user_prompt: str = ""
    node_quality_score: float = 1.0
    summary: str = ""
    output_preview: dict[str, Any] = Field(default_factory=dict)


class RunConfiguration(Contract):
    retrieval_mode: RetrievalMode = RetrievalMode.HYBRID_RERANKED
    prompt_version: Literal["v1", "v2"] = "v2"
    researcher_provider: str = "auto"
    judge_provider: str = "auto"
    search_provider: str = "auto"
    top_k_chunks: int = Field(default=5, ge=1, le=15)
    enable_evaluator_gate: bool = True
    enable_adaptive_retry: bool = True
    enable_personalization: bool = True
    trusted_sources_only: bool = True
    force_fresh_synthesis: bool = False
    clarification_answer: str | None = None


class DAGRunState(Contract):
    run_id: str
    user_id: str = "ajay"
    raw_query: str
    config: RunConfiguration = Field(default_factory=RunConfiguration)
    created_at: str = Field(default_factory=utc_now_iso)
    status: Literal["RUNNING", "NEEDS_CLARIFICATION", "COMPLETED", "WITHHELD", "FAILED"] = "RUNNING"
    retry_count: int = 0

    # User profile snapshot & traits learned during this run
    user_profile_snapshot: UserProfile | None = None
    profile_traits_added: list[LearnedUserTrait] = Field(default_factory=list)

    # Cryptographic Evidence Delta Detection (Attention Intelligence)
    evidence_fingerprint_sha256: str = ""
    evidence_delta_status: Literal["FIRST_SEARCH", "NO_CHANGE", "NEW_EVIDENCE_DETECTED"] = "FIRST_SEARCH"
    matched_previous_run_id: str | None = None
    matched_previous_timestamp: str | None = None
    new_observation_refs: list[str] = Field(default_factory=list)

    # Trusted Source-of-Truth Domain Allowlist (Domain-Scoped Web Grounding)
    source_policy: Literal["TRUSTED_DOMAIN_ALLOWLIST", "OPEN_INTERNET"] = "TRUSTED_DOMAIN_ALLOWLIST"
    trusted_hosts_applied: list[str] = Field(default_factory=list)
    rejected_untrusted_urls: list[str] = Field(default_factory=list)

    # Outputs of each stage
    clarification: ClarificationQuestion | None = None
    canonical_intent: CanonicalIntent | None = None
    search_queries: list[str] = Field(default_factory=list)
    search_candidates: list[SearchCandidate] = Field(default_factory=list)
    inspected_observations: list[SourceObservation] = Field(default_factory=list)
    ranked_observations: list[SourceObservation] = Field(default_factory=list)
    research_outcome: ResearchOutcome | None = None
    evaluation: IndependentEvaluation | None = None
    final_brief: FinalBriefContent | None = None

    # Per-node telemetry
    node_metrics: list[NodeMetric] = Field(default_factory=list)
    total_latency_ms: float = 0.0
    total_tokens: int = 0
    total_cost_usd: float = 0.0
