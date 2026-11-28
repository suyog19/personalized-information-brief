import { useMemo, useState } from 'react'
import { ApiError, request } from '../components/product-api'
import { computeLoadedMetrics, money, traceRoot } from './trace-model'
import type { BarDatum, TraceListing } from './trace-model'
import { useEffect } from 'react'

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

export function RunLlmWaterfall({ token, runId, trackingId, onInspect, onExpired }: {
  token: string; runId?: string; trackingId?: string; onInspect?: (url: string) => void; onExpired: () => void
}) {
  const [listing, setListing] = useState<TraceListing | null>(null)
  const [error, setError] = useState('')
  useEffect(() => {
    setListing(null)
    setError('')
    if (!runId && !trackingId) return
    const controller = new AbortController()
    const params = new URLSearchParams()
    if (runId) params.set('run', runId)
    else if (trackingId) params.set('tracking', trackingId)
    void request<TraceListing>(`${traceRoot}?${params}`, token, undefined, controller.signal)
      .then(val => { if (!controller.signal.aborted) setListing(val) })
      .catch(cause => {
        if (controller.signal.aborted) return
        if (cause instanceof ApiError && cause.status === 401) onExpired()
        else setError('Trace waterfall unavailable for this run.')
      })
    return () => controller.abort()
  }, [token, runId, trackingId, onExpired])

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
