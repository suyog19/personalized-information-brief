import { useMemo, useState } from 'react'
import type { RunOutcomeListing, TraceEvent, TraceListing } from '../types'
import { ApiError } from '../api'
import { loadedMetrics, mergeEvents } from '../analysis/trace-metrics'
import { UNKNOWN, num, usd } from '../analysis/formatters'
import { useAuth, useLoad } from '../hooks'
import { Callout, ErrorBox, Loading, Tiles } from '../components/ui'
import { ColumnChart, InlineBar } from '../components/charts'
import { ContextGrowthPanel, OutcomesPanel, Panel, RunsPanel, StageBreakdownPanel } from './RunOutcomes'
import { OUTCOME_TEXT, SELF_GENERATED, costEfficiency, healthRates, shortDate, topicOf, topics } from '../analysis/run-outcomes'

const ms = (v?: number) => (v === undefined ? UNKNOWN : `${Math.round(v).toLocaleString('en-US')} ms`)
const money = (m: { value: number | null; unknown: number }) => `${usd(m.value, 6)}${m.unknown ? ` · incomplete: ${m.unknown} unknown settlement(s)` : ''}`
const known = (v: unknown, digits = 6) => usd(typeof v === 'number' ? v : undefined, digits)
const ratio = (part: unknown, whole: unknown) => (typeof part === 'number' && typeof whole === 'number' && whole > 0 ? `${((part / whole) * 100).toFixed(2)}%` : UNKNOWN)
const spendRatio = (limit: unknown, spent: unknown) => (typeof limit === 'number' && typeof spent === 'number' && spent > 0 ? `About ${Math.round(limit / spent)}× actual model spend; limits, not money spent` : 'Limits, not money spent')

function Denied() {
  return <section className="narrow"><h1>Overall analysis</h1>
    <Callout tone="bad" role="alert"><p style={{ margin: 0 }}>Execution analysis is available only to administrators with trace access. No execution data has been requested or is shown.</p></Callout></section>
}

function Dashboard() {
  const { api, expire } = useAuth()
  // One selection drives every section: run panels filter locally, trace panels ask the server.
  const [sel, setSel] = useState<{ topic: string; run: string }>({ topic: '', run: '' })
  const applied = sel.run ? { run: sel.run, tracking: '' } : { run: '', tracking: sel.topic }
  const outcomes = useLoad<RunOutcomeListing>(signal => api.traceOutcomes(new URLSearchParams(), signal), [])
  const allRuns = useMemo(() => outcomes.data?.items ?? [], [outcomes.data])
  const topicList = useMemo(() => topics(allRuns), [allRuns])
  const duplicateTitles = useMemo(() => new Set(topicList.map(t => t.title).filter((t, i, all) => all.indexOf(t) !== i)), [topicList])
  const topicRuns = useMemo(() => allRuns.filter(i => !sel.topic || i.tracking_ref === sel.topic), [allRuns, sel.topic])
  const selectedRuns = useMemo(() => topicRuns.filter(i => !sel.run || i.research_run_ref === sel.run), [topicRuns, sel.run])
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
  const eff = useMemo(() => costEfficiency(selectedRuns), [selectedRuns])
  const rates = useMemo(() => healthRates(listing?.operational_telemetry?.counts ?? []), [listing])
  const choose = (next: { topic: string; run: string }) => { setMore(null); setSel(next) }
  const selectRun = (run: string) => choose({ topic: allRuns.find(i => i.research_run_ref === run)?.tracking_ref ?? '', run })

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
  const topicLabel = (t: { ref: string; title: string; runs: number }) => `${t.title}${duplicateTitles.has(t.title) ? ` · ${t.ref.slice(0, 12)}` : ''} (${t.runs} run${t.runs === 1 ? '' : 's'})`
  return <div className="overall">
    <h1>Overall analysis</h1>
    <p className="note">Runs, context growth and outcomes come from each run's runtime record. Model execution, cost and telemetry come from the authorized trace index; open the LLM Execution Explorer to inspect captured payloads.</p>
    <form className="toolbar selection" aria-label="Selection" onSubmit={e => e.preventDefault()}>
      <label htmlFor="sel-topic">Topic</label>
      <select id="sel-topic" value={sel.topic} onChange={e => choose({ topic: e.target.value, run: '' })}>
        <option value="">All topics ({allRuns.length} runs)</option>
        {topicList.map(t => <option key={t.ref} value={t.ref}>{topicLabel(t)}</option>)}
      </select>
      <label htmlFor="sel-run">Run</label>
      <select id="sel-run" value={sel.run} onChange={e => choose({ topic: sel.topic, run: e.target.value })}>
        <option value="">{sel.topic ? 'All runs of this topic' : 'All runs'}</option>
        {topicRuns.map(i => <option key={i.research_run_ref} value={i.research_run_ref}>{sel.topic ? '' : `${topicOf(i)} · `}{shortDate(i.created_at)} · {OUTCOME_TEXT[i.outcome].label}</option>)}
      </select>
      {(sel.topic || sel.run) && <button type="button" className="quiet" onClick={() => choose({ topic: '', run: '' })}>Clear selection</button>}
    </form>
    {sel.run && <p className="note">Showing one run: <code>{sel.run}</code></p>}

    {outcomes.loading && <Loading what="runs" />}
    {outcomes.error && <ErrorBox message={`Runs could not be loaded. ${outcomes.error}`} onRetry={outcomes.reload} />}
    {outcomes.data && <>
      <RunsPanel items={selectedRuns} more={outcomes.data.more} onSelectRun={selectRun} />
      <ContextGrowthPanel items={selectedRuns} />
      <StageBreakdownPanel items={selectedRuns} />
      <OutcomesPanel items={selectedRuns} />
    </>}

    {first.loading && <Loading what="execution index" />}
    {first.error && <ErrorBox message={first.error} onRetry={first.reload} />}
    {listing && m && <>
      <Panel id="exec-h" title="Model execution" purpose="Is the trace index capturing the calls, and how long do provider calls take? Token and cost analysis lives in the run sections above, from complete receipts."
        source={`trace index · server totals cover the selection; latency covers the ${m.loadedEvents.toLocaleString('en-US')} trace events loaded so far`}>
        <Callout tone={m.capture.next ? 'caution' : 'neutral'} role="status"><p style={{ margin: 0 }}><strong>Data scope.</strong> Server totals cover the <strong>full API filter</strong>. Latency covers only the {m.loadedEvents.toLocaleString('en-US')} trace events loaded so far{m.capture.next ? ' — more pages are available, so it is partial' : '; all currently indexed pages are loaded, but capture completeness is not guaranteed'}.
          {!listing.settings.enabled && ' Trace capture is currently disabled; absence of events is not proof that no calls ran.'}</p></Callout>
        <h3>Capture health</h3>
        <Tiles tiles={[
          { label: 'Provider requests captured', value: num(listing.totals?.provider_attempts), note: 'Server count, full selection' },
          { label: 'Receipt reuses', value: num(listing.totals?.receipt_reuses), note: 'Calls answered from a stored receipt instead of the provider' },
          { label: 'Capture gaps reported', value: `${m.capture.gaps}${m.capture.moreGaps ? '+' : ''}`, note: 'Operations whose raw request or response was not stored' },
          { label: 'Capture failures (this process)', value: m.capture.failures === null ? UNKNOWN : num(m.capture.failures) },
          { label: 'Prompt cache reuse', value: ratio(listing.totals?.known_cache_read_tokens, listing.totals?.known_provider_input_tokens), note: `${num(listing.totals?.known_cache_read_tokens)} of ${num(listing.totals?.known_provider_input_tokens)} input tokens read from cache` },
          { label: 'Reasoning tokens', value: num(listing.totals?.known_reasoning_tokens), note: 'Thinking overhead reported by the provider' },
        ]} />
        <p className="note">Request/response pairs complete in loaded pages: {m.capture.pairsComplete} of {m.capture.pairsTotal}. Index completeness: {m.capture.completeness}. No gaps reported does not prove complete capture; the Outcomes section compares each run with its receipts.</p>
        <h3>Provider call latency</h3>
        <Tiles tiles={[{ label: 'Calls measured (n)', value: num(m.latency.n), note: `${m.latency.missingPairs} without a matching response excluded` }, { label: 'Median', value: ms(m.latency.medianMs) }, { label: 'P95', value: ms(m.latency.p95Ms), note: 'Linear interpolation on sorted spans' }, { label: 'Observed range', value: m.latency.n ? `${ms(m.latency.minMs)} – ${ms(m.latency.maxMs)}` : UNKNOWN }]} />
        <ColumnChart title="Calls by duration" scope={`Loaded trace pages only · ${m.latency.n} calls · each bucket [lower, upper) in seconds${m.capture.next ? ' · partial population' : ''}`}
          columns={m.latency.histogram.map(b => ({ label: b.label, value: b.count }))} />
        {m.latency.n > 0 && m.latency.n < 20 && <p className="note">Fewer than 20 calls: percentiles are unstable.</p>}
        {m.latency.byModel.length > 0 && <div className="scroll-x"><table><caption className="sr-only">Provider call latency and volume by provider and model</caption>
          <thead><tr><th>Provider / model</th><th>Captured requests</th><th>Calls measured</th><th>Median latency</th></tr></thead>
          <tbody>{m.latency.byModel.map(r => <tr key={r.label}><td>{r.label}</td><td><InlineBar value={m.byModel.find(b => b.label === r.label)?.value ?? 0} max={Math.max(1, ...m.byModel.map(b => b.value))} /></td><td>{r.n}</td><td>{ms(r.medianMs)}</td></tr>)}</tbody></table></div>}
        <p className="note">Span = REQUEST to RESPONSE of one attempt: observed request duration, not run time. Different models ran different work, so this does not rank them.</p>
        {moreError && <ErrorBox message={moreError} />}
        {listing.next && <p><button className="outline" disabled={busy} onClick={() => void loadMore()}>{busy ? 'Loading…' : 'Load more trace events'}</button></p>}
      </Panel>

      <Panel id="cost-h" title="Cost and accounting" purpose="What was spent, what limits were reserved, and what one published brief costs. Separate streams overlap, so they are never added together."
        source="runtime record and research budget ledger (server totals); cost per brief from the run records above">
        <Tiles tiles={[
          { label: 'Model spend', value: known(listing.totals?.known_settled_accounting_usd), note: 'Runtime record, every run kind (intent, research, brief); not a provider invoice' },
          { label: 'Research spend incl. tools', value: known(listing.financial?.research_run_ledger_including_tools?.known_settled_accounting_usd), note: 'Research budget ledger: model calls plus paid search tools' },
          { label: 'Spending limits reserved', value: known(listing.totals?.admitted_reservations_usd), note: spendRatio(listing.totals?.admitted_reservations_usd, listing.totals?.known_settled_accounting_usd) },
        ]} />
        <h3>Cost per published brief</h3>
        <Tiles tiles={[
          { label: 'Cost per published brief', value: eff.perPublished === null ? UNKNOWN : usd(eff.perPublished, 4), note: `Model + paid tools, average over ${eff.published} published run(s)${eff.modelPerPublished === null ? '' : ` · model only ${usd(eff.modelPerPublished, 4)}`}` },
          { label: 'All research spend per published brief', value: eff.allInPerPublished === null ? UNKNOWN : usd(eff.allInPerPublished, 4), note: 'Includes the cost of runs that did not publish' },
          { label: 'Spend on runs that did not publish', value: usd(eff.wasted, 4), note: eff.wastedShare === null ? undefined : `${Math.round(eff.wastedShare * 100)}% of research-run spend · ${eff.notPublished} failed or withheld run(s)` },
        ]} />
        {eff.unknown > 0 && <p className="note">{eff.unknown} run(s) have no recorded cost and are left out.</p>}
        <details className="card" style={{ marginTop: 12 }}>
          <summary>Reconciliation details (internal cross-checks)</summary>
          <Tiles tiles={[
            { label: 'Local ledger (loaded events)', value: money(m.localLedger) },
            { label: 'Runtime recorded (loaded events)', value: money(m.runtimeAccounted) },
            { label: 'Tariff estimates', value: known(listing.totals?.known_tariff_estimates_usd), note: 'Price-list estimate, server full filter' },
            { label: 'Currently reserved', value: known(listing.financial?.summary.known_currently_reserved_usd), note: `${num(listing.financial?.summary.unknown_reserved_operations)} operation(s) unknown` },
            { label: 'Unresolved reservation ceiling', value: known(listing.financial?.summary.known_unresolved_reservation_ceiling_usd), note: `${num(listing.financial?.summary.unknown_unresolved_ceiling_operations)} operation(s) unknown` },
            { label: 'Research ledger held ceiling', value: known(listing.financial?.research_run_ledger_including_tools?.held_reservation_ceiling_usd), note: `${num(listing.financial?.research_run_ledger_including_tools?.unsettled_reservations)} unsettled of ${num(listing.financial?.research_run_ledger_including_tools?.model_and_tool_reservations)}` },
            { label: 'Unknown-exposure events', value: num(listing.totals?.unknown_exposure_events), note: 'Unknown is never shown as zero' },
          ]} />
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
        </details>
      </Panel>

      {listing.operational_telemetry && <Panel id="telemetry-h" title="Operational telemetry" purpose="Platform health as rates computed from the audit log: how often model calls fail, tools succeed and runs end in failure."
        source={`pii.audit${sel.topic || sel.run ? ', for the selected runs' : ', every run kind across the installation'}`}>
        {rates.length ? <div className="scroll-x"><table><caption className="sr-only">Platform health rates</caption>
          <thead><tr><th>Rate</th><th>Value</th><th>Computed as</th></tr></thead>
          <tbody>{rates.map(r => <tr key={r.label}><td>{r.label}</td><td><InlineBar value={r.part} max={r.whole} text={`${r.part} of ${r.whole} · ${(100 * r.part / r.whole).toFixed(1)}%`} /></td><td><small><code>{r.meaning}</code></small></td></tr>)}</tbody>
        </table></div> : <p className="note">No audit events in this selection.</p>}
        <details className="card" style={{ marginTop: 12 }}>
          <summary>All audit event counts</summary>
          <div className="scroll-x"><table><caption className="sr-only">Audit event counts by kind</caption>
            <thead><tr><th>Event</th><th>Count</th><th>OpenTelemetry GenAI name</th></tr></thead>
            <tbody>{listing.operational_telemetry.counts.map(c => <tr key={c.event_name}><td><code>{c.event_name}</code>{SELF_GENERATED(c.event_name) && <small> · housekeeping or page reads</small>}</td><td>{num(c.count)}</td><td><small>{c.otel_span_name}</small></td></tr>)}</tbody>
          </table></div>
          <p className="note">Event counts, not run counts: <code>run.started</code> repeats when a run resumes, <code>intent.presentation.fallback_used</code> counts page reads before a title is generated, and <code>llm_trace.*_read</code> counts administrators opening this page. The OpenTelemetry names are a naming map only; nothing is exported to a collector.</p>
        </details>
      </Panel>}
    </>}
  </div>
}

export function Admin() {
  const { capabilities } = useAuth()
  return capabilities.admin && capabilities.trace ? <Dashboard /> : <Denied />
}
