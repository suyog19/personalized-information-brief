import { useMemo, useState } from 'react'
import type { FinalBrief, ResearchView } from '../types'
import type { ClaimInput, SourceInput } from '../analysis/evidence-graph-model'
import { disposition } from '../analysis/run-view-model'
import { Callout } from '../components/ui'
import { EvidenceExplorer } from '../components/EvidenceGraph'

type Basis = 'brief' | 'run'

// Claims come from a published brief or from the run's own briefing. A withheld proposal is never used as a claim set.
export function SourcesPane({ brief, run, focusRef }: { brief: FinalBrief | null; run: ResearchView | null; focusRef?: string | null }) {
  const runDeliverable = !!run?.briefing && (disposition(run) === 'PUBLISHED_SUFFICIENT' || disposition(run) === 'PUBLISHED_PARTIAL' || disposition(run) === 'PUBLISHED_INCONCLUSIVE')
  const available: Basis[] = [...(brief ? ['brief' as const] : []), ...(runDeliverable ? ['run' as const] : [])]
  const [chosen, setChosen] = useState<Basis | null>(null)
  const basis = chosen && available.includes(chosen) ? chosen : available[0]
  const { claims, sources } = useMemo(() => {
    if (basis === 'brief' && brief) return {
      claims: brief.content.findings.map(f => ({ ref: f.finding_ref, text: f.text, citations: f.citation_observation_refs })) as ClaimInput[],
      sources: brief.sources.map(s => ({ ref: s.observation_ref, title: s.source_title, url: s.source_url, retrievedAt: s.retrieved_at, attribution: s.attribution_notice, snapshotKind: s.snapshot?.kind })) as SourceInput[],
    }
    if (basis === 'run' && run?.briefing) return {
      claims: run.briefing.findings.map(f => ({ ref: f.finding_ref, text: f.text, citations: f.citation_observation_refs })) as ClaimInput[],
      sources: run.observations.map(o => ({ ref: o.observation_ref, title: o.source_title, url: o.source_url, retrievedAt: o.retrieved_at, excerpt: o.excerpt, attribution: o.attribution_notice, snapshotKind: o.snapshot?.kind })) as SourceInput[],
    }
    return { claims: [] as ClaimInput[], sources: [] as SourceInput[] }
  }, [basis, brief, run])

  if (!basis) {
    const observed = run?.observations ?? []
    return <div>
      <h2>Sources and claims</h2>
      <Callout tone="neutral"><p style={{ margin: 0 }}>There is no published answer to link claims to for this request, so no claim graph is shown. A withheld research proposal is not displayed as a published result.</p></Callout>
      {observed.length > 0 && <><h3>Observations inspected during research</h3>
        <p className="note">These were read during the run. They are not a published answer, and no claim links are drawn.</p>
        <ul>{observed.map(o => <li key={o.observation_ref}>{o.source_title || 'Inspected source'}{o.snapshot ? ` (local ${o.snapshot.kind} replay)` : ''}</li>)}</ul></>}
    </div>
  }
  return <div>
    <h2>Sources and claims</h2>
    {basis === 'brief' && brief?.current_need === false && <p className="note">Selected brief from earlier intent version {brief.need_version}.</p>}
    {available.length > 1 && <div className="toolbar" role="group" aria-label="Claim basis">
      <button className={basis === 'brief' ? '' : 'outline'} aria-pressed={basis === 'brief'} onClick={() => setChosen('brief')}>Published brief</button>
      <button className={basis === 'run' ? '' : 'outline'} aria-pressed={basis === 'run'} onClick={() => setChosen('run')}>Research run</button></div>}
    <p className="note">{basis === 'brief' ? 'Claims and sources from the selected published brief.' : 'Claims from the run briefing and the observations it inspected.'}</p>
    <EvidenceExplorer claims={claims} sources={sources} focusSourceRef={focusRef} />
  </div>
}
