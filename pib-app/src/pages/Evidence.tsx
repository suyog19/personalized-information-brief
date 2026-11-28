import type { ReactElement } from 'react'
import { HISTORICAL_BANNER, STUDIES } from '../analysis/historical-study-metadata'
import type { Study } from '../analysis/historical-study-metadata'
import { CALIBRATION, INTENT_EVALUATION, PERSONALIZATION, PUBLICATION_QUALITY } from '../analysis/historical-evidence'
import type { PersonalizationGroup } from '../analysis/historical-evidence'
import { Badge, BarChart, Callout } from '../components/ui'

// Academic subject labels only; no official syllabus identifiers are claimed.
const SUBJECT: Record<string, string> = {
  'intent-dev-val': 'Machine Learning evaluation · Development/Validation separation · repeated observations',
  'judge-calibration': 'Evaluator calibration · inter-rater agreement · overfitting',
  'product-round-2': 'Outcome analysis · denominator discipline · uncertainty',
  'personalization-staged-18': 'Controlled experiments · baselines · confounding',
  't0-v2-sources': 'Data provenance and licensing',
}

function Parts({ study }: { study: Study }) {
  if (!study.parts.length) return null
  return <div>{study.parts.map(p => { const pct = p.denominator ? (p.numerator / p.denominator) * 100 : 0
    return <div key={p.label}><div><strong>{p.numerator}{p.denominator !== undefined ? ` / ${p.denominator}` : ''}</strong> {p.label}{p.note && <small> ({p.note})</small>}</div>
      {p.denominator !== undefined && <div className="meter" role="img" aria-label={`${p.numerator} of ${p.denominator}`}><div style={{ width: `${pct}%` }} /></div>}</div> })}</div>
}

function Source({ s }: { s: { label: string; url: string } }) {
  return <>Source: <a href={s.url} target="_blank" rel="noopener noreferrer">{s.label}</a> (private repository; authorized viewers only)</>
}

// 1. Development and Validation are separate partitions with their own denominators; repeatability is its own result.
function IntentPanel() {
  const e = INTENT_EVALUATION
  return <div>
    <p className="note"><strong>Question:</strong> how did one historical agent version score on frozen Development and Validation corpora, and were Validation results repeatable? <strong>Historical evidence.</strong> {e.dated} {e.version}</p>
    <div className="two">
      <BarChart title="Development: whole-record outcomes" scope={`${e.development.total} records, 1 trial each · denominator ${e.development.total}`} bars={e.development.outcomes.map(o => ({ label: `${o.label} (of ${e.development.total})`, value: o.count }))} />
      <BarChart title="Validation: whole-record trial outcomes" scope={`${e.validation.total} trials = ${e.validation.scenarios} scenarios × ${e.validation.trialsEach} · denominator ${e.validation.total}`} bars={e.validation.outcomes.map(o => ({ label: `${o.label} (of ${e.validation.total})`, value: o.count }))} />
    </div>
    <p className="note">Development PASS {e.development.outcomes[0].count}/{e.development.total}; Validation PASS {e.validation.outcomes[0].count}/{e.validation.total} trials. FAIL counts are not stated as a headline in the report: Development FAIL is derived ({e.development.outcomes[1].note}); Validation FAIL is {e.validation.outcomes[1].note}. REVIEW_REQUIRED is not a pass.</p>
    <h4>Validation repeatability (scenario level, denominator {e.repeatability.scenarios} scenarios)</h4>
    <div className="scroll-x"><table><caption className="sr-only">Validation scenarios by three-trial outcome</caption><thead><tr><th>Three-trial result</th><th>Scenarios</th></tr></thead>
      <tbody>{e.repeatability.groups.map(g => <tr key={g.label}><td>{g.label}</td><td>{g.count} of {e.repeatability.scenarios}</td></tr>)}</tbody></table></div>
    <p className="note">{e.validation.total} trials are not {e.validation.total} independent scenarios. Only {e.repeatability.groups[0].count} of {e.repeatability.scenarios} scenarios passed all three trials.</p>
    <p className="note"><strong>Limits:</strong> {e.limits}</p>
    <p className="note"><Source s={e.source} /></p>
  </div>
}

// 2. Raw agreement counts only; criterion names are exactly as reported.
function CalibrationPanel() {
  const c = CALIBRATION
  const bars = [{ label: 'Whole result — before', value: c.wholeBefore }, { label: 'Whole result — after', value: c.wholeAfter },
    ...c.criteria.flatMap(k => [{ label: `${k.name} — before`, value: k.before }, { label: `${k.name} — after`, value: k.after }])]
  return <div>
    <p className="note"><strong>Question:</strong> how closely did the LLM evaluator agree with human labels before and after calibration? <strong>Historical evidence.</strong> {c.dated} Sample: {c.records} frozen human-labelled records. {c.version}</p>
    <BarChart title="Agreement with human labels, before vs after calibration" scope={`Each bar counts agreeing records out of ${c.records} · one calibration set, reused`} bars={bars} />
    <p><strong>Whole-result agreement: {c.wholeBefore}/{c.records} before, {c.wholeAfter}/{c.records} after.</strong> Criterion-level agreement did not improve everywhere:</p>
    <div className="scroll-x"><table><caption className="sr-only">Criterion-level agreement before and after calibration, out of {c.records}</caption>
      <thead><tr><th>Criterion</th><th>Before</th><th>After</th></tr></thead>
      <tbody>{c.criteria.map(k => <tr key={k.name}><td>{k.name}</td><td>{k.before}/{c.records}</td><td>{k.after}/{c.records}{k.after < k.before ? ' (lower)' : ''}</td></tr>)}</tbody></table></div>
    <p className="note"><strong>Remaining disagreements:</strong> all in record {c.remaining.record} (human {c.remaining.human}, model {c.remaining.model}) on {c.remaining.criteria.join(', ')}.</p>
    <p className="note"><strong>Limits:</strong> {c.limits}</p>
    <p className="note"><Source s={c.source} /></p>
  </div>
}

// 3. Three mutually exclusive categories with the same denominator; 7/10 is an annotation, not a fourth bar.
function PublicationPanel() {
  const q = PUBLICATION_QUALITY
  return <div>
    <p className="note"><strong>Question:</strong> of ten information needs in one historical round, how many were published, and how fully supported were they? <strong>Historical evidence</strong> from a selected cohort.</p>
    <BarChart title="Round 2 outcomes (mutually exclusive)" scope={`Selected historical cohort · every category out of ${q.total} needs`} bars={q.categories.map(c => ({ label: `${c.label} (of ${q.total})`, value: c.count }))} />
    <p className="note">Annotation (not an additional category): {q.publishedAnnotation.published} of {q.publishedAnnotation.total} were published, but only {q.categories[0].count} were fully supported.</p>
    <p className="note"><strong>Limits:</strong> {q.limits}</p>
    <p className="note"><Source s={q.source} /></p>
  </div>
}

const PANELS: Record<string, (() => ReactElement) | undefined> = { 'intent-dev-val': IntentPanel, 'judge-calibration': CalibrationPanel, 'product-round-2': PublicationPanel }
const usd = (n?: number) => (n === undefined ? '—' : `USD ${n.toFixed(6)}`)

function GroupCard({ g }: { g: PersonalizationGroup }) {
  const pairs = g.id === 'pers-b'
  return <article className="card study executed" aria-label={g.title}>
    <p style={{ margin: 0 }}><Badge tone="busy">Historical · {g.id === 'pers-a' ? 'matched pair (N = 1)' : g.id === 'pers-b' ? 'Development, matched + descriptive' : 'Development, descriptive only'}</Badge></p>
    <h3>{g.title}</h3><p className="note">{g.dated}</p>
    <p><strong>{g.headline}</strong></p>
    <dl className="facts"><dt>Design</dt><dd>{g.design}</dd><dt>Evaluator</dt><dd>{g.evaluator}</dd><dt>Causal benefit</dt><dd>{g.causal}</dd></dl>
    {g.journeys.length > 0 && <div className="scroll-x"><table><caption className="sr-only">{g.title}: journeys and measured quantities</caption>
      <thead><tr><th>Journey</th><th>{pairs ? 'Arm' : 'Profile'}</th><th>Published</th>{g.journeys.some(j => j.calls !== undefined) && <th>Calls</th>}<th>Tracked exposure</th>{g.journeys.some(j => j.seconds !== undefined) && <th>Seconds</th>}<th>Independent assessment</th></tr></thead>
      <tbody>{g.journeys.map(j => <tr key={j.id}><td>{j.id}</td><td>{j.arm}</td><td>{j.result}</td>{g.journeys.some(x => x.calls !== undefined) && <td>{j.calls ?? '—'}</td>}<td>{usd(j.usd)}</td>{g.journeys.some(x => x.seconds !== undefined) && <td>{j.seconds ?? '—'}</td>}<td>{j.assessment}</td></tr>)}</tbody></table></div>}
    {g.journeys.some(j => j.usd !== undefined) && <BarChart title="Tracked exposure per journey (USD)" scope={`${g.title} only · ${g.journeys.length} journeys · usage/tariff accounting, not an invoice`} bars={g.journeys.map(j => ({ label: `${j.id} ${j.arm}`, value: Number(j.usd!.toFixed(3)) }))} unit=" USD" />}
    {g.totals && <p className="note">{g.totals}</p>}
    <p className="note"><strong>Limits:</strong> {g.limits}</p>
    <p className="note"><Source s={g.source} /></p>
  </article>
}

function PersonalizationEvidence() {
  return <section aria-labelledby="pers-h">
    <h2 id="pers-h">Personalization evidence</h2>
    <Callout tone="caution"><p style={{ margin: 0 }}><strong>Three separate evidence groups; nothing is averaged, pooled or turned into an uplift percentage.</strong> The question is whether personalization (ON versus OFF) helped. These studies differ in design, evaluator and domain, and none establishes a causal benefit or harm. Matched comparisons are distinguished from descriptive observations; independent agent assessment is not human evaluation; PARTIAL and SUFFICIENT publications are different outcomes; all of this is Development evidence, not untouched Validation.</p></Callout>
    <div className="grid" style={{ gridTemplateColumns: 'repeat(auto-fill, minmax(340px, 1fr))' }}>{PERSONALIZATION.map(g => <GroupCard key={g.id} g={g} />)}</div>
  </section>
}

// Static, dated, source-linked records. No computed trend, composite score or live data.
export function HistoricalEvidence() {
  return <section aria-labelledby="hist-h">
    <h2 id="hist-h">Historical research and evaluation evidence</h2>
    <Callout tone="caution"><p style={{ margin: 0 }}><strong>{HISTORICAL_BANNER}</strong> Each card is a separate study with its own population, rubric and date. They are not one sample, are not comparable with each other, and are never combined into one score or trend. Conceptual alignment with frameworks such as the NIST AI RMF (independent evaluation, uncertainty) is illustrative only: PIB is not claimed to comply with or implement any standard.</p></Callout>
    <div className="grid" style={{ gridTemplateColumns: 'repeat(auto-fill, minmax(320px, 1fr))' }}>{STUDIES.map(s => { const Panel = PANELS[s.id]
      return <article key={s.id} className={`card study ${s.kind === 'EXECUTED' ? 'executed' : s.kind === 'SOURCE_INVENTORY' ? '' : 'planned'}`} aria-label={s.title} style={Panel ? { gridColumn: '1 / -1' } : undefined}>
        <p style={{ margin: 0 }}>{s.kind === 'PLANNED_NOT_EXECUTED' ? <Badge tone="caution">Planned · not executed</Badge> : s.kind === 'PARTIALLY_EXECUTED' ? <Badge tone="caution">Partly executed · Development only</Badge> : s.kind === 'SOURCE_INVENTORY' ? <Badge tone="neutral">Source inventory</Badge> : <Badge tone="busy">Historical study</Badge>}</p>
        <h3>{s.title}</h3>
        <p className="note">{s.dated}</p>
        {Panel ? <Panel /> : <>
          <Parts study={s} />
          <p><strong>{s.headline}</strong></p>
          <dl className="facts"><dt>Population</dt><dd>{s.population}</dd><dt>Evaluator</dt><dd>{s.evaluator}</dd></dl>
          <p className="note"><strong>Limits:</strong> {s.caveat}</p>
          <p className="note"><Source s={s.source} /></p></>}
        <p className="note">Subjects: {SUBJECT[s.id] ?? 'Evaluation'}</p>
      </article> })}</div>
    <PersonalizationEvidence />
  </section>
}

export function EvidencePage() {
  return <div><h1>Evaluation evidence</h1><p className="note">Dated records copied from reports in the project repository. They are context for the live product, not measurements of it.</p><HistoricalEvidence /></div>
}
