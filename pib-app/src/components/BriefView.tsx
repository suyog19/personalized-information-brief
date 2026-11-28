import { useRef, useState } from 'react'
import type { FinalBrief, WithheldDraft } from '../types'
import { safeSourceUrl, hostOf, when } from '../analysis/formatters'
import { ApiError } from '../api'
import { useAuth } from '../hooks'
import { Badge, Callout } from './ui'

const ASSESSMENT = {
  SUFFICIENT: { tone: 'ok', text: 'Sufficient — supported within the stated scope' },
  PARTIAL: { tone: 'caution', text: 'Partial — some questions remain unanswered' },
  INCONCLUSIVE: { tone: 'caution', text: 'Inconclusive — no conclusion could be reached' },
} as const

function Cites({ brief, refs }: { brief: FinalBrief; refs: string[] }) {
  const unique = [...new Set(refs)]
  if (!unique.length) return null
  return <ul className="cites">{unique.map(ref => {
    const s = brief.sources.find(x => x.observation_ref === ref)
    const url = safeSourceUrl(s?.source_url)
    return <li key={ref}>{s && url ? <a href={url} target="_blank" rel="noopener noreferrer">{s.source_title || hostOf(url)}</a> : s?.snapshot ? `${s.source_title || 'Snapshot'} (local ${s.snapshot.kind} replay)` : 'Source unavailable'}</li>
  })}</ul>
}

export function BriefView({ brief }: { brief: FinalBrief }) {
  const a = ASSESSMENT[brief.assessment]; const c = brief.content
  const refsFor = (finding: string[]) => finding.flatMap(r => c.findings.find(f => f.finding_ref === r)?.citation_observation_refs ?? [])
  return <article className="reading" aria-label="Published brief">
    <p><Badge tone={a.tone}>{a.text}</Badge>{' '}{brief.current_need ? <Badge tone="neutral">Answers the current need</Badge> : <Badge tone="caution">Earlier version of this need</Badge>}</p>
    {!brief.current_need && <Callout tone="caution"><p>This brief answers an earlier version of this information need. It does not answer the current one.</p></Callout>}
    <h1>{c.title}</h1>
    <p className="note">Published {when(brief.published_at)} · evidence checked through {when(brief.evidence_cutoff)}</p>
    {brief.attention && <details><summary>Why this brief was prioritized</summary>
      <p className="utterance">{brief.attention.rationale}</p>
      <p className="utterance">{brief.attention.personalization_influence}</p>
      <p className="utterance">{brief.attention.urgency}</p>
    </details>}
    <section aria-label="At a glance"><h2>At a glance</h2>
      <p className="glance utterance">{c.summary.text}</p><Cites brief={brief} refs={refsFor(c.summary.finding_refs)} /></section>
    {[['What remains uncertain', c.uncertainties], ['Questions still unanswered', c.unresolved_requirements]].map(([title, items]) => (items as string[]).length > 0 &&
      <section key={title as string}><h2>{title as string}</h2><ul>{(items as string[]).map((t, i) => <li key={i} className="utterance">{t}</li>)}</ul></section>)}
    {c.findings.length > 0 && <section aria-label="What we found"><h2>What we found</h2>
      <ol>{c.findings.map(f => <li key={f.finding_ref}><span className="utterance">{f.text}</span>
        {brief.quotations?.filter(quote => quote.finding_ref === f.finding_ref).map((quote, index) => (
          <figure key={quote.observation_ref + '-' + index}>
            {quote.is_code ? <pre className="utterance"><code>{quote.text}</code></pre> : <blockquote className="utterance">{quote.text}</blockquote>}
            <figcaption>{quote.work_title}{quote.author ? ' by ' + quote.author : ''}
              <Cites brief={brief} refs={[quote.observation_ref]} />
            </figcaption>
          </figure>
        ))}
        <Cites brief={brief} refs={f.citation_observation_refs} /></li>)}</ol></section>}
    {c.explanation.length > 0 && <section aria-label="More context"><h2>Context</h2>{c.explanation.map((b, i) => <div key={i}><p className="utterance">{b.text}</p><Cites brief={brief} refs={refsFor(b.finding_refs)} /></div>)}</section>}
    {c.limitations.length > 0 && <section><h2>Limitations</h2><ul>{c.limitations.map((t, i) => <li key={i} className="utterance">{t}</li>)}</ul></section>}
    {brief.sources.length > 0 && <section aria-label="Brief sources"><h2>Sources</h2><ul>{brief.sources.map(s => { const url = safeSourceUrl(s.source_url); const lic = safeSourceUrl(s.license_url); const map = safeSourceUrl(s.source_mapping_url)
      return <li key={s.observation_ref}>{url ? <a href={url} target="_blank" rel="noopener noreferrer">{s.source_title || hostOf(url)}</a> : s.snapshot ? `${s.source_title || 'Snapshot'} (local ${s.snapshot.kind} replay)` : 'Source unavailable'}
        <small> · checked {when(s.retrieved_at)}</small>{s.attribution_notice && <small className="utterance"> · {s.attribution_notice}</small>}
        {lic && <small> · <a href={lic} target="_blank" rel="noopener noreferrer">Licence</a></small>}
        {map && !s.snapshot && <small> · <a href={map} target="_blank" rel="noopener noreferrer">Original</a></small>}
        {map && s.snapshot && <small> · Original source (attribution only): {map}</small>}</li> })}</ul></section>}
  </article>
}

export function WithheldDraftView({ draft }: { draft: WithheldDraft }) {
  const sections = [
    { heading: 'Proposed findings', items: draft.findings },
    { heading: 'Context', items: draft.explanation },
    { heading: 'Uncertainties', items: draft.uncertainties },
    { heading: 'Limitations', items: draft.limitations },
    { heading: 'Unanswered questions', items: draft.unresolved_requirements },
  ]
  return <article className="reading" aria-label="Withheld draft">
    <p><Badge tone="caution">Withheld draft</Badge></p>
    <p className="note">Brief Fidelity rejected this draft. Publication was withheld.</p>
    <h2 className="utterance">{draft.title}</h2>
    <p className="glance utterance">{draft.summary}</p>
    {sections.map(({ heading, items }) => items.length > 0 &&
      <section key={heading}><h3>{heading}</h3>
        <ul>{items.map((text, index) => <li key={index} className="utterance">{text}</li>)}</ul>
      </section>)}
  </article>
}

// Feedback uses the existing idempotent endpoint; the key is stable across retries of the same payload.
export function BriefFeedback({ trackingId, briefId }: { trackingId: string; briefId: string }) {
  const { session, expire } = useAuth()
  const [kind, setKind] = useState('RELEVANCE'); const [text, setText] = useState('')
  const [busy, setBusy] = useState(false); const [status, setStatus] = useState('')
  const op = useRef({ payload: '', key: '' })
  async function submit() {
    setBusy(true); setStatus('')
    const payload = JSON.stringify([trackingId, briefId, kind, text])
    if (op.current.payload !== payload) op.current = { payload, key: crypto.randomUUID() }
    try {
      const response = await fetch(`/api/v1/tracking/${encodeURIComponent(trackingId)}/briefs/${encodeURIComponent(briefId)}/feedback`, {
        method: 'POST', cache: 'no-store', credentials: 'omit',
        headers: { Authorization: `Bearer ${session.accessToken}`, 'Content-Type': 'application/json' },
        body: JSON.stringify({ idempotency_key: op.current.key, kind, expression: text, scope: 'BRIEF' }),
      })
      if (response.status === 401) { expire(); return }
      if (!response.ok) throw new ApiError(response.status)
      setStatus('Feedback recorded.'); setText(''); op.current.payload = ''
    } catch { setStatus('Feedback could not be confirmed. You can retry.') } finally { setBusy(false) }
  }
  return <section className="card" aria-label="Brief feedback" style={{ maxWidth: 820, margin: '16px auto' }}>
    <h2 style={{ marginTop: 0 }}>Feedback on this brief</h2>
    <label htmlFor="fb-kind">Type</label>
    <select id="fb-kind" value={kind} disabled={busy} onChange={e => setKind(e.target.value)}><option value="RELEVANCE">Relevance</option><option value="USEFULNESS">Usefulness</option><option value="CORRECTNESS">Correctness</option></select>
    <label htmlFor="fb-text">Your feedback</label>
    <textarea id="fb-text" rows={3} maxLength={2000} value={text} disabled={busy} onChange={e => setText(e.target.value)} />
    <p><button disabled={busy || !text.trim()} onClick={() => void submit()}>{busy ? 'Saving…' : 'Send feedback'}</button></p>
    {status && <p role="status">{status}</p>}
  </section>
}
