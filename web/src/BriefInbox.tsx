import { useEffect, useRef, useState } from 'react'
import { ApiError, request } from './api'
import { safeSourceUrl } from './research-api'
import { BriefFeedback } from './BriefFeedback'
import { BriefConversation } from './BriefConversation'
import { RelatedDocuments } from './TopicDocuments'
import { BriefChecks } from './AssumptionWatch'

export type BriefHeader = {
  brief_id: string; title: string; published_at: string; evidence_cutoff: string
  retention_until: string; need_version: number; current_need: boolean
  assessment: 'SUFFICIENT' | 'PARTIAL' | 'INCONCLUSIVE'
}
type Block = { text: string; finding_refs: string[] }
export type FinalBrief = BriefHeader & {
  feedback_available?: boolean
  quotations?: { finding_ref: string; observation_ref: string; text: string;
    work_title: string; author: string | null; is_code: boolean }[]
  attention?: { importance: string; urgency: string; priority: string; rationale: string; personalization_influence: string } | null
  content: {
    title: string; summary: Block; explanation: Block[]
    findings: { finding_ref: string; text: string; citation_observation_refs: string[] }[]
    uncertainties: string[]; limitations: string[]; unresolved_requirements: string[]
  }
  sources: {
    snapshot?: { kind: string; release_sha256: string }; observation_ref: string; source_url: string; source_title?: string | null; retrieved_at: string
    attribution_notice?: string | null; license_url?: string | null; source_mapping_url?: string | null
  }[]
}
type BriefPage = { briefs: BriefHeader[]; next_cursor: string | null }
const path = (id: string) => `/api/v1/tracking/${encodeURIComponent(id)}/briefs`
const label = (assessment: BriefHeader['assessment']) => assessment === 'SUFFICIENT' ? 'What we found' :
  assessment === 'PARTIAL' ? 'Some questions remain' : 'We could not reach a conclusion'

export function BriefContent({ brief }: { brief: FinalBrief }) {
  function citations(refs: string[]) {
    return !!refs.length && <ul className="research-sources">{[...new Set(refs)].map(ref => {
      const source = brief.sources.find(item => item.observation_ref === ref)
      const url = source && safeSourceUrl(source.source_url)
      return <li key={ref}>{source && url ? <a href={url} target="_blank" rel="noopener noreferrer">
        {source.source_title || new URL(url).hostname}</a> : source?.snapshot ? `${source.source_title || 'Snapshot'} (local ${source.snapshot.kind} replay)` : 'Source unavailable'}</li>
    })}</ul>
  }
  function block(value: Block) {
    const refs = value.finding_refs.flatMap(ref => brief.content.findings.find(
      item => item.finding_ref === ref)?.citation_observation_refs || [])
    return <><p className="utterance">{value.text}</p>{citations(refs)}</>
  }
  return <article aria-label="Published brief" className="final-brief">
    <p role="status">{label(brief.assessment)}</p>
    {!brief.current_need && <p className="note">This brief answers an earlier version of this information need.</p>}
    <h3>{brief.content.title}</h3>
    <p><time dateTime={brief.published_at}>Published {new Date(brief.published_at).toLocaleString()}</time></p>
    {brief.attention && <details><summary>Why this brief was prioritized</summary>
      <p className="utterance">{brief.attention.rationale}</p>
      <p className="utterance">{brief.attention.personalization_influence}</p>
      <p className="utterance">{brief.attention.urgency}</p>
    </details>}
    <section aria-label="At a glance" className="brief-opening"><h4>At a glance</h4>
      {block(brief.content.summary)}</section>
    {([
      ['What remains uncertain', brief.content.uncertainties],
      ['Questions still unanswered', brief.content.unresolved_requirements],
    ] as const).map(([title, values]) => !!values.length && <section key={title}><h4>{title}</h4>
      <ul>{values.map((text, index) => <li key={index} className="utterance">{text}</li>)}</ul></section>)}
    {!!brief.content.findings.length && <section aria-label="What we found"><h4>What we found</h4>
      <ol className="research-findings">{brief.content.findings.map(item => <li key={item.finding_ref}>
        <p className="utterance">{item.text}</p>
        {brief.quotations?.filter(quote => quote.finding_ref === item.finding_ref).map((quote, index) =>
          <figure key={`${quote.observation_ref}-${index}`}>
            {quote.is_code ? <pre className="utterance"><code>{quote.text}</code></pre> :
              <blockquote className="utterance">{quote.text}</blockquote>}
            <figcaption>{quote.work_title}{quote.author ? ` by ${quote.author}` : ''}
              {citations([quote.observation_ref])}</figcaption>
          </figure>)}
        {citations(item.citation_observation_refs)}
      </li>)}</ol></section>}
    {!!brief.content.explanation.length && <section aria-label="More context"><h4>More context</h4>
      {brief.content.explanation.map((item, index) => <div key={index}>{block(item)}</div>)}</section>}
    {!!brief.content.limitations.length && <section><h4>Limitations</h4>
      <ul>{brief.content.limitations.map((text, index) => <li key={index} className="utterance">{text}</li>)}</ul></section>}
    <p className="note">Evidence checked through {new Date(brief.evidence_cutoff).toLocaleString()}.</p>
    {!!brief.sources.length && <section aria-label="Brief sources"><h4>Sources</h4>
      <ul className="research-sources">{brief.sources.map(source => {
        const url = safeSourceUrl(source.source_url)
        const license = source.license_url && safeSourceUrl(source.license_url)
        const mapping = source.source_mapping_url && safeSourceUrl(source.source_mapping_url)
        return <li key={source.observation_ref}>{url ? <a href={url} target="_blank" rel="noopener noreferrer">
          {source.source_title || new URL(url).hostname}</a> : source?.snapshot ? `${source.source_title || 'Snapshot'} (local ${source.snapshot.kind} replay)` : 'Source unavailable'}
          <small> Checked {new Date(source.retrieved_at).toLocaleString()}</small>
          {source.attribution_notice && <small className="utterance">{source.attribution_notice}</small>}
          {license && <small><a href={license} target="_blank" rel="noopener noreferrer">Source licence</a></small>}
          {mapping && <small>{source.snapshot ? `Original source (attribution only): ${mapping}` : <a href={mapping} target="_blank" rel="noopener noreferrer">Original source</a>}</small>}
        </li>
      })}</ul></section>}
  </article>
}

export function BriefInbox({ token, id, refreshKey, onExpired, library = false }: {
  token: string; id: string; refreshKey?: string; onExpired: () => void; library?: boolean
}) {
  const [page, setPage] = useState<BriefPage | null>(null)
  const [selected, setSelected] = useState('')
  const [brief, setBrief] = useState<FinalBrief | null>(null)
  const [error, setError] = useState('')
  const [reload, setReload] = useState(0)
  const [loadingMore, setLoadingMore] = useState(false)
  const expired = useRef(onExpired); expired.current = onExpired
  const moreController = useRef<AbortController | null>(null)
  useEffect(() => () => moreController.current?.abort(), [id, token])
  function failure(cause: unknown) {
    if (cause instanceof ApiError && cause.status === 401) expired.current()
    else setError(cause instanceof ApiError && cause.status === 404 ? 'This brief is no longer available.' :
      'Briefs could not be loaded. Try refreshing.')
  }
  useEffect(() => {
    const controller = new AbortController()
    moreController.current?.abort(); setLoadingMore(false)
    setPage(null); setBrief(null); setSelected(''); setError('')
    void request<BriefPage>(path(id), token, undefined, controller.signal).then(value => {
      if (controller.signal.aborted) return
      setPage(value)
      const saved = new URLSearchParams(location.search).get('brief')
      setSelected(saved && /^brf_[a-f0-9]{32}$/.test(saved) ? saved : value.briefs[0]?.brief_id || '')
    }).catch(cause => { if (!controller.signal.aborted) failure(cause) })
    return () => controller.abort()
  }, [id, token, refreshKey, reload])
  useEffect(() => {
    setBrief(null)
    if (!selected) return
    const controller = new AbortController()
    void request<FinalBrief>(`${path(id)}/${encodeURIComponent(selected)}`, token, undefined, controller.signal)
      .then(value => { if (!controller.signal.aborted) { setBrief(value); setError('') } })
      .catch(cause => { if (!controller.signal.aborted) failure(cause) })
    return () => controller.abort()
  }, [id, token, selected, reload])
  function choose(ref: string) {
    setError('')
    if (ref !== selected) { setBrief(null); setSelected(ref) }
    const url = new URL(location.href); url.searchParams.set('brief', ref)
    history.replaceState(null, '', url.pathname + url.search)
  }
  async function more() {
    if (!page?.next_cursor || loadingMore) return
    const controller = new AbortController(); moreController.current = controller
    setLoadingMore(true)
    try {
      const value = await request<BriefPage>(`${path(id)}?before=${encodeURIComponent(page.next_cursor)}`,
        token, undefined, controller.signal)
      if (!controller.signal.aborted) setPage(previous => ({ briefs: [...(previous?.briefs || []), ...value.briefs], next_cursor: value.next_cursor }))
    } catch (cause) { if (!controller.signal.aborted) failure(cause) }
    finally { if (!controller.signal.aborted) setLoadingMore(false) }
  }
  return <section id="brief-inbox" tabIndex={-1} aria-labelledby="brief-inbox-heading" className="brief-inbox">
    <h2 id="brief-inbox-heading">Your briefs</h2>
    {error ? <><p role="alert">{error}</p><button className="quiet" onClick={() => setReload(value => value + 1)}>Refresh briefs</button></> :
      !page ? <p role="status">Loading briefs…</p> : <>
        {!page.briefs.length && !selected && <p>{page.next_cursor ?
          'No available briefs were found here. You can check older briefs.' : 'No published briefs are available.'}</p>}
        {!!page.briefs.length && <>
          <h3>Latest brief</h3><button className="quiet" aria-pressed={selected === page.briefs[0].brief_id}
            onClick={() => choose(page.briefs[0].brief_id)}>{page.briefs[0].title}</button>
          {page.briefs.length > 1 && <details open={selected !== page.briefs[0].brief_id}><summary>Previous briefs</summary>
            <ol className="brief-history">{page.briefs.slice(1).map(item => <li key={item.brief_id}>
              <button className="quiet" aria-pressed={selected === item.brief_id} onClick={() => choose(item.brief_id)}>{item.title}</button>
              <time dateTime={item.published_at}>{new Date(item.published_at).toLocaleString()}</time>
              {!item.current_need && <small>Earlier version of this need</small>}
            </li>)}</ol></details>}
        </>}
        {page.next_cursor && <button className="quiet" disabled={loadingMore} onClick={() => void more()}>Show older briefs</button>}
        {selected && (brief ? <><BriefContent brief={brief} />
          {library && <BriefChecks key={`checks-${id}:${brief.brief_id}`} token={token} trackingId={id}
            briefId={brief.brief_id} onExpired={onExpired} />}
          {library && <RelatedDocuments key={`related-${id}:${brief.brief_id}`} token={token} trackingId={id}
            briefId={brief.brief_id} findings={brief.content.findings} onExpired={onExpired} />}
          <BriefConversation key={`${id}:${brief.brief_id}`} token={token} trackingId={id}
            briefId={brief.brief_id} onExpired={onExpired} />
          {brief.feedback_available && <BriefFeedback key={brief.brief_id} token={token} trackingId={id}
            briefId={brief.brief_id} onExpired={onExpired} />}</> : <p role="status">Loading selected brief…</p>)}
      </>}
  </section>
}
