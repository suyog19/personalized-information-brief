import { useMemo, useState } from 'react'
import { ApiError, request } from './api'
import { computeLoadedMetrics, mergeEvents, money, traceRoot } from './trace-model'
import type { BarDatum, TraceEvent, TraceListing } from './trace-model'
import { useEffect, useRef } from 'react'

const num = (v: unknown) => (typeof v === 'number' && Number.isFinite(v) ? v.toLocaleString('en-US') : 'Unknown')
const ms = (v?: number) => (v === undefined || !Number.isFinite(v) ? 'Unknown' : `${Math.round(v).toLocaleString('en-US')} ms`)

export function SvgBarChart({ title, scope, bars, unit = '' }: { title: string; scope: string; bars: BarDatum[]; unit?: string }) {
  const max = Math.max(1, ...bars.map(b => b.value))
  const rowH = 30
  const labelW = 220
  return <figure className="need-card" style={{ margin: '12px 0' }}>
    <figcaption><strong>{title}</strong><br /><small>{scope}</small></figcaption>
    {!bars.length ? <p>No data in this scope.</p> : <>
      <div style={{ overflowX: 'auto', marginTop: 8 }}>
        <svg role="img" aria-label={`${title}. ${bars.map(b => `${b.label}: ${b.value}${unit}`).join('; ')}`}
          width="100%" viewBox={`0 0 640 ${bars.length * rowH + 6}`} preserveAspectRatio="xMinYMin meet">
          {bars.map((b, i) => {
            const w = Math.max(4, (b.value / max) * (640 - labelW - 75))
            return <g key={b.label} transform={`translate(0 ${i * rowH})`}>
              <text x="0" y="19" fontSize="13" fill="currentColor">{b.label.length > 30 ? `${b.label.slice(0, 29)}…` : b.label}<title>{b.label}</title></text>
              <rect x={labelW} y="5" height="18" rx="4" width={w} fill="#2563eb" opacity="0.85" />
              <text x={labelW + w + 8} y="19" fontSize="12" fill="currentColor">{b.value.toLocaleString('en-US')}{unit}</text>
            </g>
          })}
        </svg>
      </div>
      <details style={{ marginTop: 8 }}><summary>View as table</summary>
        <table><thead><tr><th>Category</th><th>Value</th></tr></thead>
          <tbody>{bars.map(b => <tr key={b.label}><td>{b.label}</td><td>{b.value.toLocaleString('en-US')}{unit}</td></tr>)}</tbody>
        </table>
      </details>
    </>}
  </figure>
}

export type ClaimNode = { id: string; text: string; sourceIds: string[] }
export type SourceNode = { id: string; ref: string; title: string; url?: string | null; claimIds: string[]; available: boolean }

export function SvgEvidenceGraph({ findings, observations }: {
  findings: { finding_ref: string; text?: string; claim?: string; citation_observation_refs?: string[] }[]
  observations: { observation_ref: string; source_url: string; source_title?: string | null }[]
}) {
  const [selected, setSelected] = useState<string | null>(null)
  const { claims, sources, edges } = useMemo(() => {
    const obsMap = new Map(observations.map(o => [o.observation_ref, o]))
    const srcMap = new Map<string, SourceNode>()
    for (const o of observations) {
      let host = o.source_url
      try { host = new URL(o.source_url).hostname } catch { /* ignore */ }
      srcMap.set(o.observation_ref, {
        id: `s:${o.observation_ref}`,
        ref: o.observation_ref,
        title: o.source_title || host || o.observation_ref,
        url: o.source_url,
        claimIds: [],
        available: true,
      })
    }
    const claimNodes: ClaimNode[] = []
    const edgeList: { id: string; claimId: string; sourceId: string }[] = []
    for (const f of findings) {
      const cid = `c:${f.finding_ref}`
      const refs = [...new Set(f.citation_observation_refs ?? [])]
      const sIds: string[] = []
      for (const r of refs) {
        let s = srcMap.get(r)
        if (!s) {
          s = { id: `s:${r}`, ref: r, title: `Unavailable (${r.slice(-8)})`, url: null, claimIds: [], available: false }
          srcMap.set(r, s)
        }
        sIds.push(s.id)
        s.claimIds.push(cid)
        edgeList.push({ id: `${cid}->${s.id}`, claimId: cid, sourceId: s.id })
      }
      claimNodes.push({ id: cid, text: f.text || f.claim || f.finding_ref, sourceIds: sIds })
    }
    return { claims: claimNodes, sources: [...srcMap.values()], edges: edgeList }
  }, [findings, observations])

  const citedCount = claims.filter(c => c.sourceIds.length > 0).length
  const resolvedCount = edges.filter(e => sources.find(s => s.id === e.sourceId)?.available).length
  const unresolvedCount = edges.length - resolvedCount
  const rows = Math.max(claims.length, sources.length, 1)
  const NODE_H = 44
  const GAP = 10
  const COL_W = 290
  const W = 740
  const height = rows * (NODE_H + GAP) + GAP
  const y = (i: number) => GAP + i * (NODE_H + GAP)
  const clip = (s: string, n = 38) => (s.length > n ? `${s.slice(0, n - 1)}…` : s)

  const highlighted = useMemo(() => {
    const nodes = new Set<string>()
    const ed = new Set<string>()
    if (!selected) return { nodes, ed }
    nodes.add(selected)
    for (const e of edges) {
      if (e.claimId === selected || e.sourceId === selected) {
        ed.add(e.id)
        nodes.add(e.claimId)
        nodes.add(e.sourceId)
      }
    }
    return { nodes, ed }
  }, [edges, selected])

  return <section className="need-card" aria-label="Claim to Source Provenance Graph" style={{ margin: '16px 0' }}>
    <h3>Claim → Source Provenance &amp; Citation-Link Integrity</h3>
    <div className="metric-grid" style={{ marginBottom: 12 }}>
      <div><span>Findings displayed</span><strong>{claims.length}</strong></div>
      <div><span>Findings with citation</span><strong>{claims.length ? `${citedCount} of ${claims.length} (${Math.round((citedCount / claims.length) * 100)}%)` : '0'}</strong></div>
      <div><span>Distinct citation links</span><strong>{edges.length}</strong></div>
      <div><span>Resolved links</span><strong>{resolvedCount}</strong></div>
      <div><span>Unresolved links</span><strong>{unresolvedCount}</strong></div>
      <div><span>Inspected sources</span><strong>{observations.length}</strong></div>
    </div>
    {claims.length > 0 && sources.length > 0 ? <>
      <div style={{ overflowX: 'auto' }}>
        <svg width="100%" style={{ minWidth: 540 }} viewBox={`0 0 ${W} ${height}`} role="group" aria-label="Bipartite claim to source citation graph">
          {edges.map(e => {
            const ci = claims.findIndex(c => c.id === e.claimId)
            const si = sources.findIndex(s => s.id === e.sourceId)
            const on = highlighted.ed.has(e.id)
            return <path key={e.id}
              d={`M${COL_W} ${y(ci) + NODE_H / 2} C ${W / 2} ${y(ci) + NODE_H / 2}, ${W / 2} ${y(si) + NODE_H / 2}, ${W - COL_W} ${y(si) + NODE_H / 2}`}
              fill="none" stroke={on ? '#2563eb' : '#94a3b8'} strokeWidth={on ? 2.5 : 1.5} opacity={selected && !on ? 0.35 : 0.85} />
          })}
          {claims.map((c, i) => {
            const on = highlighted.nodes.has(c.id)
            return <g key={c.id} transform={`translate(0 ${y(i)})`} style={{ cursor: 'pointer' }}
              onClick={() => setSelected(s => (s === c.id ? null : c.id))}>
              <rect width={COL_W} height={NODE_H} rx="8" fill={on ? '#eff6ff' : '#f8fafc'} stroke={on ? '#2563eb' : '#cbd5e1'} strokeWidth={on ? 2 : 1} />
              <text x="10" y="18" fontSize="12" fontWeight="600" fill="#0f172a">{`${i + 1}. ${clip(c.text, 36)}`}</text>
              <text x="10" y="34" fontSize="11" fill="#475569">{`${c.sourceIds.length} citation(s)`}</text>
              <title>{c.text}</title>
            </g>
          })}
          {sources.map((s, i) => {
            const on = highlighted.nodes.has(s.id)
            return <g key={s.id} transform={`translate(${W - COL_W} ${y(i)})`} style={{ cursor: 'pointer' }}
              onClick={() => setSelected(sel => (sel === s.id ? null : s.id))}>
              <rect width={COL_W} height={NODE_H} rx="8" fill={on ? '#eff6ff' : '#f8fafc'} stroke={on ? '#2563eb' : '#cbd5e1'} strokeWidth={on ? 2 : 1} />
              <text x="10" y="18" fontSize="12" fontWeight="600" fill="#0f172a">{clip(s.title, 36)}</text>
              <text x="10" y="34" fontSize="11" fill="#475569">{`cited by ${s.claimIds.length} claim(s) · ${s.ref}`}</text>
              <title>{`${s.title} (${s.url ?? s.ref})`}</title>
            </g>
          })}
        </svg>
      </div>
      {selected && <p className="note" style={{ marginTop: 8 }}>
        Selected node: <code>{selected}</code> · <button className="quiet" type="button" onClick={() => setSelected(null)}>Clear highlight</button>
      </p>}
    </> : <p className="note">Bipartite SVG graph appears when both claims and inspected sources are recorded.</p>}
  </section>
}

export function RunLlmWaterfall({ token, runId, trackingId, onInspect }: {
  token: string; runId?: string; trackingId?: string; onInspect?: (url: string) => void
}) {
  const [listing, setListing] = useState<TraceListing | null>(null)
  const [error, setError] = useState('')
  useEffect(() => {
    if (!runId && !trackingId) return
    const controller = new AbortController()
    const params = new URLSearchParams()
    if (runId) params.set('run', runId)
    else if (trackingId) params.set('tracking', trackingId)
    void request<TraceListing>(`${traceRoot}?${params}`, token, undefined, controller.signal)
      .then(val => { if (!controller.signal.aborted) setListing(val) })
      .catch(() => { if (!controller.signal.aborted) setError('Trace waterfall unavailable for this run.') })
    return () => controller.abort()
  }, [token, runId, trackingId])

  const metrics = useMemo(() => (listing ? computeLoadedMetrics(listing, listing.items) : null), [listing])
  if (error) return <p className="note">{error}</p>
  if (!listing || !metrics) return <p className="note">Loading LLM execution waterfall…</p>
  const maxMs = Math.max(1, ...metrics.spans.map(s => s.ms))
  return <section className="need-card" aria-label="Per-Run LLM Execution Waterfall" style={{ margin: '16px 0' }}>
    <h3>Per-Run LLM Execution &amp; Latency Waterfall (RA-07)</h3>
    <p className="note">Scoped to <code>{runId || trackingId}</code> · {metrics.requestAttempts} provider attempts · {num(listing.totals?.known_provider_input_tokens)} input / {num(listing.totals?.known_provider_output_tokens)} output tokens ({num(listing.totals?.known_reasoning_tokens)} reasoning, {num(listing.totals?.known_cache_read_tokens)} cache-read).</p>
    <div className="metric-grid" style={{ marginBottom: 12 }}>
      <div><span>Provider attempts</span><strong>{num(listing.totals?.provider_attempts)}</strong></div>
      <div><span>Receipt reuses (REPLAYED)</span><strong>{num(listing.totals?.receipt_reuses)}</strong></div>
      <div><span>Input / Output tokens</span><strong>{num(listing.totals?.known_provider_input_tokens)} / {num(listing.totals?.known_provider_output_tokens)}</strong></div>
      <div><span>Reasoning / Cache-read tokens</span><strong>{num(listing.totals?.known_reasoning_tokens)} / {num(listing.totals?.known_cache_read_tokens)}</strong></div>
      <div><span>Median / P95 attempt latency</span><strong>{ms(metrics.latency.medianMs)} / {ms(metrics.latency.p95Ms)}</strong></div>
      <div><span>Runtime settled cost</span><strong>{money(listing.totals?.known_settled_accounting_usd)}</strong></div>
    </div>
    {metrics.spans.length > 0 && <div style={{ overflowX: 'auto' }}>
      <table>
        <thead>
          <tr><th>#</th><th>Stage</th><th>Operation</th><th>Provider / Model</th><th>Tokens (In / Out / Thk)</th><th>Latency</th><th>Relative duration</th></tr>
        </thead>
        <tbody>
          {metrics.spans.map((s, idx) => <tr key={`${s.operation_ref}-${s.attempt}-${idx}`}>
            <td>{idx + 1}</td>
            <td>{s.stage}</td>
            <td><code>{s.operation_ref}</code> (att {s.attempt})</td>
            <td>{s.model}</td>
            <td>{num(s.inputTokens)} / {num(s.outputTokens)} / {s.reasoningTokens ?? 0}</td>
            <td><strong>{ms(s.ms)}</strong></td>
            <td style={{ minWidth: 140 }}>
              <div style={{ background: '#e2e8f0', borderRadius: 4, height: 12, width: '100%' }}>
                <div style={{ background: '#2563eb', borderRadius: 4, height: 12, width: `${Math.max(4, Math.round((s.ms / maxMs) * 100))}%` }} />
              </div>
            </td>
          </tr>)}
        </tbody>
      </table>
    </div>}
    {onInspect && runId && <p style={{ marginTop: 8 }}>
      <button className="quiet" type="button" onClick={() => onInspect(`/admin/executions?run=${encodeURIComponent(runId)}`)}>
        Inspect raw prompt &amp; response payloads in Execution Explorer →
      </button>
    </p>}
  </section>
}

type RunDirectoryRow = {
  runId: string
  kind: 'Research' | 'Intent' | 'Learning' | 'System'
  subject: string
  trackingRef: string | null
  lastAt: string
  calls: number
  inputTokens: number
  outputTokens: number
  latencySum: number
  latencyCount: number
  settledUsd: number
}

function runKind(runId: string): RunDirectoryRow['kind'] {
  if (runId.startsWith('res_') || runId.startsWith('research-runtime:')) return 'Research'
  if (runId.startsWith('conversation-learning:')) return 'Learning'
  if (runId.startsWith('run:')) return 'Intent'
  return 'System'
}

function defaultSubject(kind: RunDirectoryRow['kind'], trackingRef: string | null): string {
  if (trackingRef) return trackingRef
  if (kind === 'Intent') return 'Intent Formation (Draft)'
  if (kind === 'Learning') return 'Conversation Learning'
  if (kind === 'Research') return 'Research Run'
  return 'System Operation'
}

function summarizeRuns(events: TraceEvent[]): RunDirectoryRow[] {
  const map = new Map<string, RunDirectoryRow>()
  for (const ev of events) {
    const runId = ev.research_run_ref || ev.runtime_run_ref
    if (!runId) continue
    const kind = runKind(runId)
    let row = map.get(runId)
    if (!row) {
      row = {
        runId,
        kind,
        subject: ev.title || defaultSubject(kind, ev.tracking_ref || null),
        trackingRef: ev.tracking_ref || null,
        lastAt: ev.event.at || '',
        calls: 0,
        inputTokens: 0,
        outputTokens: 0,
        latencySum: 0,
        latencyCount: 0,
        settledUsd: 0,
      }
      map.set(runId, row)
    }
    if (ev.title && (!row.subject || row.subject === defaultSubject(kind, row.trackingRef))) {
      row.subject = ev.title
    }
    if (ev.event.at && ev.event.at > row.lastAt) row.lastAt = ev.event.at
    if (ev.event.event === 'REQUEST') row.calls += 1
    if (ev.event.event === 'RESPONSE') {
      const u = ev.event.provider_usage
      if (u && typeof u.input_tokens === 'number') row.inputTokens += u.input_tokens
      if (u && typeof u.output_tokens === 'number') row.outputTokens += u.output_tokens
      if (typeof ev.event.latency_ms === 'number' && Number.isFinite(ev.event.latency_ms)) {
        row.latencySum += ev.event.latency_ms
        row.latencyCount += 1
      }
    }
    if (ev.event.event === 'ACCOUNTED' && typeof ev.event.settled_accounting_usd === 'number') {
      row.settledUsd += ev.event.settled_accounting_usd
    }
  }
  return [...map.values()].sort((a, b) => (b.lastAt > a.lastAt ? 1 : -1))
}

function pctDelta(before: number, after: number): string {
  if (!Number.isFinite(before) || before <= 0) return '—'
  const pct = ((after - before) / before) * 100
  const sign = pct > 0 ? '+' : ''
  return `${sign}${pct.toFixed(1)}%`
}

export function OverallAnalysisAdmin({ token, onExpired, navigate }: {
  token: string; onExpired: () => void; navigate: (url: string) => void
}) {
  const [runFilter, setRunFilter] = useState('')
  const [trackingFilter, setTrackingFilter] = useState('')
  const [applied, setApplied] = useState<{ run: string; tracking: string }>({ run: '', tracking: '' })
  const [fromTime, setFromTime] = useState('')
  const [toTime, setToTime] = useState('')
  const [researchOnly, setResearchOnly] = useState(true)
  const [compareA, setCompareA] = useState<string>('')
  const [compareB, setCompareB] = useState<string>('')
  const [listing, setListing] = useState<TraceListing | null>(null)
  const [events, setEvents] = useState<TraceEvent[]>([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const controller = useRef<AbortController | null>(null)

  useEffect(() => {
    const active = new AbortController()
    controller.current = active
    setBusy(true); setError('')
    async function loadAll() {
      const base = new URLSearchParams()
      if (applied.run) base.set('run', applied.run)
      if (applied.tracking) base.set('tracking', applied.tracking)
      let all: TraceEvent[] = []
      let cur = await request<TraceListing>(`${traceRoot}${base.size ? `?${base}` : ''}`, token, undefined, active.signal)
      if (active.signal.aborted) return
      all = mergeEvents(all, cur.items)
      let pages = 1
      while (cur.next && pages < 12 && !active.signal.aborted) {
        const nextParams = new URLSearchParams(base)
        nextParams.set('after', cur.next)
        cur = await request<TraceListing>(`${traceRoot}?${nextParams}`, token, undefined, active.signal)
        if (active.signal.aborted) return
        all = mergeEvents(all, cur.items)
        pages += 1
      }
      setListing(cur)
      setEvents(all)
    }
    void loadAll()
      .catch(cause => {
        if (active.signal.aborted) return
        if (cause instanceof ApiError && cause.status === 401) onExpired()
        else setError('Could not load execution analytics.')
      })
      .finally(() => { if (!active.signal.aborted) setBusy(false) })
    return () => active.abort()
  }, [token, applied, onExpired])

  async function loadMore() {
    if (!listing?.next || busy) return
    setBusy(true)
    const params = new URLSearchParams({ after: listing.next })
    if (applied.run) params.set('run', applied.run)
    if (applied.tracking) params.set('tracking', applied.tracking)
    try {
      const next = await request<TraceListing>(`${traceRoot}?${params}`, token)
      setListing(next)
      setEvents(prev => mergeEvents(prev, next.items))
    } catch (cause) {
      if (cause instanceof ApiError && cause.status === 401) onExpired()
      else setError('Could not load next page.')
    } finally {
      setBusy(false)
    }
  }

  const m = useMemo(() => (listing ? computeLoadedMetrics(listing, events) : null), [listing, events])
  const allRunRows = useMemo(() => summarizeRuns(events), [events])
  const runRows = useMemo(() => {
    const fromMs = fromTime ? Date.parse(fromTime) : NaN
    const toMs = toTime ? Date.parse(toTime) : NaN
    return allRunRows.filter(r => {
      if (researchOnly && r.kind !== 'Research') return false
      const atMs = r.lastAt ? Date.parse(r.lastAt) : NaN
      if (Number.isFinite(fromMs) && (!Number.isFinite(atMs) || atMs < fromMs)) return false
      if (Number.isFinite(toMs) && (!Number.isFinite(atMs) || atMs > toMs)) return false
      return true
    })
  }, [allRunRows, researchOnly, fromTime, toTime])
  const rowA = allRunRows.find(r => r.runId === compareA) || null
  const rowB = allRunRows.find(r => r.runId === compareB) || null

  function setTimePreset(hours: number | null) {
    if (hours === null) {
      setFromTime('')
      setToTime('')
      return
    }
    const now = new Date()
    const start = new Date(now.getTime() - hours * 3600 * 1000)
    const fmt = (d: Date) => {
      const pad = (n: number) => String(n).padStart(2, '0')
      return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`
    }
    setFromTime(fmt(start))
    setToTime(fmt(now))
  }

  return <section className="overall-analysis" aria-label="Overall Analysis and Benchmarks">
    <h1>Overall Analysis, Telemetry &amp; Evaluation Benchmarks</h1>
    <p className="admin-subtitle">Unified capstone observability dashboard: server full-filter token &amp; cache statistics, latency distributions, per-operation financial reconciliation, OpenTelemetry audit facts, and historical evaluation cohorts.</p>

    <form className="explorer-toolbar" onSubmit={e => { e.preventDefault(); setApplied({ run: runFilter.trim(), tracking: trackingFilter.trim() }) }}>
      <label>Filter by Research / Runtime Run ID
        <input value={runFilter} onChange={e => setRunFilter(e.target.value)} placeholder="res_... or runtime run_id" />
      </label>
      <label>Filter by Information Need ID
        <input value={trackingFilter} onChange={e => setTrackingFilter(e.target.value)} placeholder="trk_..." />
      </label>
      <button type="submit" disabled={busy}>Apply filter</button>
      {(applied.run || applied.tracking) && <button type="button" className="quiet" onClick={() => { setRunFilter(''); setTrackingFilter(''); setApplied({ run: '', tracking: '' }) }}>Clear filter</button>}
    </form>

    {error && <p className="error" role="alert">{error}</p>}
    {busy && <p role="status">Loading telemetry and trace analytics…</p>}

    {listing && m && <>
      {allRunRows.length > 0 && <section className="need-card" style={{ margin: '12px 0' }} aria-label="Runs and Subjects Directory">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', flexWrap: 'wrap', gap: 8 }}>
          <h2 style={{ margin: 0 }}>Runs &amp; Subjects Directory ({runRows.length} shown · {allRunRows.length} loaded)</h2>
          <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', alignItems: 'center' }}>
            <label style={{ display: 'inline-flex', alignItems: 'center', gap: 4, fontSize: '0.85rem' }}>
              <input type="checkbox" checked={researchOnly} onChange={e => setResearchOnly(e.target.checked)} />
              Research runs only
            </label>
            <button type="button" className="quiet" onClick={() => setTimePreset(1)}>Last 1h</button>
            <button type="button" className="quiet" onClick={() => setTimePreset(6)}>Last 6h</button>
            <button type="button" className="quiet" onClick={() => setTimePreset(24)}>Last 24h</button>
            <button type="button" className="quiet" onClick={() => setTimePreset(null)}>All time</button>
            {listing.next && <button type="button" className="quiet" disabled={busy} onClick={() => void loadMore()}>Load older runs</button>}
          </div>
        </div>
        <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap', alignItems: 'end', margin: '8px 0 12px' }}>
          <label style={{ fontSize: '0.85rem' }}>From (local date &amp; time)
            <input type="datetime-local" value={fromTime} onChange={e => setFromTime(e.target.value)} />
          </label>
          <label style={{ fontSize: '0.85rem' }}>To (local date &amp; time)
            <input type="datetime-local" value={toTime} onChange={e => setToTime(e.target.value)} />
          </label>
        </div>

        {rowA && rowB && <div className="metric-grid" style={{ marginBottom: 12, padding: 10, border: '1px solid #cbd5e1', borderRadius: 6 }}>
          <div><span>Run Comparator (Baseline A → Comparison B)</span><strong><code>{rowA.runId.slice(0, 16)}</code> → <code>{rowB.runId.slice(0, 16)}</code></strong></div>
          <div><span>Avg Input Tok / Call (Δ)</span><strong>{num(rowA.calls ? Math.round(rowA.inputTokens / rowA.calls) : 0)} → {num(rowB.calls ? Math.round(rowB.inputTokens / rowB.calls) : 0)} ({pctDelta(rowA.calls ? rowA.inputTokens / rowA.calls : 0, rowB.calls ? rowB.inputTokens / rowB.calls : 0)})</strong></div>
          <div><span>Total Input Tokens (Δ)</span><strong>{num(rowA.inputTokens)} → {num(rowB.inputTokens)} ({pctDelta(rowA.inputTokens, rowB.inputTokens)})</strong></div>
          <div><span>Avg Latency (Δ)</span><strong>{ms(rowA.latencyCount ? rowA.latencySum / rowA.latencyCount : undefined)} → {ms(rowB.latencyCount ? rowB.latencySum / rowB.latencyCount : undefined)} ({pctDelta(rowA.latencyCount ? rowA.latencySum / rowA.latencyCount : 0, rowB.latencyCount ? rowB.latencySum / rowB.latencyCount : 0)})</strong></div>
          <div><span>LLM Settled Cost (Δ)</span><strong>{money(rowA.settledUsd)} → {money(rowB.settledUsd)} ({pctDelta(rowA.settledUsd, rowB.settledUsd)})</strong></div>
          <div><span>Comparator</span><button type="button" className="quiet" onClick={() => { setCompareA(''); setCompareB('') }}>Clear A/B</button></div>
        </div>}

        {runRows.length === 0 ? <p className="note">No loaded runs match the selected date/time window. Try clearing the time range or clicking <strong>Load older runs</strong>.</p> :
        <div style={{ overflowX: 'auto' }}>
          <table style={{ width: '100%', tableLayout: 'auto' }}>
            <thead>
              <tr>
                <th>Topic &amp; Run</th>
                <th>Calls</th>
                <th>Tokens (Avg In / Total)</th>
                <th>Avg Latency</th>
                <th>LLM Cost</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {runRows.map(r => (
                <tr key={r.runId}>
                  <td style={{ minWidth: 220 }}>
                    <div><strong>{r.subject}</strong> <small>({r.kind})</small></div>
                    <div><small><code>{r.runId}</code></small></div>
                    <div><small>{r.lastAt ? new Date(r.lastAt).toLocaleString() : '—'}{r.trackingRef ? ` · ${r.trackingRef}` : ''}</small></div>
                  </td>
                  <td>{r.calls}</td>
                  <td style={{ whiteSpace: 'nowrap' }}>
                    <div><strong>{num(r.calls ? Math.round(r.inputTokens / r.calls) : 0)}</strong> avg in</div>
                    <div><small>{num(r.inputTokens)} in / {num(r.outputTokens)} out</small></div>
                  </td>
                  <td style={{ whiteSpace: 'nowrap' }}>{ms(r.latencyCount ? r.latencySum / r.latencyCount : undefined)}</td>
                  <td style={{ whiteSpace: 'nowrap' }}>{money(r.settledUsd)}</td>
                  <td>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: 4, minWidth: 96 }}>
                      <button type="button" className="quiet" onClick={() => { setRunFilter(r.runId); setApplied({ run: r.runId, tracking: '' }) }}>Filter</button>
                      <button type="button" className="quiet" onClick={() => navigate(`/admin/executions?run=${encodeURIComponent(r.runId)}`)}>Trace →</button>
                      <div style={{ display: 'flex', gap: 4 }}>
                        <button type="button" className="quiet" style={{ flex: 1 }} onClick={() => setCompareA(r.runId)}>{compareA === r.runId ? '✓ A' : 'A'}</button>
                        <button type="button" className="quiet" style={{ flex: 1 }} onClick={() => setCompareB(r.runId)}>{compareB === r.runId ? '✓ B' : 'B'}</button>
                      </div>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>}
      </section>}

      <h2>1. Server Full-Filter Execution, Token &amp; Cache Totals (Gap 3)</h2>
      <div className="metric-grid">
        <div><span>Provider requests (REQUEST)</span><strong>{num(listing.totals?.provider_attempts)}</strong></div>
        <div><span>Idempotent receipt reuses (REPLAYED)</span><strong>{num(listing.totals?.receipt_reuses)}</strong></div>
        <div><span>Known provider input tokens</span><strong>{num(listing.totals?.known_provider_input_tokens)}</strong></div>
        <div><span>Known provider output tokens</span><strong>{num(listing.totals?.known_provider_output_tokens)}</strong></div>
        <div><span>Known reasoning / thinking tokens</span><strong>{num(listing.totals?.known_reasoning_tokens)}</strong></div>
        <div><span>Known cache-read / cache-write tokens</span><strong>{num(listing.totals?.known_cache_read_tokens)} / {num(listing.totals?.known_cache_write_tokens)}</strong></div>
        <div><span>Admitted reservations ceiling</span><strong>{money(listing.totals?.admitted_reservations_usd)}</strong></div>
        <div><span>Runtime settled accounting</span><strong>{money(listing.totals?.known_settled_accounting_usd)}</strong></div>
        <div><span>Tariff reference estimates</span><strong>{money(listing.totals?.known_tariff_estimates_usd)}</strong></div>
        <div><span>Unknown exposure events</span><strong>{num(listing.totals?.unknown_exposure_events)}</strong></div>
      </div>

      <h2>2. Provider, Stage &amp; Latency Distributions (Loaded Pages: {m.loadedEvents} events)</h2>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: 12 }}>
        <SvgBarChart title="Captured requests by semantic stage" scope={`${m.requestAttempts} requests in loaded pages`} bars={m.byStage} />
        <SvgBarChart title="Captured requests by provider / model" scope={`${m.requestAttempts} requests in loaded pages`} bars={m.byModel} />
      </div>

      <div className="need-card" style={{ margin: '12px 0' }}>
        <h3>Observed Attempt Latency Distribution</h3>
        <div className="metric-grid">
          <div><span>Valid request→response pairs (n)</span><strong>{num(m.latency.n)}</strong></div>
          <div><span>Median latency</span><strong>{ms(m.latency.medianMs)}</strong></div>
          <div><span>P95 latency</span><strong>{ms(m.latency.p95Ms)}</strong></div>
          <div><span>Observed range</span><strong>{m.latency.n ? `${ms(m.latency.minMs)} – ${ms(m.latency.maxMs)}` : 'Unknown'}</strong></div>
        </div>
        <SvgBarChart title="Attempt latency histogram" scope={`Fixed time buckets · ${m.latency.n} valid attempts`} bars={m.latency.histogram.map(b => ({ label: b.label, value: b.count }))} />
      </div>

      <h2>3. Token Workload by Prompt Family</h2>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: 12 }}>
        <SvgBarChart title="Input tokens by prompt family" scope={`${m.tokens.complete} complete attempts`} bars={m.tokens.byStage.map(r => ({ label: r.label, value: r.inputTokens }))} />
        <SvgBarChart title="Output tokens by prompt family" scope={`${m.tokens.complete} complete attempts`} bars={m.tokens.byStage.map(r => ({ label: r.label, value: r.outputTokens }))} />
      </div>
      <div style={{ overflowX: 'auto' }}>
        <table>
          <thead><tr><th>Prompt family</th><th>Attempts</th><th>Complete</th><th>Input tokens</th><th>Output tokens</th><th>Reasoning tokens</th><th>Cache-read tokens</th></tr></thead>
          <tbody>{m.tokens.byStage.map(r => <tr key={r.label}><td><code>{r.label}</code></td><td>{r.attempts}</td><td>{r.complete}</td><td>{num(r.inputTokens)}</td><td>{num(r.outputTokens)}</td><td>{num(r.reasoningTokens)}</td><td>{num(r.cacheReadTokens)}</td></tr>)}</tbody>
        </table>
      </div>

      <h2>4. Financial Reconciliation: Runtime, Research + Tool Ledger &amp; Local Ledger (Gap 4)</h2>
      <p className="note">Separate accounting streams are displayed side-by-side and never summed. Non-durable presentation/privacy calls settle directly to the Local JSON Ledger without creating <code>pii.operations</code> rows.</p>
      <div className="metric-grid">
        <div><span>Runtime ACCOUNTED (pii.operations)</span><strong>{money(listing.totals?.known_settled_accounting_usd)}</strong></div>
        <div><span>Local JSON Ledger (loaded events)</span><strong>{money(m.localLedger.value)}</strong></div>
        <div><span>Research + Paid Tools Ledger (reservations)</span><strong>{num(listing.financial?.research_run_ledger_including_tools?.model_and_tool_reservations)} ops · {money(listing.financial?.research_run_ledger_including_tools?.known_settled_accounting_usd)} settled</strong></div>
        <div><span>Research + Tools held ceiling</span><strong>{money(listing.financial?.research_run_ledger_including_tools?.held_reservation_ceiling_usd)} ({num(listing.financial?.research_run_ledger_including_tools?.unsettled_reservations)} unsettled)</strong></div>
      </div>
      {!!listing.financial?.operations?.length && <details style={{ marginTop: 12 }} open={Boolean(applied.run || applied.tracking)}>
        <summary>Per-Operation Financial Receipts ({listing.financial.operations.length}{listing.financial.more_operations ? '+' : ''})</summary>
        <div style={{ overflowX: 'auto' }}>
          <table>
            <thead><tr><th>Run ID</th><th>Operation</th><th>Status</th><th>Attempts</th><th>Financial outcome</th><th>Currently reserved</th><th>Runtime settled</th><th>Research ledger settled</th></tr></thead>
            <tbody>{listing.financial.operations.map(op => <tr key={`${op.run_id}:${op.operation_ref}`}>
              <td><button className="quiet" type="button" onClick={() => navigate(`/admin/executions?run=${encodeURIComponent(op.run_id)}`)}><code>{op.run_id.slice(0, 22)}…</code></button></td>
              <td><code>{op.operation_ref}</code></td>
              <td>{op.status}</td>
              <td>{op.attempts}</td>
              <td>{op.financial_outcome ?? 'Unknown'}</td>
              <td>{money(op.currently_reserved_usd)}</td>
              <td>{money(op.latest_attempt_settled_accounting_usd)}</td>
              <td>{money(op.research_settled_accounting_usd)}</td>
            </tr>)}</tbody>
          </table>
        </div>
      </details>}

      <h2>5. Plane 1 Operational Telemetry &amp; OpenTelemetry GenAI Mapping (Gap 6)</h2>
      <p className="note">Live content-free operational events emitted through <code>TelemetryPort</code> into <code>pii.audit</code>, mapped to conceptual OpenTelemetry GenAI semantic conventions.</p>
      {listing.operational_telemetry ? <>
        <SvgBarChart title="Operational audit events by lifecycle kind (pii.audit)" scope="Full filter in pii.audit"
          bars={listing.operational_telemetry.counts.map(c => ({ label: `${c.event_name} (${c.otel_span_name})`, value: c.count }))} />
        <details><summary>Recent TelemetryEvents in pii.audit ({listing.operational_telemetry.recent.length})</summary>
          <div style={{ overflowX: 'auto' }}>
            <table>
              <thead><tr><th>ID</th><th>Event</th><th>OTel GenAI Span</th><th>Run ID</th><th>Occurred at</th><th>Attributes</th></tr></thead>
              <tbody>{listing.operational_telemetry.recent.map(ev => <tr key={ev.id}>
                <td>{ev.id}</td>
                <td><code>{ev.event_name}</code></td>
                <td><code>{ev.event_name.startsWith('model.') ? 'gen_ai.chat' : ev.event_name.startsWith('run.') ? 'gen_ai.agent.invoke' : `pib.${ev.event_name}`}</code></td>
                <td><code>{ev.run_id}</code></td>
                <td>{ev.occurred_at ? new Date(ev.occurred_at).toLocaleString() : '—'}</td>
                <td><small><code>{JSON.stringify(ev.attributes)}</code></small></td>
              </tr>)}</tbody>
            </table>
          </div>
        </details>
      </> : <p className="note">No operational telemetry rows returned.</p>}

      {listing.next && <p style={{ marginTop: 12 }}><button onClick={() => void loadMore()} disabled={busy}>Load more trace events</button></p>}
    </>}

    <h2>6. Historical Evaluation Benchmarks (Documentary Evidence — Separate from Live Telemetry)</h2>
    <p className="note">Source-verified historical evaluation cohorts from the repository reports. Never pooled or mixed with live runtime telemetry above.</p>
    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: 12 }}>
      <SvgBarChart title="Intent Formation DEV (n=35 records)" scope="Historical R20 report · gpt-6-sol · 1 trial each"
        bars={[{ label: 'PASS (of 35)', value: 28 }, { label: 'REVIEW_REQUIRED (of 35)', value: 4 }, { label: 'FAIL (of 35)', value: 3 }]} />
      <SvgBarChart title="Intent Formation VAL (n=36 trials = 12×3)" scope="Historical R20 report · 5/12 scenarios passed all 3 trials"
        bars={[{ label: 'PASS (of 36)', value: 25 }, { label: 'REVIEW_REQUIRED (of 36)', value: 8 }, { label: 'FAIL (of 36)', value: 3 }]} />
      <SvgBarChart title="Human-LLM Evaluator Calibration (n=12)" scope="Historical R21 report · whole-result agreement"
        bars={[{ label: 'Before calibration (of 12)', value: 9 }, { label: 'After calibration (of 12)', value: 12 }]} />
      <SvgBarChart title="Round 2 Publication Quality (n=10 needs)" scope="Historical R25 report · mutually exclusive outcomes"
        bars={[{ label: 'Published, fully supported', value: 3 }, { label: 'Published, qualified partial', value: 4 }, { label: 'Withheld / not published', value: 3 }]} />
    </div>
  </section>
}
