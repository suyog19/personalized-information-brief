import { HISTORICAL_BANNER, STUDIES } from '../analysis/historical-study-metadata'
import type { Study } from '../analysis/historical-study-metadata'
import { Badge, Callout } from '../components/ui'

function Parts({ study }: { study: Study }) {
  if (!study.parts.length) return null
  return <div>{study.parts.map(p => { const pct = p.denominator ? (p.numerator / p.denominator) * 100 : 0
    return <div key={p.label}><div><strong>{p.numerator}{p.denominator !== undefined ? ` / ${p.denominator}` : ''}</strong> {p.label}{p.note && <small> ({p.note})</small>}</div>
      {p.denominator !== undefined && <div className="meter" role="img" aria-label={`${p.numerator} of ${p.denominator}`}><div style={{ width: `${pct}%` }} /></div>}</div> })}</div>
}

// Static, dated, source-linked records. No computed trend, composite score or live data.
export function HistoricalEvidence() {
  return <section aria-labelledby="hist-h">
    <h2 id="hist-h">Historical research and evaluation evidence</h2>
    <Callout tone="caution"><p style={{ margin: 0 }}><strong>{HISTORICAL_BANNER}</strong> Each card is a separate study with its own population, rubric and date. They are not one sample, are not comparable with each other, and are never combined into one score or trend.</p></Callout>
    <div className="grid" style={{ gridTemplateColumns: 'repeat(auto-fill, minmax(320px, 1fr))' }}>{STUDIES.map(s => <article key={s.id} className={`card study ${s.kind === 'EXECUTED' ? 'executed' : s.kind === 'PLANNED_NOT_EXECUTED' ? 'planned' : ''}`} aria-label={s.title}>
      <p style={{ margin: 0 }}>{s.kind === 'PLANNED_NOT_EXECUTED' ? <Badge tone="caution">Planned · not executed</Badge> : s.kind === 'SOURCE_INVENTORY' ? <Badge tone="neutral">Source inventory</Badge> : <Badge tone="busy">Historical study</Badge>}</p>
      <h3>{s.title}</h3>
      <p className="note">{s.dated}</p>
      <Parts study={s} />
      <p><strong>{s.headline}</strong></p>
      <dl className="facts"><dt>Population</dt><dd>{s.population}</dd><dt>Evaluator</dt><dd>{s.evaluator}</dd></dl>
      <p className="note"><strong>Limits:</strong> {s.caveat}</p>
      <p className="note">Source: <a href={s.source.url} target="_blank" rel="noopener noreferrer">{s.source.label}</a> (private repository; authorized viewers only) · course topic {s.course}</p>
    </article>)}</div>
  </section>
}

export function EvidencePage() {
  return <div><h1>Evaluation evidence</h1><p className="note">Dated records copied from reports in the project repository. They are context for the live product, not measurements of it.</p><HistoricalEvidence /></div>
}
