import { Fragment, useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import type { Answer, BriefHeader, ResearchAvailability, ResearchView, Tracking } from '../types'
import { ApiError } from '../api'
import { active, disposition, DISPOSITION_TEXT } from '../analysis/run-view-model'
import { when } from '../analysis/formatters'
import { describeError, routeHref, useAuth, useLoad } from '../hooks'
import { Badge, Callout, DispositionBadge, ErrorBox, Loading } from '../components/ui'
import { BriefFeedback, BriefView, WithheldDraftView } from '../components/BriefView'
import { BriefChecks, RelatedDocuments, TopicDocuments } from '../library/RequestLibrary'
import { LiveProgressPanel, RunAnalysis } from './RunAnalysis'
import { SourcesPane } from './SourcesPane'
import { legacyUrl } from '../config'

type Tab = 'brief' | 'analysis' | 'sources' | 'settings'
const TABS: { id: Tab; label: string }[] = [{ id: 'brief', label: 'Brief' }, { id: 'analysis', label: 'Run analysis' }, { id: 'sources', label: 'Sources' }, { id: 'settings', label: 'Request & settings' }]
const RUN_ID = /^res_[a-f0-9]{32}$/

function Clarification({ tracking, busy, onAnswer }: { tracking: Tracking; busy: boolean; onAnswer: (a: Answer) => void }) {
  const q = tracking.question!
  const [text, setText] = useState(''); const [picked, setPicked] = useState<string[]>([])
  const submit = (e: FormEvent) => { e.preventDefault(); if (text.trim()) onAnswer({ question_id: q.id, message: text }) }
  return <section className="narrow" aria-labelledby="q-h"><p className="note">One more detail</p><h1 id="q-h" tabIndex={-1}>{q.text}</h1>
    <div className="options">{q.options.map(o => q.multiple ?
      <label key={o.id} style={{ fontWeight: 400 }}><input type="checkbox" style={{ width: 'auto', minHeight: 0 }} disabled={busy} checked={picked.includes(o.id)} onChange={e => setPicked(e.target.checked ? [...picked, o.id] : picked.filter(x => x !== o.id))} /> {o.label}</label> :
      <button key={o.id} className="outline" disabled={busy} onClick={() => onAnswer({ question_id: q.id, option_id: o.id })}>{o.label}</button>)}</div>
    {q.multiple && <button disabled={busy || !picked.length} onClick={() => onAnswer({ question_id: q.id, option_ids: picked })}>Continue with selected</button>}
    {q.allow_text && <form onSubmit={submit}><label htmlFor="ans">{q.options.length ? 'Or answer in your own words' : 'Your answer'}</label>
      <textarea id="ans" rows={3} maxLength={8000} value={text} disabled={busy} required onChange={e => setText(e.target.value)} />
      <p><button disabled={busy || !text.trim()}>{busy ? 'Sending…' : 'Continue'}</button></p></form>}
    {q.allow_skip && <button className="quiet" disabled={busy} onClick={() => onAnswer({ question_id: q.id, skip: true })}>Skip for now</button>}
  </section>
}

// Offers only what the backend says is allowed. Starting research is a real, possibly charged, backend write.
function ResearchActions({ id, etag, avail, onChanged }: { id: string; etag?: string; avail: ResearchAvailability; onChanged: () => void }) {
  const { api, expire } = useAuth()
  const [confirm, setConfirm] = useState<'start' | 'rerun' | null>(null)
  const [mode, setMode] = useState<'LIVE' | 'SNAPSHOT'>('LIVE')
  const [busy, setBusy] = useState(false); const [error, setError] = useState('')
  const inFlight = useRef(false)
  const run = avail.run; const sel = avail.source_selection === true
  const terminal = !!run && ['COMPLETED', 'FAILED', 'CANCELLED', 'REVOKED'].includes(run.status)
  const canStart = avail.available && (!run || (!!run.scheduled && terminal) || (sel && run.status === 'SUPERSEDED'))
  const canRerun = avail.available && !!run && !run.scheduled && (run.rerun_eligible === true || sel && run.demo_again_eligible === true)
    && (run.status === 'COMPLETED' || run.status === 'FAILED' || sel && run.status === 'CANCELLED')
  async function go(kind: 'start' | 'rerun' | 'cancel') {
    if (inFlight.current) return
    inFlight.current = true; setBusy(true); setError('')
    try {
      if (kind === 'cancel') await api.cancelResearch(id, run!.run_id)
      else {
        if (!etag) throw new ApiError(409)
        const predecessor = avail.on_demand_run_id === undefined ? run?.run_id ?? null : avail.on_demand_run_id
        const body = sel ? { source_mode: mode, previous_run: predecessor } : kind === 'rerun' ? { rerun_of: run!.run_id } : {}
        await api.startResearch(id, etag, body)
      }
      setConfirm(null); onChanged()
    } catch (cause) {
      if (cause instanceof ApiError && cause.status === 401) expire(); else setError(describeError(cause))
    } finally { inFlight.current = false; setBusy(false) }
  }
  if (run && active(run)) return <div><button className="outline" disabled={busy} onClick={() => void go('cancel')}>Cancel research</button>{error && <p role="alert">{error}</p>}</div>
  if (!canStart && !canRerun) return !run && !avail.available ? <small>Research is unavailable under the current execution, source access or budget controls.</small> : null
  const kind = canRerun ? 'rerun' : 'start'
  return <div>
    {sel && <label style={{ margin: 0 }}>Research source <select aria-label="Research source" value={mode} disabled={busy} onChange={e => setMode(e.target.value as 'LIVE' | 'SNAPSHOT')} style={{ width: 'auto' }}>
      <option value="LIVE">Live Internet</option><option value="SNAPSHOT">Snapshot Library</option></select></label>}
    {confirm ? <Callout tone="caution" role="alert"><p style={{ marginTop: 0 }}><strong>This starts a real research run.</strong> It calls your configured model provider and may incur charges on your own provider account, within the demo's approved budget. Retained results are not changed.</p>
      <button disabled={busy || !etag} onClick={() => void go(confirm)}>{busy ? 'Starting…' : 'Yes, start research'}</button>{' '}<button className="quiet" disabled={busy} onClick={() => setConfirm(null)}>Not now</button></Callout> :
      <button className="outline" disabled={busy || !etag} onClick={() => setConfirm(kind)}>{kind === 'rerun' ? 'Research again' : 'Research now'}</button>}
    {error && <p role="alert">{error}</p>}
  </div>
}

function BriefTab({ id, pageLoading, pageError, onRetryBriefs, headline, selectedBrief, setSelectedBrief, page, brief, older, onOlder }: {
  id: string; pageLoading: boolean; pageError: string; onRetryBriefs: () => void; headline: ResearchView | null; selectedBrief: string | null; setSelectedBrief: (b: string) => void
  page: { briefs: BriefHeader[]; next_cursor: string | null } | null; brief: ReturnType<typeof useLoad<import('../types').FinalBrief>>; older: boolean; onOlder: () => void
}) {
  const { capabilities } = useAuth()
  const d = disposition(headline)
  // Display disposition (runtime status takes precedence, so it can read ACTIVE while the final brief is already
  // durably published) is kept apart from the recorded evidence about final publication.
  const recordsPublication = d.startsWith('PUBLISHED') || (!!headline && headline.final_brief_status === 'PUBLISHED' && headline.publication.disposition === 'PUBLISHED'
    && (headline.events.length === 0 || headline.events.some(e => e.kind === 'brief.publication.completed' && e.data?.disposition !== 'WITHHELD')))
  // "No final publication" is claimed only from an explicit not-composed/withheld composition record on a run that
  // ended normally (COMPLETED/FAILED). WITHHELD publication and revoked/superseded/cancelled states also describe
  // current availability, so they alone never prove a brief was never published.
  const recordsNoPublication = !!headline && !recordsPublication && (headline.status === 'COMPLETED' || headline.status === 'FAILED')
    && (headline.final_brief_status === 'NOT_COMPOSED' || headline.final_brief_status === 'WITHHELD')
  const published = recordsPublication
  const draft = d === 'FINAL_WITHHELD' ? headline?.withheld_draft : undefined
  return <div>
    {headline && !recordsPublication && brief.data?.current_need && (recordsNoPublication
      ? <Callout tone="caution"><p style={{ margin: 0 }}>The latest research run is <strong>{DISPOSITION_TEXT[d].label.toLowerCase()}</strong> and recorded no final publication, so the brief below is a saved publication and is not the result of this run.</p></Callout>
      : <Callout><p style={{ margin: 0 }}>Showing a saved publication. Its relationship to the latest run is not established by the available record.</p></Callout>)}
    {pageLoading && <Loading what="briefs" />}
    {pageError && <ErrorBox message={pageError} onRetry={onRetryBriefs} />}
    {!pageLoading && !pageError && !selectedBrief && published && <div className="reading"><h2 style={{ marginTop: 0 }}>Published, but no final brief can be listed</h2>
      <p>This run records a final publication, but the list of published briefs is currently empty. Try again shortly.</p></div>}
    {!pageLoading && !pageError && !selectedBrief && !published && !draft && <div className="reading"><h2 style={{ marginTop: 0 }}>{DISPOSITION_TEXT[d].label}</h2>
      {d === 'NOT_RESEARCHED' && <p>Research has not started for the current intent. Use <strong>Research now</strong> above when it is available.</p>}
      {d === 'ACTIVE' && <p>Research is in progress. The brief appears here only if it is published. Follow progress in Run analysis.</p>}
      {d === 'RESEARCH_WITHHELD' && <><p>A publication decision of WITHHELD was recorded for this run, so there is no published answer to read. The recorded reason:</p>{headline && <p className="utterance">{headline.publication.reason}</p>}<p className="note">See Run analysis for the independent review and the publication decision.</p></>}
      {d === 'FINAL_WITHHELD' && <p>The research was reviewed, but no faithful final brief could be published. The reviewed research is retained in Run analysis.</p>}
      {d === 'FAILED' && <p>Research failed for a technical reason. This does not mean a model gave a wrong answer.</p>}
      {d === 'COMPLETED_UNPUBLISHED' && <p>Research completed but was not published.</p>}
      {d === 'CANCELLED' && <p>Research was cancelled. Nothing was published.</p>}
      {d === 'SUPERSEDED' && <p>This research belongs to an earlier version of the request.</p>}
      {d === 'REVOKED' && <p>Access to this research has been revoked.</p>}
      {headline?.error && <p className="utterance">{headline.error}</p>}
    </div>}
    {page && (page.briefs.length > 1 || page.next_cursor || page.briefs.some(b => !b.current_need)) &&
      <details className="card" style={{ maxWidth: 820, margin: '0 auto 12px' }}><summary>Published briefs ({page.briefs.length}{page.next_cursor ? '+' : ''})</summary>
        <ol>{page.briefs.map(b => <li key={b.brief_id}><button className="quiet" aria-pressed={selectedBrief === b.brief_id} onClick={() => setSelectedBrief(b.brief_id)}>{b.title}</button>
          <small> {when(b.published_at)}{!b.current_need && ' · earlier version of this need'}</small></li>)}</ol>
        {page.next_cursor && <button className="outline" disabled={older} onClick={onOlder}>Show older briefs</button>}</details>}
    {selectedBrief && <>
      {!brief.data && !brief.error && <Loading what="brief" />}
      {brief.error && <>{published && <p>This run records a final publication, but the selected brief could not be loaded.</p>}<ErrorBox message={brief.error} onRetry={brief.reload} /></>}
      {brief.data && <>{capabilities.library && <BriefChecks key={`checks-${brief.data.brief_id}`} trackingId={id} briefId={brief.data.brief_id} />}
        <BriefView brief={brief.data} />
        {capabilities.library && <RelatedDocuments key={`related-${brief.data.brief_id}`} trackingId={id} briefId={brief.data.brief_id} findings={brief.data.content.findings} />}
        {brief.data.feedback_available && <BriefFeedback key={brief.data.brief_id} trackingId={id} briefId={brief.data.brief_id} />}
        <p className="note" style={{ maxWidth: 820, margin: '12px auto' }}>{legacyUrl ? <>Conversation about a brief is available in the <a href={legacyUrl} target="_blank" rel="noopener noreferrer">classic PIB app</a> (separate sign-in).</> : 'Conversation about a brief is not offered in this view.'}</p></>}
    </>}
    {draft && <WithheldDraftView draft={draft} />}
    {headline && <div style={{ maxWidth: 820, margin: '12px auto' }}><LiveProgressPanel run={headline} /></div>}
    {!!headline?.review_report?.length && <details className="card" open={!published} style={{ maxWidth: 820, margin: '12px auto' }}>
      <summary>Review report for the latest run</summary>
      <ol>{headline.review_report.map((check, index) => <li key={index}>
        <strong>{check.checkpoint}</strong> · {check.verdict.toLowerCase().replaceAll('_', ' ')}
        {check.withheld && ' · candidate withheld'}
        {check.correction && <small> · Correction {check.correction.toLowerCase()}</small>}
        {!!check.findings?.length && <small> · Findings: {check.findings.join(', ')}</small>}
      </li>)}</ol>
      <p>See Run analysis for the review details available to this account.</p>
    </details>}
  </div>
}

function SettingsTab({ tracking, id, editError, onChange, onRemoved }: {
  tracking: Tracking; id: string; editError: string; onChange: (message: string) => void; onRemoved: () => void
}) {
  const { api, capabilities, expire } = useAuth()
  const monitoring = useLoad(signal => api.monitoring(id, signal), [id, tracking.etag])
  const [editing, setEditing] = useState(false)
  const [change, setChange] = useState('')
  const [removing, setRemoving] = useState(false); const [busy, setBusy] = useState(false); const [error, setError] = useState('')
  async function remove() {
    setBusy(true); setError('')
    try { await api.remove(id); onRemoved() } catch (cause) {
      if (cause instanceof ApiError && cause.status === 401) expire(); else if (cause instanceof ApiError && cause.status === 404) onRemoved(); else setError(describeError(cause))
    } finally { setBusy(false) }
  }
  return <div className="narrow">
    <h2>Accepted understanding</h2>
    <div className="card"><h3 style={{ marginTop: 0 }}>{tracking.title}</h3><p className="utterance">{tracking.description}</p>
      {tracking.details?.length ? <dl className="facts">{tracking.details.map(d => <Fragment key={d.key}><dt>{d.label}</dt><dd>{d.value}</dd></Fragment>)}</dl> : null}
      {tracking.frequency_label && <p><strong>How often:</strong> {tracking.frequency_label}</p>}
      {tracking.unresolved_information?.length ? <><h3>Still unspecified</h3><ul>{tracking.unresolved_information.map((t, i) => <li key={i}>{t}</li>)}</ul></> : null}</div>
    {editError && <ErrorBox message={editError} />}
    {editing ? <form className="card intent-edit" onSubmit={event => {
      event.preventDefault()
      if (change.trim() && !capabilities.issue) onChange(change)
    }}>
      <h3>What would you like to change?</h3>
      <label htmlFor="intent-change">Describe the change to the accepted understanding above</label>
      <textarea id="intent-change" rows={4} maxLength={8000} required autoFocus value={change} onChange={event => setChange(event.target.value)} />
      {capabilities.issue && <p role="status">{capabilities.issue}</p>}
      <div className="toolbar">
        <button disabled={!change.trim() || !!capabilities.issue}>Save changes</button>
        <button type="button" className="quiet" onClick={() => { setEditing(false); setChange('') }}>Cancel</button>
      </div>
    </form> : tracking.etag && <button className="outline intent-edit" disabled={removing} onClick={() => setEditing(true)}>Edit intent</button>}
    {capabilities.library && <TopicDocuments trackingId={id} />}
    <h2>Monitoring</h2>
    {monitoring.loading && <Loading what="monitoring" />}{monitoring.error && <ErrorBox message={monitoring.error} onRetry={monitoring.reload} />}
    {monitoring.data && <div className="card"><p><strong>{monitoring.data.status.toLowerCase().replaceAll('_', ' ')}</strong></p><p>{monitoring.data.reason}</p>
      {monitoring.data.operator_enabled === false && <p className="note">Recurring monitoring is disabled by an administrator.</p>}
      {monitoring.data.next_investigation && <p className="note">Next investigation {when(monitoring.data.next_investigation)}</p>}
      {monitoring.data.history.length > 0 && <ul>{monitoring.data.history.map(h => <li key={h.investigation_id}>{when(h.due_at)} · {h.status.toLowerCase().replaceAll('_', ' ')} — {h.decision}</li>)}</ul>}
      <p className="note">Manage monitoring in the classic app{legacyUrl ? <> (<a href={legacyUrl} target="_blank" rel="noopener noreferrer">open</a>)</> : ''}.</p></div>}
    <h2>Remove this request</h2>
    {removing ? <Callout tone="caution" role="alert"><p style={{ marginTop: 0 }}>It will no longer appear in your list.</p><button className="danger" disabled={busy} onClick={() => void remove()}>{busy ? 'Removing…' : 'Remove'}</button>{' '}<button className="quiet" disabled={busy} onClick={() => setRemoving(false)}>Keep it</button></Callout> :
      <button className="outline" disabled={editing} onClick={() => setRemoving(true)}>Remove…</button>}
    {error && <p role="alert">{error}</p>}
  </div>
}

export function RequestDetail({ id, tab, runParam, go }: { id: string; tab: Tab; runParam: string; go: (url: string, replace?: boolean) => void }) {
  const { api, expire } = useAuth()
  const [busy, setBusy] = useState(false); const [actionError, setActionError] = useState('')
  const [editError, setEditError] = useState('')
  const [editing, setEditing] = useState(false)
  const [editAccepted, setEditAccepted] = useState(false)
  const edit = useRef<AbortController | null>(null)
  const tracking = useLoad(signal => api.read(id, signal), [id], t => t.state === 'working' && 1500)
  useEffect(() => () => edit.current?.abort(), [])

  async function change(message: string) {
    const etag = tracking.data?.etag
    if (!etag || edit.current) return
    const controller = new AbortController()
    edit.current = controller
    setEditing(true); setEditError(''); setActionError(''); setEditAccepted(false)
    try {
      await api.change(id, etag, message, controller.signal)
      if (controller.signal.aborted) return
      setEditAccepted(true)
      tracking.reload()
    } catch (cause) {
      if (controller.signal.aborted) return
      if (cause instanceof ApiError && cause.status === 401) { expire(); return }
      if (cause instanceof ApiError && (cause.status === 409 || cause.status === 412)) {
        setEditError('This request changed. Review the latest accepted understanding before editing again.')
      } else if (cause instanceof ApiError && cause.code === 'PROVIDER_CONFIGURATION_REQUIRED') {
        setEditError('Intent editing is unavailable. Configure an enabled model and provider credential in Administration.')
      } else if (cause instanceof ApiError && cause.status === 400) {
        setEditError('PIB could not accept that edit. Check your change and try again.')
      } else {
        setEditError('PIB could not confirm the edit. Check the current request before submitting again.')
      }
      tracking.reload()
    } finally {
      if (!controller.signal.aborted) { edit.current = null; setEditing(false) }
    }
  }

  async function answer(a: Answer) {
    if (busy) return
    setBusy(true); setActionError('')
    try { await api.respond(id, a); tracking.reload() } catch (cause) {
      if (cause instanceof ApiError && cause.status === 401) expire(); else setActionError(describeError(cause))
    } finally { setBusy(false) }
  }

  const t = tracking.data
  if (editing || t?.state === 'working') return <section role="status">
    <h1>{editing || editAccepted ? 'Updating your intent…' : 'Working on it…'}</h1>
    <p><span className="spinner" aria-hidden="true" /> You can leave this page open. It updates when ready.</p>
  </section>
  if (tracking.loading) return <Loading what="request" />
  if (tracking.error || !t) return <><p><a href={routeHref('/')} onClick={e => { e.preventDefault(); go('/') }}>‹ My requests</a></p><ErrorBox message={tracking.error || 'This is no longer available.'} onRetry={tracking.reload} /></>
  if (t.state === 'needs_input' && t.question) return <>
    {editAccepted && <p role="status">PIB needs a clarification to complete your edit.</p>}
    {actionError && <ErrorBox message={actionError} />}<Clarification key={t.question.id} tracking={t} busy={busy} onAnswer={a => void answer(a)} />
  </>
  if (t.state !== 'saved') return <section><h1>{editAccepted ? 'We couldn’t save this edit.' : 'We couldn’t save this.'}</h1>
    <p>Something went wrong. Please try again.</p><button onClick={() => go('/')}>Back to my requests</button></section>

  return <SavedRequest key={t.etag} id={id} tab={tab} runParam={runParam} go={go} tracking={t} editError={editError}
    editAccepted={editAccepted} onChange={message => void change(message)} />
}

function SavedRequest({ id, tab, runParam, go, tracking: t, editError, editAccepted, onChange }: {
  id: string; tab: Tab; runParam: string; go: (url: string, replace?: boolean) => void; tracking: Tracking
  editError: string; editAccepted: boolean; onChange: (message: string) => void
}) {
  const { api, capabilities, expire } = useAuth()
  const etag = t.etag
  const research = useLoad(signal => api.research(id, signal), [id, etag], v => v.run && active(v.run) ? 5000 : false)
  const selectedRun = RUN_ID.test(runParam) ? runParam : ''
  // Events, the independent evaluation and composition receipts exist only in the Workbench view. When the
  // account may read it, use it for the latest run too (no run_id), so Run analysis shows the full record.
  const wantBench = !!etag && capabilities.workbench
  const bench = useLoad(wantBench ? async signal => {
    const w = await api.workbench(id, etag!, selectedRun || undefined, signal)
    if (w.tracking_id !== id || (selectedRun && w.research?.run_id !== selectedRun)) throw new ApiError(404)
    return { lookup: selectedRun, workbench: w }
  } : null, [id, etag, selectedRun, wantBench])
  const [briefId, setBriefId] = useState<string | null>(null)
  const [olderPages, setOlderPages] = useState<{ briefs: BriefHeader[]; next: string | null } | null>(null)
  const [loadingOlder, setLoadingOlder] = useState(false)
  const briefsOn = research.data?.briefs_available === true
  const page = useLoad(briefsOn ? signal => api.briefs(id, undefined, signal) : null, [id, etag, briefsOn, research.data?.run?.run_id, research.data?.run?.status])
  useEffect(() => { setOlderPages(null); setBriefId(null) }, [id, etag, page.data])
  const allBriefs = page.data ? [...page.data.briefs, ...(olderPages?.briefs ?? [])] : []
  const chosen = briefId && allBriefs.some(b => b.brief_id === briefId) ? briefId : allBriefs.find(b => b.current_need)?.brief_id ?? null
  const selected = useLoad(chosen ? signal => api.brief(id, chosen, signal) : null, [id, chosen])
  const brief = { ...selected, data: selected.data?.brief_id === chosen ? selected.data : null }
  const cursor = olderPages ? olderPages.next : page.data?.next_cursor ?? null
  // briefs_available only says the feature is available; the list itself decides whether any brief exists.
  const hasBriefs = briefsOn && allBriefs.length > 0
  // Derived from missing data, not from page.loading (which lags one render behind): otherwise a published
  // request would flash a "no published answer" card between the research and brief-list reads.
  const briefsLoading = briefsOn && !page.data && !page.error
  // Do not render the claim graph until the published brief is known; otherwise the claim set would change under the reader.
  const briefPending = briefsOn && !page.error && !brief.error && !(page.data && !chosen) && !brief.data

  const latest = research.data?.run ?? null
  // Reduced owner view (detail=false) unless the Workbench record for this run was actually loaded.
  const currentBench = bench.data?.lookup === selectedRun ? bench.data?.workbench : null
  const shownRun = selectedRun || (wantBench && !bench.error) ? currentBench?.research ?? null : latest
  const detail = !!currentBench?.research && shownRun === currentBench.research
  const setTab = (next: Tab) => go(`/r/${id}?tab=${next}${selectedRun ? `&run=${selectedRun}` : ''}`)
  const [runInput, setRunInput] = useState(selectedRun); const [focusRef, setFocusRef] = useState<string | null>(null)

  const currentVersion = currentBench?.canonical.version ?? (latest?.status === 'SUPERSEDED' ? undefined : latest?.canonical_version) ?? allBriefs.find(b => b.current_need)?.need_version

  return <div>
    <nav className="crumbs" aria-label="Breadcrumb"><a href={routeHref('/')} onClick={e => { e.preventDefault(); go('/') }}>My requests</a> / <span aria-current="page">{t.title}</span></nav>
    <header style={{ margin: '8px 0 0' }}>
      <h1>{t.title}</h1>
      <p style={{ margin: '4px 0' }}>{research.data && !latest && hasBriefs ? <Badge tone="neutral">Earlier published brief · no retained research run</Badge> : research.data ? <DispositionBadge value={disposition(latest)} /> : research.loading ? <Badge tone="neutral">Checking status…</Badge> : <Badge tone="neutral">Saved request</Badge>}
        {latest?.source_binding && <>{' '}<Badge tone="neutral">{latest.source_binding.mode === 'SNAPSHOT' ? 'Snapshot Library (not live)' : 'Live Internet'}</Badge></>}</p>
      {editAccepted && <p role="status">Intent updated.</p>}
      {currentVersion !== undefined && <p className="note">Accepted intent version {currentVersion}</p>}
      {research.error && <ErrorBox message={research.error} onRetry={research.reload} />}
      {research.data && <ResearchActions id={id} etag={etag} avail={research.data} onChanged={research.reload} />}
    </header>
    <div className="tabs" role="tablist" aria-label="Request views">{TABS.map(x => <button key={x.id} role="tab" id={`tab-${x.id}`} aria-selected={tab === x.id} aria-controls="panel" onClick={() => setTab(x.id)}>{x.label}</button>)}</div>
    <div id="panel" role="tabpanel" aria-labelledby={`tab-${tab}`} className="fade-in" key={tab}>
      {tab === 'brief' && (research.loading || !research.data ? (research.error ? null : <Loading what="research status" />) :
        <BriefTab id={id} pageLoading={briefsLoading} pageError={briefsOn ? page.error : ''} onRetryBriefs={page.reload} headline={latest} selectedBrief={chosen} setSelectedBrief={setBriefId} page={page.data ? { briefs: allBriefs, next_cursor: cursor } : null}
          brief={brief} older={loadingOlder} onOlder={async () => { if (!cursor) return; setLoadingOlder(true)
            try { const more = await api.briefs(id, cursor); setOlderPages(p => ({ briefs: [...(p?.briefs ?? []), ...more.briefs], next: more.next_cursor })) } catch (c) { if (c instanceof ApiError && c.status === 401) expire() } finally { setLoadingOlder(false) } }} />)}
      {tab === 'analysis' && <>
        <form className="toolbar" onSubmit={e => { e.preventDefault(); const v = runInput.trim(); if (RUN_ID.test(v)) go(`/r/${id}?tab=analysis&run=${v}`) }}>
          <label htmlFor="run-id">Saved run ID</label><input id="run-id" style={{ width: 'min(100%, 340px)' }} value={runInput} onChange={e => setRunInput(e.target.value)} placeholder="res_… (optional)" pattern="res_[a-f0-9]{32}" />
          <button className="outline" disabled={!RUN_ID.test(runInput.trim())}>Open saved run</button>
          {selectedRun && <button type="button" className="quiet" onClick={() => { setRunInput(''); go(`/r/${id}?tab=analysis`) }}>Show latest attempt</button>}
        </form>
        {selectedRun && !capabilities.workbench && <Callout tone="caution"><p style={{ margin: 0 }}>Opening a specific saved run needs research-workbench access, which this account does not have. No other run is shown in its place.</p></Callout>}
        {wantBench && bench.loading && <Loading what="run record" />}
        {wantBench && bench.error && <ErrorBox message={selectedRun ? `The requested saved run is unavailable. No other attempt was substituted. (${bench.error})` : `The detailed run record could not be loaded (${bench.error}). Showing the reduced owner view instead.`} onRetry={bench.reload} />}
        {!selectedRun && !wantBench && research.loading && <Loading what="run" />}
        {shownRun ? <RunAnalysis run={shownRun} detail={detail} latestLabel={shownRun.status === 'SUPERSEDED' ? 'Research from an earlier intent version' : selectedRun ? 'Selected saved run' : 'Latest attempt'} onOpenSources={ref => { setFocusRef(ref ?? null); setTab('sources') }} /> :
          !selectedRun && research.data && <Callout><p style={{ margin: 0 }}>Research has not started, so there is no run to analyse.</p></Callout>}
      </>}
      {tab === 'sources' && (research.loading || briefPending ? <Loading what="sources" /> : <SourcesPane brief={brief.data}
        run={brief.data?.current_need === false && brief.data.need_version !== shownRun?.canonical_version ? null : shownRun} focusRef={focusRef} />)}
      {tab === 'settings' && <SettingsTab tracking={t} id={id} editError={editError} onChange={onChange} onRemoved={() => go('/')} />}
    </div>
  </div>
}
