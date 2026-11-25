import { useEffect, useMemo, useRef, useState } from 'react'
import { ApiError, request } from './api'
import { TraceArtifactPanel } from './TraceArtifactPanel'
import { actualCalls, attemptDuration, attemptUsage, captureLabel, humanize, latestOutcome,
  mergeEvents, money, projectCalls, settlement, settlementLabel, traceRoot } from './trace-model'
import type { TraceCall, TraceListing } from './trace-model'

export function explorerUrl(need = '', run = '', call = '', attempt = '') {
  const query = new URLSearchParams()
  if (need) query.set('need', need)
  if (run) query.set('run', run)
  if (call) query.set('call', call)
  if (attempt) query.set('attempt', attempt)
  return `/admin/executions${query.size ? `?${query}` : ''}`
}
type Props = { token: string; onExpired: () => void; location: string; navigate: (url: string, replace?: boolean) => void }
function Link({ url, navigate, children }: { url: string; navigate: Props['navigate']; children: React.ReactNode }) {
  return <a href={url} onClick={e => { if (!e.ctrlKey && !e.metaKey && !e.shiftKey && e.button === 0) { e.preventDefault(); navigate(url) } }}>{children}</a>
}
const timeLabel = (value?: string) => value && Number.isFinite(Date.parse(value)) ? new Date(value).toLocaleString() : 'Unknown'
function Financial({ listing, scopeLabel }: { listing: TraceListing; scopeLabel: string }) {
  return <section className="financial-summary" aria-label="Accounting and exposure">
    <h2>Accounting &amp; exposure</h2>
    <p>Accounting scope: {scopeLabel}.</p>
    <p className="financial-warning">Incomplete total. The previously reported USD 0.029060 presentation-settlement discrepancy is unresolved. Runtime aggregates exclude local-ledger settlements; the streams may overlap and are not added.</p>
    <div className="metric-grid">
      <div><span>Provider requests (REQUEST) · full filter</span><strong>{listing.totals?.provider_attempts ?? 'Unknown'}</strong></div>
      <div><span>Receipt reuses (REPLAYED) · full filter</span><strong>{listing.totals?.receipt_reuses ?? 'Unknown'}</strong></div>
      <div><span>Known input / output tokens · full filter</span><strong>{listing.totals?.known_provider_input_tokens ?? 'Unknown'} / {listing.totals?.known_provider_output_tokens ?? 'Unknown'}</strong></div>
      <div><span>Reasoning / Cache-read tokens · full filter</span><strong>{listing.totals?.known_reasoning_tokens ?? 'Unknown'} / {listing.totals?.known_cache_read_tokens ?? 'Unknown'}</strong></div>
      <div><span>Runtime ACCOUNTED · full filter</span><strong>{money(listing.totals?.known_settled_accounting_usd)}</strong></div>
      <div><span>Local ledger · loaded events only</span><strong>{money(settlement(listing.items, 'LOCAL_LEDGER_OUTCOME').value)}</strong></div>
      <div><span>Tariff estimates · full filter</span><strong>{money(listing.totals?.known_tariff_estimates_usd)}</strong></div>
      <div><span>Research + Tools settled · full filter</span><strong>{money(listing.financial?.research_run_ledger_including_tools?.known_settled_accounting_usd)}</strong></div>
      <div><span>Current known reservations · full filter</span><strong>{money(listing.financial?.summary.known_currently_reserved_usd)}</strong></div>
      <div><span>Known unresolved ceiling · full filter</span><strong>{money(listing.financial?.summary.known_unresolved_reservation_ceiling_usd)}</strong></div>
      <div><span>Unknown exposure events · full filter</span><strong>{listing.totals?.unknown_exposure_events ?? 'Unknown'}</strong></div>
    </div>
    <p>Settled accounting is not a provider invoice. Reservations are ceilings, not cost. Unknown values are never treated as zero. Local ledger cost basis is retained in lifecycle details.</p>
    <details><summary>Accounting sources and operation receipts</summary>
      <p>Server summaries cover the full API filter, independently of loaded event pages. These overlapping views must not be summed. Unknown reservation/exposure operation counts are included below.</p>
      <pre>{JSON.stringify({ trace_totals: listing.totals ?? null, financial: listing.financial ?? null }, null, 2)}</pre>
      {listing.financial?.more_operations && <p>Operation receipts are truncated by the server; narrow the run or information need. Server summary covers the full filter.</p>}
    </details>
  </section>
}
function CallFacts({ call, focus }: { call: TraceCall; focus?: TraceCall['attempts'][number] }) {
  const attempts = focus ? [focus] : call.attempts.filter(a => a.events.some(e => ['REQUEST', 'RESPONSE', 'NO_RESPONSE_RECEIVED'].includes(e.event.event)))
  const entries = focus?.events ?? call.events
  const latest = attempts.at(-1)
  const provider = [...entries].reverse().find(e => e.event.provider)?.event
  const usage = latest && attemptUsage(latest)
  return <dl className="call-facts">
    <div><dt>Provider / model</dt><dd>{provider?.provider ?? 'Unknown'} / {provider?.model ?? 'Unknown'}</dd></div>
    <div><dt>{focus ? 'Selected attempt outcome' : 'Latest observed outcome'}</dt><dd>{latestOutcome(entries)}</dd></div>
    <div><dt>Latest attempt tokens · input / output</dt><dd>{String(usage?.input_tokens ?? 'Unknown')} / {String(usage?.output_tokens ?? 'Unknown')}</dd></div>
    <div><dt>Latest attempt duration</dt><dd>{latest ? attemptDuration(latest) : 'Unknown'}</dd></div>
    <div><dt>Runtime known settlement subtotal · loaded</dt><dd>{settlementLabel(entries, 'ACCOUNTED')}</dd></div>
    <div><dt>Local ledger known subtotal · loaded</dt><dd>{settlementLabel(entries, 'LOCAL_LEDGER_OUTCOME')}</dd></div>
    <div><dt>Capture</dt><dd>{captureLabel(entries)}</dd></div>
  </dl>
}
export function ExecutionTraceAdmin({ token, onExpired, location: path, navigate }: Props) {
  const query = new URL(path, 'http://local').searchParams
  const need = query.get('need') ?? ''
  const run = query.get('run') ?? ''
  const callId = query.get('call') ?? ''
  const attempt = query.get('attempt') ?? ''
  const userId = query.get('user') ?? ''
  const recordUser = query.get('record_user') ?? ''
  const selectedUser = recordUser || userId
  const ownerConflict = Boolean(recordUser && userId && recordUser !== userId)
  const needSearch = query.get('q') ?? ''
  const scope = JSON.stringify([token, need, run, userId, recordUser, needSearch])
  const urlFor = (n = '', r = '', c = '', a = '', selectedOwner = recordUser) => {
    const url = new URL(explorerUrl(n, r, c, a), 'http://local')
    if (userId) url.searchParams.set('user', userId)
    if ((n || r) && selectedOwner) url.searchParams.set('record_user', selectedOwner)
    if (needSearch) url.searchParams.set('q', needSearch)
    if (r) for (const key of ['calls', 'capture', 'view']) {
      const value = query.get(key)
      if (value) url.searchParams.set(key, value)
    }
    return url.pathname + url.search
  }
  function parameters(after?: string) {
    const params = new URLSearchParams()
    if (need) params.set('tracking', need)
    if (run && run !== '*') params.set('run', run)
    if (selectedUser) params.set('user', selectedUser)
    if (needSearch) params.set('q', needSearch)
    if (!run) params.set('view', need ? 'journeys' : 'needs')
    if (after) params.set('after', after)
    return params
  }
  const [loadedScope, setLoadedScope] = useState('')
  const [listing, setListing] = useState<TraceListing | null>(null)
  const [error, setError] = useState('')
  const [denied, setDenied] = useState(false)
  const [busy, setBusy] = useState(false)
  const [reload, setReload] = useState(0)
  const search = run ? query.get('calls') ?? '' : needSearch
  const captureFilter = query.get('capture') === 'incomplete' ? 'incomplete' : 'all'
  const order = query.get('view') === 'time' ? 'time' : 'stage'
  function filter(key: string, value: string) {
    const url = new URL(path, 'http://local')
    if (value) url.searchParams.set(key, value); else url.searchParams.delete(key)
    if (key === 'user' || key === 'q') {
      for (const selection of ['need', 'run', 'call', 'attempt', 'calls', 'record_user']) url.searchParams.delete(selection)
    }
    navigate(url.pathname + url.search, true)
  }
  const [mode, setMode] = useState<'readable' | 'raw'>('readable')
  const [inspectOriginals, setInspectOriginals] = useState(false)
  const controller = useRef<AbortController | null>(null)
  const inFlight = useRef(false)
  const heading = useRef<HTMLHeadingElement>(null)
  const generation = useRef(0)
  function deny(cause: ApiError) {
    generation.current++; controller.current?.abort(); inFlight.current = false
    setListing(null); setInspectOriginals(false); setDenied(true); setBusy(false)
    setError('Execution records are unavailable or not authorized. Sensitive content has been cleared.')
    if (cause.status === 401) onExpired()
  }
  useEffect(() => {
    const active = new AbortController(); controller.current = active
    generation.current++; const lifetime = generation.current
    inFlight.current = true; setBusy(true); setListing(null); setLoadedScope(scope); setError(''); setDenied(false)
    if (ownerConflict) {
      inFlight.current = false; setBusy(false)
      setError('The selected record user conflicts with the User ID filter. Clear the filter or select an information need again.')
      return () => active.abort()
    }
    const params = parameters()
    void request<TraceListing>(`${traceRoot}${params.size ? `?${params}` : ''}`, token, undefined, active.signal)
      .then(value => { if (!active.signal.aborted && lifetime === generation.current) setListing({ ...value, items: mergeEvents([], value.items) }) })
      .catch(cause => {
        if (active.signal.aborted || lifetime !== generation.current) return
        if (cause instanceof ApiError && [401, 403, 404].includes(cause.status)) deny(cause)
        else setError(cause instanceof ApiError && cause.status === 400 ? 'Invalid filter. Enter an exact Platform User ID (not an email or owner hash); search is limited to 240 characters.' : 'Execution index unavailable. Refresh to retry; completeness is unknown.')
      }).finally(() => { if (!active.signal.aborted && lifetime === generation.current) { inFlight.current = false; setBusy(false) } })
    return () => { active.abort(); inFlight.current = false }
    // Read scope, not selected call or presentation mode, owns index requests.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token, scope, reload])
  useEffect(() => { setInspectOriginals(false); setMode('readable') }, [scope, callId, attempt])
  useEffect(() => { heading.current?.focus() }, [need, run, callId, attempt, token])
  async function more() {
    const active = controller.current
    if (!listing?.next || !active || active.signal.aborted || inFlight.current) return
    const cursor = listing.next; const lifetime = generation.current
    inFlight.current = true; setBusy(true); setError('')
    const params = parameters(cursor)
    try {
      const value = await request<TraceListing>(`${traceRoot}?${params}`, token, undefined, active.signal)
      if (!active.signal.aborted && lifetime === generation.current) {
        if (value.next === cursor) { setError('The index cursor did not advance. Refresh or narrow the filter.'); return }
        setListing(previous => ({ ...value, items: mergeEvents(previous?.items ?? [], value.items), cards: [...(previous?.cards ?? []), ...(value.cards ?? [])] }))
      }
    } catch (cause) {
      if (active.signal.aborted || lifetime !== generation.current) return
      if (cause instanceof ApiError && [401, 403, 404].includes(cause.status)) deny(cause)
      else setError('More records could not be loaded. Loaded records are retained; retry Load more.')
    } finally { if (!active.signal.aborted && lifetime === generation.current) { inFlight.current = false; setBusy(false) } }
  }
  const ambiguousOwner = Boolean(loadedScope === scope && listing?.ambiguous_owner && need && !selectedUser)
  const blockedSelection = ownerConflict || ambiguousOwner
  const activeListing = loadedScope === scope && !blockedSelection ? listing : null
  const events = useMemo(() => (activeListing?.items ?? []).filter(e => need === 'unbound' ? !e.tracking_ref : !need || e.tracking_ref === need), [activeListing, need])
  const calls = useMemo(() => projectCalls(events), [events])
  const selected = calls.find(c => c.key === callId)
  const selectedAttempt = attempt ? selected?.attempts.find(a => a.key === attempt) : [...(selected?.attempts ?? [])].reverse().find(a => a.events.some(e => ['REQUEST', 'RESPONSE'].includes(e.event.event))) ?? selected?.attempts.at(-1)
  const titleFor = (id: string) => id === 'unbound' ? 'Unbound executions' : activeListing?.cards?.find(c => (activeListing.view === 'journeys' || c.ref === id) && (!selectedUser || c.user_id === selectedUser))?.title || events.find(e => e.tracking_ref === id)?.title || `Information need · title unavailable (${id.slice(-8)})`
  const stageOrder = ['Intent Formation', 'Presentation', 'Planning', 'Research', 'Independent Review', 'Brief Composition / Fidelity', 'Knowledge', 'Unclassified']
  const stages = [...new Set(calls.map(c => c.stage))].sort((a, b) => stageOrder.indexOf(a) - stageOrder.indexOf(b))
  const filteredCalls = calls.filter(c => `${c.stage} ${c.purpose} ${c.events.map(e => `${e.event.provider ?? ''} ${e.event.model ?? ''} ${e.operation_ref}`).join(' ')}`.toLowerCase().includes(search.toLowerCase())
    && (captureFilter === 'all' || c.attempts.filter(a => a.events[0].attempt > 0 || a.events.some(e => ['REQUEST', 'RESPONSE'].includes(e.event.event))).some(a => !['REQUEST', 'RESPONSE'].every(kind => a.events.some(e => e.event.event === kind && e.event.capture_status === 'COMPLETE')))))
  return <section className="execution-explorer" aria-label="LLM Execution Explorer">
    <nav className="breadcrumbs" aria-label="Explorer breadcrumbs"><Link url={urlFor()} navigate={navigate}>Information needs</Link>
      {need && <> / <Link url={urlFor(need)} navigate={navigate}>{titleFor(need)}</Link></>}
      {run && <> / <Link url={urlFor(need, run)} navigate={navigate}>Journey</Link></>}{callId && ' / LLM call'}</nav>
    {(need || run) && <Link url={callId ? urlFor(need, run) : run ? urlFor(need) : urlFor()} navigate={navigate}>‹ Back to {callId ? 'journey' : run ? 'information need' : 'information needs'}</Link>}
    <h1 ref={heading} tabIndex={-1}>{callId ? 'LLM Call Inspector' : run ? 'Journey details' : need ? titleFor(need) : 'LLM Execution Explorer'}</h1>
    <p className="admin-subtitle">{callId ? 'Request and response, side by side. Formatting is a view; originals stay exact.' : run ? 'Follow logical calls across capabilities. Expand attempts to inspect retries and lifecycle events.' : 'Start with an information need, follow a journey, then inspect each LLM interaction.'}</p>
    <button className="quiet" disabled={busy} onClick={() => setReload(n => n + 1)}>Refresh execution records</button>

      {(!callId || blockedSelection) && <div className="explorer-toolbar"><label>{run ? 'Search calls' : 'Search information needs'}<input value={search} onChange={e => filter(run ? 'calls' : 'q', e.target.value)} placeholder={run ? 'Purpose, provider or model' : 'Title or technical reference'} type="search" /></label>
        <label>User ID<input aria-describedby="user-id-help" value={userId} onChange={e => filter('user', e.target.value)} placeholder="Optional Platform userId" /></label><button className="quiet" disabled={!userId} onClick={() => filter('user', '')}>Clear User ID</button>
        <button className="quiet" disabled={!search} onClick={() => filter(run ? 'calls' : 'q', '')}>Clear search</button>
        {run && <><label>View<select value={order} onChange={e => filter('view', e.target.value)}><option value="stage">By stage</option><option value="time">Chronological</option></select></label>
          <label>Capture filter<select value={captureFilter} onChange={e => filter('capture', e.target.value)}><option value="all">All calls</option><option value="incomplete">Incomplete or unknown capture</option></select></label></>}
      </div>}
    <p id="user-id-help">Exact Platform userId: an opaque identifier, not an email or internal owner hash. Blank selects all authorized users in this environment and tenant.</p>
    {recordUser && <p>Selected record user: {recordUser}</p>}
    {ambiguousOwner && <p role="alert">This reference matches multiple users. <Link url={urlFor()} navigate={navigate}>Choose an owner-specific information need</Link> or enter a User ID. No journey or original has been selected.</p>}
    {error && <p className="error" role="alert">{error}</p>}
    {busy && <p role="status">Loading execution records…</p>}
    {activeListing && !denied && <>
      <p className="index-scope" role="status">{run ? `${activeListing.items.length} lifecycle events loaded` : `${activeListing.cards?.length ?? 0} ${need ? 'journeys' : 'information needs'} loaded`} · {activeListing.next ? 'Partial index — more pages available' : 'All currently indexed pages loaded; capture completeness is not guaranteed'}.
        {' '}Index: {activeListing.completeness ?? 'Unknown'}. Capture failures observed in this process: {activeListing.capture_failure_count ?? 'Unknown'}.</p>
      {!run && <>
        <p>Newest recorded execution attempts first. Missing attempt-start time falls back to the first request, then first recorded lifecycle event. Publication status does not affect this order.</p>
        <div className="need-list">{activeListing.cards?.map(card => <article className="need-card" key={`${card.owner_scope}:${card.ref}`}>
          <h2><Link url={need ? urlFor(need, card.ref, '', '', card.user_id) : urlFor(card.ref, '*', '', '', card.user_id)} navigate={navigate}>{need ? `Journey - ${timeLabel(card.attempted_at)}` : card.ref === 'unbound' ? 'Unbound executions' : card.title || `Information need - title unavailable (${card.ref.slice(-8)})`}</Link></h2>
          <p>User ID: {card.user_id}</p>
          <p>Latest execution attempt: {timeLabel(card.attempted_at)} - {humanize(card.time_basis)}</p>
          {!need && <><p>{card.journeys} recorded {card.journeys === 1 ? 'journey' : 'journeys'}</p><Link url={urlFor(card.ref, '', '', '', card.user_id)} navigate={navigate}>Choose journeys</Link></>}
          {card.ref === 'unbound' && <p>No trustworthy information-need binding. Conversation or run identifiers have not been treated as canonical intent.</p>}
          <details><summary>Technical reference</summary><code>{card.ref}</code></details>
        </article>)}</div>
        {!activeListing.cards?.length && <p className="empty-state">No matching execution events found for these filters. Capture may be disabled, missing, retained elsewhere or unavailable. Review gaps below.</p>}
      </>}
      {run && !callId && <>
        <div className="journey-heading"><h2>{need ? titleFor(need) : 'Selected execution journey'}</h2><p>{calls.length} logical operations · {actualCalls(events)} observed provider calls · counts cover loaded events only.</p></div>
        {(order === 'time' ? ['Chronological calls'] : stages).map(stage => {
          const group = filteredCalls.filter(c => order === 'time' || c.stage === stage)
          return group.length ? <section className="journey-stage" key={stage}><h2>{stage} <span className="badge">{group.length}</span></h2>{group.map((call, i) => <article className="call-card" key={call.key}>
            <div className="card-title"><h3><Link url={urlFor(need, run, call.key)} navigate={navigate}>{call.stage === 'Unclassified' ? 'Unclassified call' : call.purpose} · {i + 1}</Link></h3><span className="badge">{actualCalls(call.events)} dispatches</span></div>
            <p className="call-purpose">{call.stage}</p><CallFacts call={call} />
            <details><summary>{call.attempts.length} attempt / lifecycle groups · inspect retries</summary>{call.attempts.map((a, index) => <div className="attempt-row" key={a.key}>
              <h4>{a.events[0].attempt === 0 ? 'Invocation / receipt reuse' : `Attempt ${a.events[0].attempt}`} · group {index + 1}</h4>
              <p>{latestOutcome(a.events)} · {attemptDuration(a)} · {captureLabel(a.events)}</p>
              <button className="quiet" onClick={() => { navigate(urlFor(need, run, call.key, a.key)) }}>Inspect attempt {index + 1}</button>
              <details><summary>Lifecycle events &amp; technical metadata</summary><pre>{JSON.stringify(a.events, null, 2)}</pre></details>
            </div>)}</details>
          </article>)}</section> : null
        })}
        {!filteredCalls.length && <p className="empty-state">No matching logical calls in the loaded index.</p>}
      </>}
      {callId && (!selected ? <p className="empty-state">This call is not in the loaded index. Load more pages below. It may also be unavailable or no longer retained; another call will not be substituted.</p> : <>
        <p className="eyebrow">{selected.stage}</p><h2>Purpose metadata: {selected.purpose}</h2>
        {selectedAttempt && <p className="selected-outcome">Selected attempt: <strong>{latestOutcome(selectedAttempt.events)}</strong> · {attemptDuration(selectedAttempt)} · {captureLabel(selectedAttempt.events)}</p>}
        <div className="explorer-toolbar"><label>Attempt / invocation<select value={selectedAttempt?.key ?? ''} onChange={e => { navigate(urlFor(need, run, callId, e.target.value)); setInspectOriginals(false) }}>
          {!selectedAttempt && <option value="">Requested attempt unavailable in loaded index</option>}
          {selected.attempts.map((a, i) => <option key={a.key} value={a.key}>Group {i + 1} · attempt {a.events[0].attempt} · {latestOutcome(a.events)}</option>)}
        </select></label><label>Presentation mode<select value={mode} onChange={e => setMode(e.target.value as 'readable' | 'raw')}><option value="readable">Readable</option><option value="raw">Raw</option></select></label></div>
        <p>Validation and review decisions appear only where recorded in lifecycle metadata or response content. Provider responses do not establish independent acceptance.</p>
        <details className="technical"><summary>Outcomes, usage, accounting, decisions &amp; technical metadata</summary><CallFacts call={selected} focus={selectedAttempt} /><pre>{JSON.stringify(selectedAttempt?.events, null, 2)}</pre></details>
        {!selectedAttempt && <p className="empty-state">The requested attempt is not in the loaded index. Load remaining pages; no other attempt will be substituted.</p>}
        {selectedAttempt && !inspectOriginals && <button onClick={() => setInspectOriginals(true)}>Load request and response originals</button>}
        {inspectOriginals && selectedAttempt && <div className="artifact-pair" key={JSON.stringify([need, run, userId, recordUser, needSearch, selectedAttempt.key])}>{(['Request', 'Response'] as const).map(kind => <TraceArtifactPanel key={kind} token={token} kind={kind} mode={mode}
          events={selectedAttempt.events.filter(e => e.event.event === kind.toUpperCase())} onDenied={deny} />)}</div>}
      </>)}
      {activeListing.next && <button disabled={busy} onClick={() => void more()}>{run ? 'Load more execution events' : need ? 'Load more journeys' : 'Load more information needs'}</button>}
      {!callId && <>
        <section aria-label="Capture gaps"><h2>Capture gaps</h2>{activeListing.gaps?.length ? activeListing.gaps.map(g => <div className="capture-gap" key={`${g.runtime_run_ref}:${g.operation_ref}`}><p>{g.status}</p><details><summary>Operation reference</summary><code>{g.runtime_run_ref} / {g.operation_ref}</code></details></div>) : <p>No gaps reported by this index. This does not prove complete capture.</p>}
          {activeListing.more_gaps && <p>More gaps exist than the server returned. Narrow the information need or run.</p>}</section>
        <Financial listing={activeListing} scopeLabel={need === 'unbound' ? 'Runs with selected unbound records; financial receipts cover those whole runs' : run && run !== '*' ? 'Selected server run' : need ? 'Selected information need' : 'All selected records'} />
      </>}
    </>}
  </section>
}
