import { useEffect, useState } from 'react'
import type { FinalBrief, JudgeDimension, JudgeFailureSource, JudgeOverview, JudgeScore, Judgment } from '../types'
import { ApiError } from '../api'
import { when } from '../analysis/formatters'
import { useAuth, useLoad } from '../hooks'
import type { Tone } from './ui'
import { Badge, Callout, ErrorBox, Loading } from './ui'

/** On-demand, independent quality check of a published brief. It never changes the brief. */

export const GROUPS: [string, [string, string][]][] = [
  ['Truth', [['factual_grounding', 'Grounding'], ['citation_correctness', 'Citations']]],
  ['Evidence', [['source_sufficiency', 'Sufficiency'], ['recency_fit', 'Recency']]],
  ['Meets the need', [['intent_coverage', 'Coverage'], ['overall_usefulness', 'Usefulness']]],
  ['Presentation', [['uncertainty_honesty', 'Honesty'], ['clarity_structure', 'Clarity']]],
]
const FAILURE: Record<JudgeFailureSource, [Tone, string, string]> = {
  RETRIEVAL: ['bad', 'Retrieval', 'the evidence needed was never read'],
  SYNTHESIS: ['caution', 'Synthesis', 'evidence was read but misused or left out'],
  WRITING: ['caution', 'Writing', 'right content, presented poorly'],
  NONE: ['ok', 'None', 'no problem found'],
}
const GROUNDING: Record<string, [Tone, string]> = {
  SUPPORTED: ['ok', 'Supported'], OVERSTATED: ['caution', 'Overstated'],
  UNSUPPORTED: ['bad', 'Unsupported'], NOT_CHECKABLE: ['neutral', 'Not checkable'],
}
const FAILED: Record<string, string> = {
  JUDGE_ALLOWANCE_EXHAUSTED: 'The quality-check allowance is used up, so no check was run.',
  JUDGE_UNAVAILABLE: 'The AI judge could not be reached. Check the Claude key in Administration › Providers.',
  JUDGE_TIMEOUT: 'The judge did not answer in time. Its cost may be unknown.',
  JUDGE_ANSWER_INVALID: 'The judge returned an answer that could not be read.',
  JUDGE_QUEUE_TIMEOUT: 'Other checks were still running, so this one did not start. No cost was recorded.',
  JUDGE_INTERRUPTED: 'The check was interrupted before it finished. Its cost may be unknown.',
  JUDGE_ABANDONED: 'This check never finished (for example, the app restarted). Its cost may be unknown.',
}
const TOP_UPS = [5, 10, 20]
const STEPS = ['Loading the brief and its sources', 'Checking findings against their sources', 'Scoring 8 dimensions', 'Validating the result']

// A check takes a minute or two; keep it alive when the reader switches tabs.
const running = new Map<string, Promise<Judgment>>()
const key = (trackingId: string, briefId: string) => `${trackingId}/${briefId}`

export function Pips({ score }: { score: JudgeScore }) {
  if (score === 'N/A') return <Badge tone="neutral">N/A</Badge>
  const n = Number(score)
  const tone = n >= 4 ? 'ok' : n === 3 ? 'caution' : 'bad'
  return <span className={`pips tone-${tone}`} role="img" aria-label={`${n} out of 5`}>
    {[1, 2, 3, 4, 5].map(i => <i key={i} className={i <= n ? 'on' : ''} />)}<b>{n}</b></span>
}
const Failure = ({ value }: { value: JudgeFailureSource }) => <Badge tone={FAILURE[value][0]}>{FAILURE[value][1]}</Badge>
const settled = (j: Judgment) => j.status === 'COMPLETED' || j.status === 'INVALID'
const money = (j: Judgment) => j.cost_status === 'UNKNOWN' ? 'cost unknown' : j.cost_usd ? `$${Number(j.cost_usd).toFixed(2)}` : '$0.00'

/** One line above the brief: not checked yet, or the latest result with a link to the details. */
export function QualitySummaryLine({ trackingId, briefId, onOpen }: { trackingId: string; briefId: string; onOpen: () => void }) {
  const { api } = useAuth()
  const overview = useLoad(signal => api.judgments(trackingId, briefId, signal), [trackingId, briefId])
  if (!overview.data) return null
  const latest = overview.data.judgments.find(settled)
  const usefulness = latest?.assessment?.dimensions.overall_usefulness
  return <aside className="card quality-line" aria-label="Independent quality check">
    <div><h3>Independent quality check</h3>
      {latest?.assessment && usefulness ? <p className="note quality-meta">Checked {when(latest.completed_at ?? latest.started_at)} · Usefulness <Pips score={usefulness.score} /> · Main issue <Failure value={latest.assessment.overall_failure_source} /></p>
        : <p className="note">Not checked yet. An independent AI judge scores this brief on 8 points; it cannot change it.</p>}</div>
    <button className={latest ? 'quiet' : ''} onClick={onOpen}>{latest ? 'See details →' : 'Check this brief →'}</button>
  </aside>
}

export function QualityTab({ trackingId, brief, onOpenSource }: { trackingId: string; brief: FinalBrief; onOpenSource: (observationRef: string) => void }) {
  const { api, expire } = useAuth()
  const briefId = brief.brief_id
  const overview = useLoad(signal => api.judgments(trackingId, briefId, signal), [trackingId, briefId])
  const [pending, setPending] = useState(() => running.has(key(trackingId, briefId)))
  const [shown, setShown] = useState<string | null>(null)
  const [rerun, setRerun] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    const active = running.get(key(trackingId, briefId))
    if (!active) return
    let live = true
    active.finally(() => { if (live) { setPending(false); overview.reload() } })
    return () => { live = false }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [trackingId, briefId])

  async function run() {
    setError(''); setRerun(false); setShown(null)
    const k = key(trackingId, briefId)
    const call = api.runJudgment(trackingId, briefId)
    running.set(k, call); setPending(true)
    try { const result = await call; setShown(result.id) }
    catch (cause) {
      if (cause instanceof ApiError && cause.status === 401) { expire(); return }
      setError(cause instanceof ApiError && cause.code === 'JUDGE_BUSY' ? 'This brief is already being checked.'
        : cause instanceof ApiError && cause.code === 'JUDGE_UNAVAILABLE' ? 'The quality check is not available on this installation.'
          : 'The check could not be started. Try again.')
    } finally { running.delete(k); setPending(false); overview.reload() }
  }

  if (pending) return <Progress sources={brief.sources.length} findings={brief.content.findings.length} />
  if (overview.error) return <ErrorBox message={overview.error} onRetry={overview.reload} />
  if (!overview.data) return <Loading what="quality checks" />
  const data = overview.data
  const current = data.judgments.find(j => j.id === shown) ?? (rerun ? undefined : data.judgments[0])
  return <div className="quality">
    {error && <Callout tone="bad" role="alert"><p style={{ margin: 0 }}>{error}</p></Callout>}
    {current ? <Result judgment={current} brief={brief} onOpenSource={onOpenSource} onRunAgain={() => setRerun(true)} />
      : <Launcher data={data} onRun={() => void run()} />}
    <Budget data={data} onChanged={overview.reload} />
    <History judgments={data.judgments} current={current?.id} onPick={id => { setRerun(false); setShown(id) }} />
  </div>
}

function Launcher({ data, onRun }: { data: JudgeOverview; onRun: () => void }) {
  return <section className="card" aria-labelledby="judge-h">
    <h2 id="judge-h">Check this brief with an independent AI judge</h2>
    <p>Claude reviews this brief against the pages PIB read, using the 8-part marking scheme. It is a separate opinion: it cannot change, withhold or republish the brief.</p>
    <div className="quality-groups">{GROUPS.map(([group, dims]) => <div key={group}><strong>{group}</strong>{dims.map(d => d[1]).join(' · ')}</div>)}</div>
    {data.unavailable_reason === 'SIMULATED' && <Callout><p style={{ margin: 0 }}><strong>AI judge unavailable with simulated providers.</strong> No result is shown without a real model.</p></Callout>}
    {data.unavailable_reason === 'NOT_ENABLED' && <Callout tone="caution"><p style={{ margin: 0 }}><strong>Quality checks need a budget first.</strong> {data.can_add_budget ? 'Add one below; it is separate from the research allowance.' : 'An administrator can add one.'}</p></Callout>}
    {data.unavailable_reason === 'ALLOWANCE_LOW' && <Callout tone="caution"><p style={{ margin: 0 }}><strong>The quality-check budget is too low for another check.</strong> {data.can_add_budget ? 'Add budget below to continue.' : 'An administrator can add budget.'}</p></Callout>}
    {data.sources > 0 && data.sources_with_text < data.sources && <Callout tone="caution"><p style={{ margin: 0 }}><strong>Page text is available for {data.sources_with_text} of {data.sources} sources.</strong> Grounding and citations can only be checked against sources with stored text; the rest will be marked not checkable.</p></Callout>}
    <div className="quality-launch">
      <p className="quality-cost">Estimated cost <b>about ${Number(data.estimate.typical_usd).toFixed(2)}</b> <span className="note">(at most ${Number(data.estimate.max_usd).toFixed(2)}) · 1–2 minutes · uses the quality-check allowance</span></p>
      <button onClick={onRun} disabled={!data.available}>Run quality check</button>
    </div>
  </section>
}

function Progress({ sources, findings }: { sources: number; findings: number }) {
  const [step, setStep] = useState(0)
  useEffect(() => { const t = setInterval(() => setStep(s => Math.min(s + 1, STEPS.length - 1)), 20000); return () => clearInterval(t) }, [])
  return <section className="card quality" aria-live="polite">
    <h2>Checking this brief…</h2>
    <p className="note">This takes a minute or two. You can open other tabs; the result is saved with the brief.</p>
    <ol className="quality-steps">{STEPS.map((s, i) => <li key={s} className={i < step ? 'done' : i === step ? 'now' : ''}>
      <span className="dot" aria-hidden="true" />{i === 0 ? `Loading the brief and its ${sources} sources` : i === 1 ? `Checking ${findings} findings against their sources` : s}</li>)}</ol>
  </section>
}

function Result({ judgment, brief, onOpenSource, onRunAgain }: { judgment: Judgment; brief: FinalBrief; onOpenSource: (ref: string) => void; onRunAgain: () => void }) {
  const a = judgment.assessment
  const meta = <span className="note">{when(judgment.completed_at ?? judgment.started_at)} · Claude Opus 5.5 · rubric v0.2 · {money(judgment)}</span>
  if (!a) return <section className="card"><div className="quality-head"><h2>Quality check</h2>{meta}</div>
    <Callout tone="caution"><p style={{ margin: 0 }}>{judgment.failure_code && FAILED[judgment.failure_code] || 'The check did not finish.'}</p></Callout>
    <div className="quality-foot"><span className="note">No result was recorded for this check.</span><button className="outline" onClick={onRunAgain}>Run again</button></div></section>
  const label = (ref: string) => { const i = brief.sources.findIndex(s => s.observation_ref === ref); return i >= 0 ? `S${i + 1}` : 'source' }
  const findings = new Map(brief.content.findings.map(f => [f.finding_ref, f]))
  return <>
    <section className="card" aria-labelledby="result-h">
      <div className="quality-head"><h2 id="result-h">Quality check</h2>{meta}</div>
      {judgment.status === 'INVALID' && <Callout tone="caution"><p style={{ margin: 0 }}>The judge's answer broke a marking rule. It is shown as recorded, not corrected.</p>
        <ul>{judgment.validation_errors.map(e => <li key={e}>{e}</li>)}</ul></Callout>}
      <p className="quality-summary">{a.summary}</p>
      <p>Main issue <Failure value={a.overall_failure_source} /> <span className="note">— {FAILURE[a.overall_failure_source][2]}</span></p>
      <div className="quality-score">{GROUPS.map(([group, dims]) => <div className="quality-group" key={group}><h3>{group}</h3>
        <div>{dims.map(([id, name]) => <Dimension key={id} name={name} value={a.dimensions[id]} />)}</div></div>)}</div>
      <p className="note">Select a row to see the judge's evidence.</p>
    </section>
    {a.findings.length > 0 && <section className="card" aria-labelledby="findings-h"><h2 id="findings-h">Findings ({a.findings.length})</h2>
      <ul className="quality-findings">{a.findings.map(v => {
        const f = findings.get(v.finding_ref); const [tone, text] = GROUNDING[v.grounding]
        const ref = f?.citation_observation_refs[0]
        return <li key={v.finding_ref}><Badge tone={tone}>{text}</Badge>
          <div><p>{f?.text ?? v.finding_ref}</p>{v.note && <p className="note">Judge: {v.note}</p>}</div>
          {ref ? <button className="quiet" onClick={() => onOpenSource(ref)}>{label(ref)} →</button> : <span />}</li>
      })}</ul></section>}
    <div className="quality-foot"><span className="note">An independent opinion. It does not change or withhold the brief.</span><button className="outline" onClick={onRunAgain}>Run again</button></div>
  </>
}

function Dimension({ name, value }: { name: string; value?: JudgeDimension }) {
  if (!value) return null
  const why = value.defect.trim()
  return <details className="quality-dim"><summary><span className="name">{name}</span><Pips score={value.score} /><span className={`why${why ? ' has' : ''}`}>{why || '—'}</span></summary>
    {why && <div className="quality-more">Failure source <Failure value={value.failure_source} />{value.evidence.length > 0 && <ul>{value.evidence.map(e => <li key={e}>{e}</li>)}</ul>}</div>}
  </details>
}

function History({ judgments, current, onPick }: { judgments: Judgment[]; current?: string; onPick: (id: string) => void }) {
  if (!judgments.length) return null
  return <details className="card" open={judgments.length > 1}><summary><strong>Earlier checks of this brief ({judgments.length})</strong></summary>
    <ul className="quality-history">{judgments.map(j => {
      const use = j.assessment?.dimensions.overall_usefulness
      return <li key={j.id}><button className="outline" aria-current={j.id === current} onClick={() => onPick(j.id)}>
        <strong>{when(j.completed_at ?? j.started_at)}</strong>
        {use ? <><Pips score={use.score} /> <span className="note">usefulness</span></> : <Badge tone="neutral">{j.status === 'RUNNING' ? 'Running' : 'No result'}</Badge>}
        {j.assessment && <> · <Failure value={j.assessment.overall_failure_source} /></>}
        <span className="note">{money(j)}{j.status === 'INVALID' ? ' · broke a rule' : ''}</span></button></li>
    })}</ul></details>
}

/** The judge's own budget. Academic Demo owner exception: an Admin adds to it here. */
function Budget({ data, onChanged }: { data: JudgeOverview; onChanged: () => void }) {
  const { api, expire } = useAuth()
  const [amount, setAmount] = useState<number | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const b = data.budget
  if (data.unavailable_reason === 'SIMULATED' || (!b && !data.can_add_budget)) return null
  const room = b ? b.max_total_usd - b.max_usd : 100
  async function add() {
    if (!amount) return
    setBusy(true); setError('')
    try { await api.addJudgeBudget(amount); setAmount(null); onChanged() }
    catch (cause) {
      if (cause instanceof ApiError && cause.status === 401) { expire(); return }
      setError(cause instanceof ApiError && cause.code === 'JUDGE_ALLOWANCE_LIMIT' ? 'The budget cannot go above $100 in total.' : 'Budget could not be added. Try again.')
    } finally { setBusy(false) }
  }
  const usd = (n: number) => '$' + n.toFixed(2)
  return <section className="card quality-budget" aria-labelledby="budget-h">
    <h3 id="budget-h">Quality-check budget</h3>
    {b ? <p><b>{usd(b.remaining_usd)}</b> left of {usd(b.max_usd)} <span className="note">· about {b.checks_left} {b.checks_left === 1 ? 'check' : 'checks'} at the maximum cost · {usd(b.spent_usd)} spent</span></p>
      : <p className="note">No budget yet. Checks are paid from a separate budget, not the research allowance.</p>}
    {data.can_add_budget && (amount === null
      ? <div className="quality-topups">{TOP_UPS.filter(u => u <= room).map(u => <button key={u} className="outline" onClick={() => setAmount(u)}>Add {'$' + u}</button>)}
        {room < TOP_UPS[0] && <span className="note">The $100 total limit is reached.</span>}</div>
      : <div className="quality-confirm" role="group" aria-label="Confirm budget"><p>Add <b>{'$' + amount}</b> to the quality-check budget? Checks are charged to your Claude account.</p>
        <button onClick={() => void add()} disabled={busy}>{busy ? 'Adding…' : 'Confirm ' + '$' + amount}</button>
        <button className="quiet" onClick={() => setAmount(null)} disabled={busy}>Cancel</button></div>)}
    {error && <p role="alert" className="note">{error}</p>}
    {b && b.increases.length > 0 && <details><summary className="note">Budget history ({b.increases.length})</summary>
      <ul className="note">{b.increases.map(i => <li key={i.at}>{when(i.at)} · added {'$' + i.usd}</li>)}</ul></details>}
  </section>
}
