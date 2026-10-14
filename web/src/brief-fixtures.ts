// Unpaid Development UI fixture; no real semantic-quality claim.
import type { FinalBrief } from './BriefInbox'

export const finalBriefFixture: FinalBrief = {
  brief_id: 'brf_' + 'a'.repeat(32), title: 'Study result', published_at: '2026-10-14T05:00:00Z',
  evidence_cutoff: '2026-10-14T04:00:00Z', retention_until: '2026-10-15T04:00:00Z',
  need_version: 2, current_need: true, assessment: 'PARTIAL',
  content: {
    title: 'Study result', summary: { text: 'The sample measured 42.', finding_refs: ['finding:1'] },
    findings: [{ finding_ref: 'finding:1', text: 'Measured 42 in this sample.', citation_observation_refs: ['source:1'] }],
    explanation: [], uncertainties: ['Other populations were not studied.'],
    limitations: ['Small sample.'], unresolved_requirements: ['The requested geography remains unstudied.'],
  },
  sources: [{ observation_ref: 'source:1', source_title: 'Original study', source_url: 'https://example.org/study',
    retrieved_at: '2026-10-14T04:00:00Z', attribution_notice: 'Example licence attribution.', license_url: 'https://example.org/license' }],
}
