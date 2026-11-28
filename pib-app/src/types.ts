// Response shapes of EXISTING PIB endpoints.
export type User = { userId?: string; emailId: string; status: string; roles: string[] }
export type Session = { accessToken: string; user: User; expiresAt?: string }
export type FormationRecovery = {
  version: string; phase: 'working' | 'repairing' | 'awaiting_input' | 'interrupted'
  reason: string; run_id: string; revision: number; actions: string[]
  draft?: { kind: 'user_input'; text: string; run_id: string; revision: number } | null
  diagnostic_ref?: string | null
}
export type Question = { id: string; text: string; options: { id: string; label: string }[]; allow_text: boolean; allow_skip: boolean; multiple: boolean }
export type Tracking = {
  message?: string | null; recovery?: FormationRecovery | null
  id: string; state: 'working' | 'needs_input' | 'saved' | 'error'; question?: Question
  title?: string; description?: string; summary?: string; frequency_label?: string; etag?: string
  details?: { key: string; label: string; value: string }[]; unresolved_information?: string[]
}
export type Answer = { question_id: string; message?: string; option_id?: string; option_ids?: string[]; skip?: boolean }
export type KnowledgeControls = { learning_enabled: boolean; personalization_enabled: boolean; revision: number }
export type Narrative = {
  id: string; version: number; prose: string; basis: 'EXPLICIT' | 'OBSERVED' | 'INFERRED' | 'MIXED'; applicability?: string | null
}
export type KnowledgeView =
  | { status: 'UNAVAILABLE' }
  | { status: 'AVAILABLE' | 'EMPTY'; generation: number; controls: KnowledgeControls; narratives: Narrative[] }
export type KnowledgeCorrection = { id: string; status: string; outcome?: string | null }
export type KnowledgeChange =
  | { kind: 'controls'; learning_enabled: boolean; personalization_enabled: boolean }
  | { kind: 'corrections'; statement: string }
  | { kind: 'delete'; narrative_id: string }
  | { kind: 'clear' }
export type Capabilities = { research_workbench: boolean; provider_administration?: boolean; llm_execution_trace?: boolean; library?: boolean; brief_judge?: boolean; execution_issue?: string | null }

// On-demand cross-model quality check of a published brief (evaluation only).
export type JudgeScore = '1' | '2' | '3' | '4' | '5' | 'N/A'
export type JudgeFailureSource = 'RETRIEVAL' | 'SYNTHESIS' | 'WRITING' | 'NONE'
export type JudgeDimension = { score: JudgeScore; defect: string; evidence: string[]; failure_source: JudgeFailureSource }
export type JudgeAssessment = {
  rubric_version: string; summary: string; overall_failure_source: JudgeFailureSource
  withholding_assessment: string
  findings: { finding_ref: string; grounding: 'SUPPORTED' | 'OVERSTATED' | 'UNSUPPORTED' | 'NOT_CHECKABLE'; citations_appropriate: boolean; note: string }[]
  dimensions: Record<string, JudgeDimension>
}
export type Judgment = {
  id: string; brief_id: string; status: 'RUNNING' | 'COMPLETED' | 'INVALID' | 'FAILED'; failure_code: string | null
  rubric_version: string; model: string; assessment: JudgeAssessment | null; validation_errors: string[]
  cost_status: 'KNOWN' | 'UNKNOWN' | 'NONE'; cost_usd: string | null; started_at: string; completed_at: string | null
}
export type JudgeBudget = {
  max_usd: number; spent_usd: number; remaining_usd: number; checks_left: number; max_total_usd: number
  top_up_range_usd: [number, number]; increases: { at: string; usd: number }[]
}
export type JudgeOverview = {
  available: boolean; unavailable_reason: 'NOT_ENABLED' | 'SIMULATED' | 'ALLOWANCE_LOW' | null; model: string; rubric_version: string
  budget: JudgeBudget | null; can_add_budget: boolean
  estimate: { typical_usd: string; max_usd: string }; findings: number; sources: number; sources_with_text: number; judgments: Judgment[]
}

export type Observation = {
  snapshot?: { kind: string; release_sha256: string; version_id: string }; observation_ref: string; source_url: string
  source_title?: string | null; retrieved_at: string; excerpt?: string | null; attribution_notice?: string | null
  license_url?: string | null; source_mapping_url?: string | null; acquisition_origin?: 'INDEPENDENT_ORIGINAL' | 'CONTROLLED_FIXTURE' | null
}
export type RunEvent = { sequence: number; event_ref: string; occurred_at: string; actor: string; kind: string; summary: string; data: Record<string, unknown> }
export type Usage = {
  cost_usd: number; reserved_cost_usd: number; model_calls: number; tool_calls: number; input_tokens: number; output_tokens: number
  programme_actual_cost_usd?: number; programme_unresolved_cost_usd?: number; programme_unsettled_operation_count?: number
}
export type Evaluation = {
  verdict: string; summary?: string; caveats?: string[]; criteria_version: string; evaluated_at: string
  issues: { severity: 'CRITICAL' | 'MATERIAL' | 'CAVEAT'; message: string; finding_refs: string[]; observation_refs: string[] }[]
  checkpoints: { name: string; status: string; summary: string; observation_refs: string[] }[]
}
export type Composition = {
  selection?: { decision_ref?: string | null } | null
  composer_version: string; prompt_version: string; schema_version: string; fidelity_version: string; disposition: string
  attempts: { attempt: number; operation_ref: string; provider?: string | null; model?: string | null; withholding_reason?: string | null; content?: unknown
    fidelity?: { review_ref: string; version: string; reviewed_at: string; verdict: string; summary: string; objections: { severity: string; category: string; message: string; context_refs?: string[] }[] } | null }[]
}
export type WithheldDraft = {
  title: string; summary: string; findings: string[]; explanation: string[]
  uncertainties: string[]; limitations: string[]; unresolved_requirements: string[]
}
export type Development = {
  title: string; explanation: string; current: string | null; previous?: string | null
  recorded?: string; projection_status?: 'UNCOMMITTED' | 'HISTORICAL_COMMITTED'
  uncertainty: string; applicability: string; changes: string[]; observed_at: string
  understanding_status?: string
  evidence_refs: string[]
  time: { state: string; effective_from?: string | null; effective_until?: string | null; planned_for?: string | null; source_published_at?: string | null; source_corrected_at?: string | null; qualification: string }
}
export type ResearchProgressStep = {
  kind: string; occurred_at?: string | null; summary?: string | null; operation?: string | null; latency_ms?: number | null
}
export type ResearchView = {
  progress?: ResearchProgressStep[]
  developments?: Development[]; knowledge_proposal?: unknown
  versions?: Record<string, unknown>; historical_context_refs?: string[]; retry_at?: string
  review_report?: { checkpoint: string; verdict: string; withheld?: boolean; findings?: string[]; correction?: string }[]
  withheld_draft?: WithheldDraft
  run_id: string; status: 'QUEUED' | 'RUNNING' | 'COMPLETED' | 'FAILED' | 'CANCELLED' | 'SUPERSEDED' | 'REVOKED'
  canonical_ref: string; canonical_version: number; retention_until?: string | null
  source_binding?: { mode: 'LIVE' | 'SNAPSHOT'; release_sha256: string | null }
  scheduled?: boolean; rerun_eligible?: boolean; demo_again_eligible?: boolean; rerun_of?: string | null
  resumed_from?: string | null; resume_eligible?: boolean; completed_steps?: number;
  waiting_for_authority?: boolean; error?: string | null
  final_brief_status?: 'PUBLISHED' | 'WITHHELD' | 'NOT_COMPOSED'; publication_stopped_at?: 'ATTENTION'
  knowledge_commit?: 'COMMITTED' | 'CONFLICT' | 'WITHHELD' | null
  usage: Usage
  outcome?: { assessment: 'SUFFICIENT' | 'PARTIAL' | 'INCONCLUSIVE'; stop_reason: string; findings: { finding_ref: string; claim: string; uncertainty?: string | null }[]; unmet_requirements: string[]; limitations: string[] } | null
  briefing?: { title: string; summary: string; findings: { finding_ref: string; text: string; citation_observation_refs: string[] }[]; limitations: string[]; observed_through: string } | null
  observations: Observation[]
  evaluation?: Evaluation | null
  publication: { eligible: boolean; disposition: 'NOT_EVALUATED' | 'PUBLISHED' | 'WITHHELD'; reason: string }
  composition?: Composition | null
  final_publications?: { brief_id: string; title: string; published_at: string; need_version: number; current_need: boolean }[]
  events: RunEvent[]
}
export type ResearchAvailability = { available: boolean; run: ResearchView | null; briefs_available?: boolean; source_selection?: boolean; on_demand_run_id?: string | null }

export type BriefHeader = { brief_id: string; title: string; published_at: string; evidence_cutoff: string; retention_until: string; need_version: number; current_need: boolean; assessment: 'SUFFICIENT' | 'PARTIAL' | 'INCONCLUSIVE' }
type Block = { text: string; finding_refs: string[] }
export type FinalBrief = BriefHeader & {
  feedback_available?: boolean
  quotations?: { finding_ref: string; observation_ref: string; text: string; work_title: string; author: string | null; is_code: boolean }[]
  attention?: { importance: string; urgency: string; priority: string; rationale: string; personalization_influence: string } | null
  content: { title: string; summary: Block; explanation: Block[]; findings: { finding_ref: string; text: string; citation_observation_refs: string[] }[]; uncertainties: string[]; limitations: string[]; unresolved_requirements: string[] }
  sources: { snapshot?: { kind: string; release_sha256: string }; observation_ref: string; source_url: string; source_title?: string | null; retrieved_at: string; attribution_notice?: string | null; license_url?: string | null; source_mapping_url?: string | null }[]
}
export type BriefPage = { briefs: BriefHeader[]; next_cursor: string | null }

type Meaning = { text: string; authority?: string; evidence_refs?: string[] }
type Requirement = { meaning: Meaning; strength: string; polarity: string; condition?: Meaning | null }
export type Workbench = {
  brief_history?: (FinalBrief & { run_ref: string; outcome_ref: string; research_review_ref: string; research_eligibility: string; composition: ResearchView['composition'] })[]
  monitoring?: {
    status: string; reason: string
    schedule?: { schedule_ref: string; version: string; canonical_version: number; plan_run_ref?: string } | null
    plans?: { run_ref: string; revoked_at?: string | null; data: { version: string; accepted_plan: {
      plan_ref: string; required_capabilities: string[]; valid_until: string
      recurrence: { kind: string; timezone: string; interval_minutes?: number | null; starts_at: string; expires_at: string | null }
    } } }[]
    history: { occurrence_ref: string; due_at: string; status: string; decision: string; run_ref?: string | null }[]
    executions?: ResearchView[]; transitions?: { status: string; reason: string; occurred_at: string }[]
  } | null
  tracking_id: string; research_status: string; research?: ResearchView | null; research_available?: boolean
  canonical: {
    canonical_ref: string; version: number; provenance_refs?: string[]
    semantic_payload: {
      goal?: Meaning | null; subjects: Meaning[]; requirements: Requirement[]; source_requirements?: Requirement[]
      geography?: Meaning | null; temporal_scope?: Meaning | null; lifecycle: string
      lifecycle_basis?: Meaning | null; cadence?: Meaning | null; delivery?: Meaning | null
      unresolved_items: { item_ref: string; target: string; reason: string }[]
    }
  }
  conversation?: {
    status: 'PARTIAL' | 'UNAVAILABLE'; limitations: string[]
    turns: { role: 'user' | 'assistant'; text: string; evidence_ref: string; recorded_at?: string | null }[]
  }
}
export type MonitoringView = {
  operator_enabled?: boolean; status: string; reason: string; assessment?: string | null; next_investigation: string | null; next_cursor?: string | null
  history: { investigation_id: string; due_at: string; status: string; decision: string; brief_ids: string[] }[]
}

// Admin trace listing (admin + llm_execution_trace capability only).
export type TraceEvent = {
  id: number; attempt: number; trace_id: string; runtime_run_ref: string; research_run_ref?: string | null; tracking_ref?: string | null
  operation_ref: string; prompt_version: string; execution_kind?: string
  event: { event: string; at: string; capture_status?: string; provider?: string; model?: string; status?: string; usage?: Record<string, unknown>; provider_usage?: Record<string, unknown>; settled_accounting_usd?: number | null; [k: string]: unknown }
}
export type FinancialOperation = {
  run_id: string; operation_ref: string; status: string; attempts: number
  financial_outcome: string | null; currently_reserved_usd: number | null
  latest_attempt_settled_accounting_usd: number | null; research_settled_accounting_usd: number | null
  unresolved_reservation_ceiling_usd: number | null
}
export type OperationalTelemetry = {
  counts: { event_name: string; count: number; otel_span_name: string }[]
  recent: { id: number; run_id: string; event_name: string; occurred_at?: string | null; attributes: Record<string, unknown> }[]
}
export type RunOutcome = 'PUBLISHED' | 'WITHHELD' | 'FAILED' | 'CANCELLED' | 'COMPLETED_NO_BRIEF' | 'IN_PROGRESS'
export type TraceCoverage = 'COMPLETE' | 'PARTIAL' | 'NOT_CAPTURED' | 'NO_MODEL_CALLS'
export type RunOutcomeItem = {
  research_run_ref: string; runtime_run_ref: string; tracking_ref: string; title?: string | null
  created_at: string; updated_at: string; runtime_status: string; outcome: RunOutcome; stage: string
  reason: { code?: string | null; category?: string | null; detail?: string | null; top_issue?: { category: string; severity: string } | null } | null
  usage: { model_calls?: number | null; tool_calls?: number | null; steps?: number | null; input_tokens?: number | null; output_tokens?: number | null; cost_usd?: number | null; latency_ms?: number | null }
  trace_coverage: { status: TraceCoverage; expected_model_attempts: number; captured_model_attempts: number; usage_input_tokens: number | null; captured_input_tokens: number | null; missing_stages: string[] }
  model_operations: { step: number | null; stage: string; status?: string | null; error_code?: string | null; input_tokens: number | null; output_tokens: number | null; latency_ms?: number | null; cost_usd?: number | null }[]
  captured_prompt_versions: string[]
  review?: { verdict: string; issues: Record<string, number> } | null
  evidence?: { findings: number; requirements: number; established: number } | null
  tools?: { searches: number; search_failures: number; inspections: number; inspections_blocked: number } | null
  source_mode?: string | null
  costs?: { model_usd: number | null; tool_usd: number | null } | null
}
export type OutcomeGroup = { code: string; category: string | null; stage: string; runs: number; detail?: string | null }
export type RunOutcomeListing = {
  items: RunOutcomeItem[]; more: boolean; basis: string
  summary: { runs: number; outcomes: Partial<Record<RunOutcome, number>>; failure_groups: OutcomeGroup[]; withheld_groups: OutcomeGroup[]; trace_coverage: Partial<Record<TraceCoverage, number>>; review_verdicts?: Record<string, number> }
}
export type TraceListing = {
  items: TraceEvent[]; next: string | null; settings: { enabled: boolean; version: number }
  gaps?: { runtime_run_ref: string; operation_ref: string; status: string }[]; more_gaps?: boolean
  completeness?: string; capture_failure_count?: number; totals?: Record<string, number | null>
  financial?: {
    summary: Record<string, number | null>; more_operations: boolean
    operations?: FinancialOperation[]
    research_run_ledger_including_tools?: Record<string, number | null>
  }
  operational_telemetry?: OperationalTelemetry
}
