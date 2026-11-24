import { request } from './api'

export type Development = {
  title: string; explanation: string; current: string | null; previous?: string | null
  recorded?: string; projection_status?: 'UNCOMMITTED' | 'HISTORICAL_COMMITTED'
  uncertainty: string; applicability: string; changes: string[]; observed_at: string
  understanding_status?: string
  evidence_refs: string[]
  time: { state: string; effective_from?: string | null; effective_until?: string | null; planned_for?: string | null; source_published_at?: string | null; source_corrected_at?: string | null; qualification: string }
}
export type ResearchProgressStep = { kind: string; actor?: string; summary?: string; occurred_at?: string; operation?: string; latency_ms?: number }

export type ResearchView = {
  review_report?: { checkpoint: string; verdict: string; withheld?: boolean; findings?: string[]; correction?: string }[]
  progress?: ResearchProgressStep[]
  demo_again_eligible?: boolean
  source_binding?: { mode: 'LIVE' | 'SNAPSHOT'; release_sha256: string | null }
  waiting_for_authority?: boolean; retry_at?: string
  developments?: Development[]
  knowledge_commit?: 'COMMITTED' | 'CONFLICT' | 'WITHHELD' | null
  knowledge_proposal?: unknown

  scheduled?: boolean
  versions?: Record<string, unknown>
  historical_context_refs?: string[]
  final_brief_status?: 'PUBLISHED' | 'WITHHELD' | 'NOT_COMPOSED'
  publication_stopped_at?: 'ATTENTION'
  composition?: { composer_version: string; prompt_version: string; schema_version: string; fidelity_version: string; input_fingerprint: string; disposition: string; attempts: { attempt: number; operation_ref: string; provider?: string | null; model?: string | null; withholding_reason?: string | null; content?: unknown; fidelity?: { review_ref: string; version: string; reviewed_at: string; verdict: string; summary: string; objections: { severity: string; category: string; message: string; context_refs?: string[] }[] } | null }[] } | null
  final_publications?: { brief_id: string; title: string; published_at: string; need_version: number; current_need: boolean }[]
  rerun_of?: string | null
  rerun_eligible?: boolean
  resume_eligible?: boolean
  resumed_from?: string | null
  completed_steps?: number
  run_id: string; status: 'QUEUED' | 'RUNNING' | 'COMPLETED' | 'FAILED' | 'CANCELLED' | 'SUPERSEDED' | 'REVOKED'
  retention_until?: string | null
  canonical_ref: string; canonical_version: number
  usage: { cost_usd: number; reserved_cost_usd: number; model_calls: number; tool_calls: number; input_tokens: number; output_tokens: number; programme_actual_cost_usd?: number; programme_unresolved_cost_usd?: number; programme_unsettled_operation_count?: number }
  outcome?: { assessment: 'SUFFICIENT' | 'PARTIAL' | 'INCONCLUSIVE'; stop_reason: string; findings: { finding_ref: string; claim: string; uncertainty?: string | null }[]; unmet_requirements: string[]; limitations: string[] } | null
  briefing?: { title: string; summary: string; findings: { finding_ref: string; text: string; citation_observation_refs: string[] }[]; limitations: string[]; observed_through: string } | null
  observations: { snapshot?: { kind: string; release_sha256: string; version_id: string }; observation_ref: string; source_url: string; source_title?: string | null; retrieved_at: string; excerpt?: string | null; attribution_notice?: string | null; license_url?: string | null; source_mapping_url?: string | null; acquisition_origin?: 'INDEPENDENT_ORIGINAL' | 'CONTROLLED_FIXTURE' | null }[]
  evaluation?: { verdict: string; summary?: string; caveats?: string[]; criteria_version: string; evaluated_at: string; issues: { severity: 'CRITICAL' | 'MATERIAL' | 'CAVEAT'; message: string; finding_refs: string[]; observation_refs: string[] }[]; checkpoints: { name: string; status: string; summary: string; observation_refs: string[] }[] } | null
  publication: { eligible: boolean; disposition: 'NOT_EVALUATED' | 'PUBLISHED' | 'WITHHELD'; reason: string }
  events: { sequence: number; event_ref: string; occurred_at: string; actor: string; kind: string; summary: string; data: Record<string, unknown> }[]
  error?: string | null
}
export type ResearchAvailability = { available: boolean; run: ResearchView | null; briefs_available?: boolean; source_selection?: boolean; on_demand_run_id?: string | null }
export const activeResearch = (value?: ResearchView | null) => value?.status === 'QUEUED' || value?.status === 'RUNNING'
export const researchPath = (id: string) => `/api/v1/tracking/${encodeURIComponent(id)}/research`
export const readResearch = (id: string, token: string, signal: AbortSignal) => request<ResearchAvailability>(researchPath(id), token, undefined, signal)
export function safeSourceUrl(value: string): string | undefined {
  try { const url = new URL(value); return ['https:', 'http:'].includes(url.protocol) && !url.username && !url.password && url.hostname !== 'pib-snapshot.invalid' ? url.href : undefined } catch { return undefined }
}
