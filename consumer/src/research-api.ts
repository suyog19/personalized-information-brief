export type ResearchRun = {
  run_id: string
  status:
    | 'QUEUED'
    | 'RUNNING'
    | 'COMPLETED'
    | 'FAILED'
    | 'CANCELLED'
    | 'SUPERSEDED'
    | 'REVOKED'
  scheduled?: boolean
  rerun_eligible?: boolean
  waiting_for_authority?: boolean
  final_brief_status?: 'PUBLISHED' | 'WITHHELD' | 'NOT_COMPOSED'
  publication: {
    eligible: boolean
    disposition: 'NOT_EVALUATED' | 'PUBLISHED' | 'WITHHELD'
    reason: string
  }
  outcome?: {
    assessment: 'SUFFICIENT' | 'PARTIAL' | 'INCONCLUSIVE'
    unmet_requirements: string[]
    limitations: string[]
  } | null
}
export type ResearchAvailability = {
  available: boolean
  briefs_available?: boolean
  run: ResearchRun | null
}
export const active = (run?: ResearchRun | null) =>
  run?.status === 'QUEUED' || run?.status === 'RUNNING'
export const researchPath = (id: string) => `/api/v1/tracking/${id}/research`
export const briefPath = (id: string, brief?: string) =>
  `/api/v1/tracking/${id}/briefs${brief ? `/${brief}` : ''}`
export const briefUrl = (id: string, brief: string) =>
  `/following/${id}/briefs/${brief}`
export type BriefHeader = {
  brief_id: string
  title: string
  published_at: string
  evidence_cutoff: string
  retention_until: string
  need_version: number
  current_need: boolean
  assessment: 'SUFFICIENT' | 'PARTIAL' | 'INCONCLUSIVE'
}
export type BriefBlock = { text: string; finding_refs: string[] }
export type PublishedBrief = BriefHeader & {
  content: {
    title: string
    summary: BriefBlock
    explanation: BriefBlock[]
    findings: {
      finding_ref: string
      text: string
      citation_observation_refs: string[]
    }[]
    uncertainties: string[]
    limitations: string[]
    unresolved_requirements: string[]
  }
  sources: {
    observation_ref: string
    source_url: string
    source_title?: string | null
    retrieved_at: string
    attribution_notice?: string | null
    license_url?: string | null
    source_mapping_url?: string | null
  }[]
}
export function safeSourceUrl(value: string) {
  try {
    const url = new URL(value)
    return ['http:', 'https:'].includes(url.protocol) &&
      !url.username &&
      !url.password
      ? url.href
      : undefined
  } catch {
    return undefined
  }
}
