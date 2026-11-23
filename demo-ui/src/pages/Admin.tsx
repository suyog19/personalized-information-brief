import { useMemo, useState } from 'react'
import type { TraceEvent, TraceListing } from '../types'
import { ApiError } from '../api'
import { loadedMetrics, mergeEvents } from '../analysis/trace-metrics'
import { UNKNOWN, num, usd } from '../analysis/formatters'
import { useAuth, useLoad } from '../hooks'
import { BarChart, Callout, ErrorBox, Loading, Tiles } from '../components/ui'
import { HistoricalEvidence } from './Evidence'
import { legacyAdminUrl } from '../config'

const ms = (v?: number) => (v === undefined ? UNKNOWN : `${Math.round(v).toLocaleString('en-US')} ms`)
const money = (m: { value: number | null; unknown: number }) => `${usd(m.value, 6)}${m.unknown ? ` · incomplete: ${m.unknown} unknown settlement(s)` : ''}`
const known = (v: unknown, digits = 6) => usd(typeof v === 'number' ? v : undefined, digits)

function Denied() {
  return <section className="narrow"><h1>Overall analysis</h1>
    <Callout tone="bad" role="alert"><p style={{ margin: 0 }}>Execution analysis is available only to administrators with trace access. No execution data has been requested or is shown.</p></Callout>
    <p className="note">Historical evaluation records are available to every signed-in user on the Evaluation evidence page.</p></section>
}

function Dashboard() {
  const { api, expire } = useAuth()
  const [runFilter, setRunFilter] = useState('')
  const [trackingFilter, setTrackingFilter] = useState('')
  const [applied, setApplied] = useState<{ run: string; tracking: string }>({ run: '', tracking: '' })
  const first = useLoad<TraceListing>(signal => {
    const p = new URLSearchParams()
    if (applied.run) p.set('run', applied.run)
    if (applied.tracking) p.set('tracking', applied.tracking)
    return api.traces(p, signal)
  }, [applied.run, applied.tracking])
  const [more, setMore] = useState<{ events: TraceEvent[]; listing: TraceListing } | null>(null)
  const [busy, setBusy] = useState(false); const [moreError, setMoreError] = useState(''); const [denied, setDenied] = useState(false)
  const listing = more?.listing ?? first.data
  const events = useMemo(() => first.data ? mergeEvents(first.data.items, more?.events ?? []) : [], [first.data, more])
  const m = useMemo(() => (listing ? loadedMetrics(listing, events) : null), [listing, events])

  async function loadMore() {
    const cursor = listing?.next
    if (!cursor || busy) return
    setBusy(true); setMoreError('')
    try {
      const params = new URLSearchParams({ after: cursor })
      if (applied.run) params.set('run', applied.run)
      if (applied.tracking) params.set('tracking', applied.tracking)
      const page = await api.traces(params)
      if (page.next === cursor) { setMoreError('The index cursor did not advance. Refresh to retry.'); return }
      setMore(prev => ({ events: mergeEvents(prev?.events ?? [], page.items), listing: page }))
    } catch (cause) {
      if (cause instanceof ApiError && cause.status === 401) expire()
      else if (cause instanceof ApiError && [403, 404].includes(cause.status)) { setDenied(true); setMore(null) } // clear protected data
      else setMoreError('More records could not be loaded. Loaded records are kept; retry.')
    } finally { setBusy(false) }
  }

  if (denied || (first.error && /not authorized|no longer available/.test(first.error))) return <Denied />
  return <div>
    <h1>Overall analysis</h1>
    <p className="note">Execution diagnostics from the authorized Admin trace index. Original prompts and responses are never shown here{legacyAdminUrl ? <>; <a href={legacyAdminUrl} target="_blank" rel="noopener noreferrer">investigate in the classic Execution Explorer</a> (separate sign-in)</> : ''}.</p>
    <form className="toolbar" onSubmit={e => { e.preventDefault(); setMore(null); setApplied({ run: runFilter.trim(), tracking: trackingFilter.trim() }) }}>
      <label htmlFor="filter-run">Run ID</label>
      <input id="filter-run" value={runFilter} onChange={e => setRunFilter(e.target.value)} placeholder="res_... or runtime run_id" style={{ width: 220 }} />
      <label htmlFor="filter-trk">Information Need ID</label>
      <input id="filter-trk" value={trackingFilter} onChange={e => setTrackingFilter(e.target.value)} placeholder="trk_..." style={{ width: 220 }} />
      <button className="outline" type="submit">Apply filter</button>
      {(applied.run || applied.tracking) && <button type="button" className="quiet" onClick={() => { setRunFilter(''); setTrackingFilter(''); setMore(null); setApplied({ run: '', tracking: '' }) }}>Clear</button>}
    </form>
    {first.loading && <Loading what="execution index" />}
    {first.error && <ErrorBox message={first.error} onRetry={first.reload} />}
    {listing && m && <>
      <Callout tone={m.capture.next ? 'caution' : 'neutral'} role="status"><p style={{ margin: 0 }}><strong>Data scope.</strong> Server totals cover the <strong>full API filter</strong> (all authorized records). Charts and counts marked <em>loaded</em> cover only the {m.loadedEvents.toLocaleString('en-US')} trace events loaded so far{m.capture.next ? ' — more pages are available, so loaded counts are partial' : '; all currently indexed pages are loaded, but capture completeness is not guaranteed'}.
        {!listing.settings.enabled && ' Trace capture is currently disabled; absence of events is not proof that no calls ran.'}</p></Callout>

      <h2>Execution activity</h2>
      <h3>Server full filter</h3>
      <Tiles tiles={[
        { label: 'Provider requests (server count)', value: num(listing.totals?.provider_attempts), note: 'Captured REQUEST events across the full filter' },
        { label: 'Receipt reuses (REPLAYED)', value: num(listing.totals?.receipt_reuses), note: 'Idempotent cache/receipt hits' },
        { label: 'Known provider input tokens', value: num(listing.totals?.known_provider_input_tokens), note: 'Full filter' },
        { label: 'Known provider output tokens', value: num(listing.totals?.known_provider_output_tokens), note: 'Full filter' },
        { label: 'Known reasoning tokens', value: num(listing.totals?.known_reasoning_tokens), note: 'Thinking / reasoning overhead' },
        { label: 'Known cache-read / write tokens', value: `${num(listing.totals?.known_cache_read_tokens)} / ${num(listing.totals?.known_cache_write_tokens)}`, note: 'Prompt cache efficiency' },
        { label: 'Admitted reservations ceiling', value: known(listing.totals?.admitted_reservations_usd), note: 'ATTEMPT_STARTED ceilings' },
        { label: 'Runtime ACCOUNTED', value: known(listing.totals?.known_settled_accounting_usd), note: 'Not a provider invoice' },
        { label: 'Current known reservations', value: known(listing.financial?.summary.known_currently_reserved_usd), note: 'Ceilings, not cost' },
        { label: 'Known unresolved ceiling', value: known(listing.financial?.summary.known_unresolved_reservation_ceiling_usd) },
        { label: 'Unknown-exposure events', value: num(listing.totals?.unknown_exposure_events), note: 'Unknown is never shown as zero' },
      ]} />
      <h3>Loaded pages only</h3>
      <Tiles tiles={[
        { label: 'Loaded trace events', value: num(m.loadedEvents) },
        { label: 'Captured requests (loaded)', value: num(m.requestAttempts), note: 'Distinct attempts with a REQUEST event' },
      ]} />

      <h2>Provider and stage activity</h2>
      <div className="two">
        <BarChart title="Captured requests by stage" scope={`Loaded trace pages only · ${m.requestAttempts} requests${m.capture.next ? ' · more pages available' : ''}`} bars={m.byStage} />
        <BarChart title="Captured requests by provider / model" scope={`Loaded trace pages only · ${m.requestAttempts} requests`} bars={m.byModel} />
      </div>
      <p className="note">Stage is the prompt family of each request. “Unclassified” is kept as its own group. Counts are captured events, not unique billable calls.</p>

      <h2>Observed attempt latency</h2>
      <div className="card">
        <p className="note"><strong>Question:</strong> how long do captured provider attempts take, and how skewed is the distribution? <strong>Live data</strong>, loaded trace pages only{m.capture.next ? ' — more pages exist, so this is a partial population' : ''}. Span = REQUEST to RESPONSE/NO_RESPONSE_RECEIVED of one attempt (events de-duplicated by id, paired by trace and attempt). It is observed request duration, not model inference time, stage time or full research runtime.</p>
        <Tiles tiles={[{ label: 'Valid attempts (n)', value: num(m.latency.n) }, { label: 'Missing / invalid pairs', value: num(m.latency.missingPairs), note: 'Excluded from the statistics below' }, { label: 'Median', value: ms(m.latency.medianMs) }, { label: 'P95', value: ms(m.latency.p95Ms), note: 'Linear interpolation on sorted valid spans' }, { label: 'Observed range', value: m.latency.n ? `${ms(m.latency.minMs)} – ${ms(m.latency.maxMs)}` : UNKNOWN }]} />
        <BarChart title="Attempt latency distribution" scope={`Loaded trace pages only · ${m.latency.n} valid attempts · fixed buckets, each [lower, upper) in seconds${m.capture.next ? ' · partial population' : ''}`} bars={m.latency.histogram.map(b => ({ label: b.label, value: b.count }))} />
        {m.latency.n > 0 && m.latency.n < 20 && <p className="note">Fewer than 20 valid attempts: percentiles are shown but are unstable.</p>}
        {m.latency.byModel.length > 0 && <div className="scroll-x"><table><caption className="sr-only">Observed latency by provider and model</caption><thead><tr><th>Provider / model</th><th>n</th><th>Median</th></tr></thead>
          <tbody>{m.latency.byModel.map(r => <tr key={r.label}><td>{r.label}</td><td>{r.n}</td><td>{ms(r.medianMs)}</td></tr>)}</tbody></table></div>}
        <p className="note">Subgroup percentiles are intentionally omitted (small samples). Different providers and models ran different work, so this table does not rank speed or quality.</p>
      </div>

      <h2>Token workload</h2>
      <div className="card">
        <p className="note"><strong>Question:</strong> how many input and output tokens did the captured attempts use, by prompt family? <strong>Live data</strong>, loaded trace pages only{m.capture.next ? ' (partial — more pages exist)' : ''}. One observation per attempt: the provider usage on its RESPONSE event. Cached and reasoning tokens are already inside the provider totals and are not added again. Attempts without usage figures are counted as incomplete and contribute no tokens (never zero). Token counts are not cost.</p>
        <Tiles tiles={[
          { label: 'Attempts recorded (loaded)', value: num(m.tokens.attempts) },
          { label: 'With complete token data', value: num(m.tokens.complete) },
          { label: 'Incomplete / unknown', value: num(m.tokens.incomplete), note: 'Excluded from token sums' },
          { label: 'Input tokens (complete attempts)', value: num(m.tokens.inputTokens) },
          { label: 'Output tokens (complete attempts)', value: num(m.tokens.outputTokens) },
        ]} />
        {m.tokens.responseWithoutRequest > 0 && <p className="note">{m.tokens.responseWithoutRequest} attempt(s) have a captured response but no captured request in the loaded data.</p>}
        <div className="two">
          <BarChart title="Input tokens by prompt family" scope={`Loaded trace pages only · ${m.tokens.complete} attempts with complete data`} bars={m.tokens.byStage.map(r => ({ label: r.label, value: r.inputTokens }))} />
          <BarChart title="Output tokens by prompt family" scope={`Loaded trace pages only · ${m.tokens.complete} attempts with complete data`} bars={m.tokens.byStage.map(r => ({ label: r.label, value: r.outputTokens }))} />
        </div>
        <div className="scroll-x"><table><caption className="sr-only">Token workload and data completeness by prompt family</caption>
          <thead><tr><th>Prompt family</th><th>Attempts</th><th>Complete</th><th>Incomplete</th><th>Input tokens</th><th>Output tokens</th></tr></thead>
          <tbody>{m.tokens.byStage.map(r => <tr key={r.label}><td>{r.label}</td><td>{r.attempts}</td><td>{r.complete}</td><td>{r.incomplete}</td><td>{num(r.inputTokens)}</td><td>{num(r.outputTokens)}</td></tr>)}</tbody></table></div>
        <p className="note">“Unclassified” holds prompt versions that match no known family. Families are distinct prompt identifiers with the version dropped (for example attention-proposal and attention-review are separate from research). The financial panels below are separate accounting streams.</p>
      </div>

      <h2>Accounting streams — not additive</h2>
      <Callout tone="caution"><p style={{ margin: 0 }}>These are separate streams that can overlap. They are not summed, are not a provider invoice, and an unknown value is never shown as zero. Reservations are limits, not spend.</p></Callout>
      <div className="grid">
        <div className="card"><strong>Runtime ACCOUNTED</strong><br /><small>Server full filter</small><p>{known(listing.totals?.known_settled_accounting_usd)}</p><small>Loaded-page subtotal: {money(m.runtimeAccounted)}</small></div>
        <div className="card"><strong>Local ledger</strong><br /><small>Loaded events only</small><p>{money(m.localLedger)}</p></div>
        <div className="card"><strong>Tariff estimates</strong><br /><small>Server full filter</small><p>{known(listing.totals?.known_tariff_estimates_usd)}</p></div>
        <div className="card"><strong>Reservations and unresolved ceiling</strong><br /><small>Server full filter</small>
          <p>Reserved {known(listing.financial?.summary.known_currently_reserved_usd)}<br />Unresolved ceiling {known(listing.financial?.summary.known_unresolved_reservation_ceiling_usd)}</p>
          <small>Operations with unknown reservation: {num(listing.financial?.summary.unknown_reserved_operations)} · unknown unresolved ceiling: {num(listing.financial?.summary.unknown_unresolved_ceiling_operations)}</small></div>
        <div className="card"><strong>Research + Paid Tools Ledger</strong><br /><small>Server full filter (pii.research_budget_operations)</small>
          <p>Settled {known(listing.financial?.research_run_ledger_including_tools?.known_settled_accounting_usd)}<br />Held ceiling {known(listing.financial?.research_run_ledger_including_tools?.held_reservation_ceiling_usd)}</p>
          <small>Reservations: {num(listing.financial?.research_run_ledger_including_tools?.model_and_tool_reservations)} · Unsettled: {num(listing.financial?.research_run_ledger_including_tools?.unsettled_reservations)}</small></div>
      </div>
      {!!listing.financial?.operations?.length && <details className="card" style={{ marginTop: 12 }}>
        <summary>Per-Operation Financial Breakdown ({listing.financial.operations.length}{listing.financial.more_operations ? '+' : ''})</summary>
        <div className="scroll-x"><table>
          <thead><tr><th>Run ID</th><th>Operation</th><th>Status</th><th>Attempts</th><th>Outcome</th><th>Currently reserved</th><th>Runtime settled</th><th>Research ledger settled</th></tr></thead>
          <tbody>{listing.financial.operations.map(op => <tr key={`${op.run_id}:${op.operation_ref}`}>
            <td><code>{op.run_id.slice(0, 22)}…</code></td><td><code>{op.operation_ref}</code></td><td>{op.status}</td><td>{op.attempts}</td>
            <td>{op.financial_outcome ?? UNKNOWN}</td><td>{known(op.currently_reserved_usd)}</td><td>{known(op.latest_attempt_settled_accounting_usd)}</td><td>{known(op.research_settled_accounting_usd)}</td>
          </tr>)}</tbody>
        </table></div>
      </details>}
      {listing.financial?.more_operations && <p className="note">Operation receipts are truncated by the server; the server summary still covers the full filter.</p>}

      {listing.operational_telemetry && <>
        <h2>Operational Telemetry &amp; OpenTelemetry GenAI Mapping (pii.audit)</h2>
        <BarChart title="Operational audit events by lifecycle kind" scope="Full filter in pii.audit"
          bars={listing.operational_telemetry.counts.map(c => ({ label: `${c.event_name} (${c.otel_span_name})`, value: c.count }))} />
      </>}

      <h2>Capture coverage</h2>
      <div className="scroll-x"><table><caption className="sr-only">Capture coverage</caption><tbody>
        <tr><th scope="row">Request/response pairs indexed complete (loaded)</th><td>{m.capture.pairsComplete} of {m.capture.pairsTotal}</td></tr>
        <tr><th scope="row">Capture gaps reported</th><td>{m.capture.gaps}{m.capture.moreGaps ? ' (more exist than returned)' : ''}</td></tr>
        <tr><th scope="row">Capture failures seen by this process</th><td>{m.capture.failures === null ? UNKNOWN : m.capture.failures}</td></tr>
        <tr><th scope="row">Index completeness</th><td>{m.capture.completeness}</td></tr>
        <tr><th scope="row">More pages</th><td>{m.capture.next ? 'Yes — loaded counts are partial' : 'No further pages'}</td></tr></tbody></table></div>
      <p className="note">No gaps reported does not prove complete capture.</p>
      {moreError && <ErrorBox message={moreError} />}
      {listing.next && <p><button className="outline" disabled={busy} onClick={() => void loadMore()}>{busy ? 'Loading…' : 'Load more trace events'}</button></p>}

      <h2>Publication outcomes</h2>
      <Callout><p style={{ margin: 0 }}><strong>Global publication funnel not available from authorized API data.</strong> The current APIs expose no complete, authorized cross-run outcome denominator, and trace events are not outcomes. A dated cohort example is shown below, labelled as historical.</p></Callout>
    </>}
    <HistoricalEvidence />
  </div>
}

export function Admin() {
  const { capabilities } = useAuth()
  return capabilities.admin && capabilities.trace ? <Dashboard /> : <Denied />
}
