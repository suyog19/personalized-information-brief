import { useEffect, useMemo, useState } from 'react'
import { GRAPH_NODE_LIMIT, buildEvidenceGraph, citationIntegrity, highlight, tooLargeForGraph } from '../analysis/evidence-graph-model'
import type { ClaimInput, EvidenceGraph as Graph, SourceInput } from '../analysis/evidence-graph-model'
import { hostOf, when } from '../analysis/formatters'
import { useNarrow } from '../hooks'
import { Badge, ExternalLink, Tiles } from './ui'

const W = 760; const NODE_H = 46; const GAP = 12; const COL_W = 300
const clip = (s: string, n = 44) => (s.length > n ? `${s.slice(0, n - 1)}…` : s)

function Detail({ graph, selected }: { graph: Graph; selected: string | null }) {
  if (!selected) return <p className="note">Select a claim or source to see exactly what is linked. Links are exact citation references only; they say nothing about evidence strength.</p>
  const claim = graph.claims.find(c => c.id === selected)
  if (claim) {
    const sources = claim.sourceIds.map(id => graph.sources.find(s => s.id === id)!)
    return <div aria-live="polite"><h3>Claim</h3><p className="utterance">{claim.text}</p>
      {!sources.length ? <p>This claim has no cited observation.</p> : <ul>{sources.map(s => <li key={s.id}>{s.available ? <ExternalLink href={s.input?.url}>{s.input?.title || hostOf(s.input?.url) || 'Inspected source'}</ExternalLink> : <><Badge tone="caution">Unavailable</Badge> Source unavailable or access expired</>}</li>)}</ul>}</div>
  }
  const source = graph.sources.find(s => s.id === selected)!
  const claims = source.claimIds.map(id => graph.claims.find(c => c.id === id)!)
  return <div aria-live="polite"><h3>{source.available ? 'Inspected source' : 'Unavailable source'}</h3>
    {source.available ? <>
      <p><ExternalLink href={source.input?.url}>{source.input?.title || hostOf(source.input?.url) || 'Snapshot source'}</ExternalLink>
        {source.input?.snapshotKind && <small> · local {source.input.snapshotKind} replay (not fetched live)</small>}</p>
      {source.input?.retrievedAt && <p className="note">Retrieved {when(source.input.retrievedAt)}</p>}
      {source.input?.attribution && <p className="note utterance">{source.input.attribution}</p>}
      {source.input?.excerpt && <details><summary>Permitted source passage</summary><blockquote className="utterance">{source.input.excerpt}</blockquote></details>}
    </> : <p>This citation points to an observation that is no longer available to you. No link or excerpt is shown.</p>}
    <h3>Cited by</h3>{!claims.length ? <p>No claim cites this source.</p> : <ul>{claims.map(c => <li key={c.id} className="utterance">{c.text}</li>)}</ul>}</div>
}

function CitationIntegrityPanel({ graph }: { graph: Graph }) {
  const m = citationIntegrity(graph)
  return <section className="card" aria-label="Citation-link integrity" style={{ marginBottom: 12 }}>
    <h3 style={{ marginTop: 0 }}>Citation-link integrity</h3>
    <p className="note"><strong>Question:</strong> are the displayed findings tied to recorded sources? <strong>Live data</strong> from the current authorized brief or run view; exact reference matches, de-duplicated by finding + observation reference.</p>
    <Tiles tiles={[
      { label: 'Findings displayed', value: String(m.findings) },
      { label: 'Findings with a citation reference', value: m.citedShare === null ? 'N/A' : `${m.citedFindings} of ${m.findings}`, note: m.citedShare === null ? 'No findings in this view' : `${Math.round(m.citedShare * 100)}% of displayed findings` },
      { label: 'Distinct citation links', value: String(m.links) },
      { label: 'Resolved links', value: String(m.resolvedLinks), note: 'Source visible to this account' },
      { label: 'Unresolved references', value: String(m.unresolvedLinks), note: 'Not available in this authorized view' },
    ]} />
    <p className="note">A resolved link records that a finding cites an observation. It does not show that the source supports the claim, that the claim is correct, or that sources independently corroborate each other. Unresolved references are unavailable or not permitted to this account; nothing about them is revealed.</p>
  </section>
}

function ListView({ graph, selected, onSelect }: { graph: Graph; selected: string | null; onSelect: (id: string | null) => void }) {
  return <div className="scroll-x"><table><caption className="sr-only">Claims and the sources they cite</caption>
    <thead><tr><th>Claim</th><th>Cited sources</th></tr></thead>
    <tbody>{graph.claims.map(c => <tr key={c.id} aria-selected={selected === c.id}>
      <td><button className="quiet" aria-pressed={selected === c.id} onClick={() => onSelect(selected === c.id ? null : c.id)}>{clip(c.text, 110)}</button></td>
      <td>{!c.sourceIds.length ? <em>No citation</em> : c.sourceIds.map(id => { const s = graph.sources.find(x => x.id === id)!
        return <div key={id}><button className="quiet" aria-pressed={selected === id} onClick={() => onSelect(selected === id ? null : id)}>{s.available ? clip(s.input?.title || hostOf(s.input?.url) || 'Inspected source', 60) : 'Unavailable source'}</button></div> })}</td></tr>)}
    </tbody></table>
    {graph.sources.some(s => !s.claimIds.length) && <p className="note">Inspected but not cited: {graph.sources.filter(s => !s.claimIds.length).map(s => s.input?.title || hostOf(s.input?.url) || 'source').join('; ')}</p>}
  </div>
}

export function EvidenceExplorer({ claims, sources, focusSourceRef }: { claims: ClaimInput[]; sources: SourceInput[]; focusSourceRef?: string | null }) {
  const graph = useMemo(() => buildEvidenceGraph(claims, sources), [claims, sources])
  const narrow = useNarrow()
  const large = tooLargeForGraph(graph)
  const [view, setView] = useState<'graph' | 'list'>(narrow || large ? 'list' : 'graph')
  const [selected, setSelected] = useState<string | null>(null)
  useEffect(() => { setSelected(null) }, [graph])
  useEffect(() => { if (focusSourceRef) { const id = `s:${focusSourceRef}`; if (graph.sources.some(s => s.id === id)) setSelected(id) } }, [focusSourceRef, graph])
  const hl = highlight(graph, selected)
  const rows = Math.max(graph.claims.length, graph.sources.length, 1)
  const height = rows * (NODE_H + GAP) + GAP
  const y = (i: number) => GAP + i * (NODE_H + GAP)
  const activate = (id: string) => setSelected(s => (s === id ? null : id))
  const key = (id: string) => (e: React.KeyboardEvent) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); activate(id) } }

  if (!graph.claims.length && !graph.sources.length) return <div><CitationIntegrityPanel graph={graph} /><p>No claims or inspected sources are available for this view.</p></div>
  return <div>
    <CitationIntegrityPanel graph={graph} />
    <div className="toolbar"><div role="group" aria-label="Evidence view">
      <button className={view === 'graph' ? '' : 'outline'} aria-pressed={view === 'graph'} disabled={large} onClick={() => setView('graph')}>Graph</button>{' '}
      <button className={view === 'list' ? '' : 'outline'} aria-pressed={view === 'list'} onClick={() => setView('list')}>List</button></div>
      <button className="quiet" disabled={!selected} onClick={() => setSelected(null)}>Reset</button>
      <span className="note">{graph.claims.length} claim{graph.claims.length === 1 ? '' : 's'} · {graph.sources.length} source{graph.sources.length === 1 ? '' : 's'} · {graph.edges.length} citation link{graph.edges.length === 1 ? '' : 's'}</span></div>
    {large && <p className="note">More than {GRAPH_NODE_LIMIT} nodes: showing the list so every item stays inspectable.</p>}
    {graph.unavailableRefs.length > 0 && <p className="note">{graph.unavailableRefs.length} cited observation(s) are unavailable and shown as stubs without links.</p>}
    {view === 'list' || large ? <ListView graph={graph} selected={selected} onSelect={setSelected} /> :
      <div className="canvas scroll-x"><svg width="100%" style={{ minWidth: 560 }} viewBox={`0 0 ${W} ${height}`} role="group" aria-label="Claims on the left, inspected sources on the right, joined by exact citations">
        {graph.edges.map(e => { const ci = graph.claims.findIndex(c => c.id === e.claimId); const si = graph.sources.findIndex(s => s.id === e.sourceId)
          return <path key={e.id} className={`edge${hl.edges.has(e.id) ? ' on' : ''}`} d={`M${COL_W} ${y(ci) + NODE_H / 2} C ${W / 2} ${y(ci) + NODE_H / 2}, ${W / 2} ${y(si) + NODE_H / 2}, ${W - COL_W} ${y(si) + NODE_H / 2}`} /> })}
        {graph.claims.map((c, i) => <g key={c.id} className={`node${hl.nodes.has(c.id) ? ' on' : ''}`} transform={`translate(0 ${y(i)})`} role="button" tabIndex={0} aria-pressed={selected === c.id}
          aria-label={`Claim ${i + 1}: ${c.text}. ${c.sourceIds.length} cited source(s)`} onClick={() => activate(c.id)} onKeyDown={key(c.id)}>
          <rect width={COL_W} height={NODE_H} rx="10" /><text x="12" y="20">{`${i + 1}. ${clip(c.text, 38)}`}</text><text x="12" y="37" style={{ opacity: .7 }}>{c.sourceIds.length ? `${c.sourceIds.length} citation(s)` : 'no citation'}</text><title>{c.text}</title></g>)}
        {graph.sources.map((s, i) => <g key={s.id} className={`node${s.available ? '' : ' stub'}${hl.nodes.has(s.id) ? ' on' : ''}`} transform={`translate(${W - COL_W} ${y(i)})`} role="button" tabIndex={0} aria-pressed={selected === s.id}
          aria-label={s.available ? `Source: ${s.input?.title || 'inspected source'}. Cited by ${s.claimIds.length} claim(s)` : 'Unavailable source'} onClick={() => activate(s.id)} onKeyDown={key(s.id)}>
          <rect width={COL_W} height={NODE_H} rx="10" /><text x="12" y="20">{s.available ? clip(s.input?.title || hostOf(s.input?.url) || 'Inspected source', 38) : '⚠ Unavailable source'}</text>
          <text x="12" y="37" style={{ opacity: .7 }}>{s.available ? `cited by ${s.claimIds.length}` : 'link and excerpt withheld'}</text></g>)}
      </svg></div>}
    <div className="card" style={{ marginTop: 12 }}><Detail graph={graph} selected={selected} /></div>
  </div>
}
