import { useEffect, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import type { RunOutcomeItem } from '../types'
import { UNKNOWN, num, usd } from '../analysis/formatters'
import {
  COVERAGE_TEXT, OUTCOME_TEXT, compareOutcomeRuns, comparisonToCsv, comparisonToMarkdown, contextGrowth, evidenceTotals, kTokens,
  outcomesToCsv, reasonText, runGrowth, shortDate, stageBreakdown, STAGES, summarizeOutcomes, toolTotals, topicOf,
} from '../analysis/run-outcomes'
import { Badge, Callout, Tiles } from '../components/ui'
import { CATEGORICAL, ColumnChart, InlineBar, SegmentedBar, STATUS } from '../components/charts'
import type { Part } from '../components/charts'

const pct = (part: number, whole: number) => (whole ? `${Math.round((part / whole) * 100)}%` : UNKNOWN)
const signed = (n: number) => `${n >= 0 ? '+' : '−'}${num(Math.abs(n))}`
const ROW_LIMIT = 12 // newest runs shown before "Show all", so later sections stay close
const MIN_STEP_RUNS = 3 // steps reached by fewer runs stay in the table but out of the chart

/** A bordered page section with a title, a one-line purpose and its data source. */
export function Panel({ id, title, purpose, source, children }: { id: string; title: string; purpose: string; source: string; children: ReactNode }) {
  return <section className="panel" aria-labelledby={id}>
    <header className="panel-head"><h2 id={id}>{title}</h2><p>{purpose}</p><small>Source: {source}</small></header>
    {children}
  </section>
}

// ---- 1. Runs: one row per research run, with the A/B comparator ----------------------------------

export function RunsPanel({ items, more, onSelectRun }: { items: RunOutcomeItem[]; more: boolean; onSelectRun: (runId: string) => void }) {
  const [a, setA] = useState(''), [b, setB] = useState('')
  const [showAll, setShowAll] = useState(false)
  const [exported, setExported] = useState<{ label: string; text: string; copied: boolean } | null>(null)
  const rowA = items.find(i => i.research_run_ref === a), rowB = items.find(i => i.research_run_ref === b)
  const comparator = useRef<HTMLElement>(null)
  // The comparison renders above the table; bring it into view once both runs are chosen.
  useEffect(() => { if (rowA && rowB) comparator.current?.scrollIntoView?.({ behavior: 'smooth', block: 'start' }) }, [rowA, rowB])
  const shown = showAll ? items : items.slice(0, ROW_LIMIT)

  async function copy(label: string, text: string) {
    let copied = false
    try { if (navigator.clipboard?.writeText) { await navigator.clipboard.writeText(text); copied = true } } catch { copied = false }
    setExported({ label, text, copied })
  }

  return <Panel id="runs-h" title="Runs" purpose="Every research run with its topic, outcome, usage and trace coverage. Click a topic to show only that run; pick A and B to compare two runs."
    source={`runtime run records and operation receipts${more ? ' (newest 500 runs)' : ''}; coverage and prompt versions from the trace index`}>
    {!items.length ? <p className="note">No research runs match this selection.</p> : <>
      {rowA && rowB && <section ref={comparator} className="compare" aria-label="Run comparator">
        <h3>Comparison: A → B</h3>
        <div className="scroll-x"><table>
          <thead><tr><th>Metric</th><th>A</th><th>B</th><th>Δ (B vs A)</th></tr></thead>
          <tbody>{compareOutcomeRuns(rowA, rowB).map(l => <tr key={l.label}><th scope="row">{l.label}</th><td>{l.a}</td><td>{l.b}</td><td>{l.delta}</td></tr>)}</tbody>
        </table></div>
        {(rowA.trace_coverage.status !== 'COMPLETE' || rowB.trace_coverage.status !== 'COMPLETE') &&
          <Callout tone="caution"><p style={{ margin: 0 }}>At least one run's trace data is incomplete. Usage, cost and time above come from the runtime record and are complete; prompt versions come from the trace data and may be missing some.</p></Callout>}
        <p className="actions">
          <button type="button" className="outline" onClick={() => void copy('Comparison (Markdown)', comparisonToMarkdown(rowA, rowB))}>Copy comparison as Markdown</button>{' '}
          <button type="button" className="outline" onClick={() => void copy('Comparison (CSV)', comparisonToCsv(rowA, rowB))}>Copy comparison as CSV</button>{' '}
          <button type="button" className="quiet" onClick={() => { setA(''); setB('') }}>Clear A/B</button>
        </p>
      </section>}
      {(a || b) && !(rowA && rowB) && <p className="note">Choose {a ? 'B' : 'A'} to compare.</p>}
      <div className="scroll-x"><table className="runs-table">
        <caption className="sr-only">Outcome per research run</caption>
        <colgroup><col className="c-compare" /><col className="c-topic" /><col className="c-outcome" /><col className="c-reason" /><col className="c-num" /><col className="c-num" /><col className="c-coverage" /><col className="c-num" /><col className="c-num" /></colgroup>
        <thead><tr><th><span className="sr-only">Compare</span>A / B</th><th>Topic and run</th><th>Outcome</th><th>Stage · reason</th><th>Calls<br /><small>model / tool</small></th><th>Cost<br /><small>model + tools</small></th><th>Trace coverage</th><th>Input tokens<br /><small>total · per research step</small></th></tr></thead>
        <tbody>{shown.map(item => {
          const g = runGrowth(item), c = item.trace_coverage, u = item.usage, ref = item.research_run_ref
          return <tr key={ref}>
            <td className="compare-cell">
              <button type="button" className={`ab${a === ref ? ' on' : ''}`} aria-pressed={a === ref} aria-label={`Set ${topicOf(item)} (${ref}) as A`} onClick={() => setA(ref)}>A</button>
              <button type="button" className={`ab${b === ref ? ' on' : ''}`} aria-pressed={b === ref} aria-label={`Set ${topicOf(item)} (${ref}) as B`} onClick={() => setB(ref)}>B</button>
            </td>
            <td><button type="button" className="link-btn topic-link" title={`Show only this run (${ref})`} aria-label={`Show only this run: ${topicOf(item)}`} onClick={() => onSelectRun(ref)}>{topicOf(item)}</button><br /><small className="nowrap">{shortDate(item.created_at)}{item.source_mode ? ` · ${item.source_mode === 'SNAPSHOT' ? 'Snapshot' : 'Live'}` : ''}</small></td>
            <td><span className="nowrap"><Badge tone={OUTCOME_TEXT[item.outcome].tone}>{OUTCOME_TEXT[item.outcome].label}</Badge></span>
              {item.review && <><br /><small className="nowrap">Review {item.review.verdict}</small>{item.evidence?.requirements ? <><br /><small className="nowrap">{item.evidence.established} of {item.evidence.requirements} req. met</small></> : null}</>}</td>
            <td><strong>{item.stage}</strong><br /><small className="wrap-any">{reasonText(item)}</small></td>
            <td className="nowrap">{u.model_calls ?? UNKNOWN} / {u.tool_calls ?? UNKNOWN}{item.tools && <><br /><small>{item.tools.searches} search<br />{item.tools.inspections} inspect{item.tools.inspections_blocked ? `, ${item.tools.inspections_blocked} blocked` : ''}</small></>}</td>
            <td className="nowrap">{usd(u.cost_usd ?? undefined, 6)}{item.costs?.tool_usd ? <><br /><small>tools {usd(item.costs.tool_usd, 4)}</small></> : null}</td>
            <td><span className="nowrap"><Badge tone={COVERAGE_TEXT[c.status].tone}>{COVERAGE_TEXT[c.status].label}</Badge></span><br />
              <small>{c.captured_model_attempts} of {c.expected_model_attempts} attempts{c.missing_stages.length ? ` · missing: ${c.missing_stages.join(', ')}` : ''}</small></td>
            <td className="nowrap">{u.input_tokens == null ? UNKNOWN : num(u.input_tokens)}{g && <><br /><small>{kTokens(g.first)} → {kTokens(g.last)} · {g.steps} step(s)</small>{g.perStep !== null && <><br /><small>{signed(g.perStep)} per step</small></>}</>}</td>
          </tr>
        })}</tbody>
      </table></div>
      <p className="actions">
        {items.length > ROW_LIMIT && <><button type="button" className="outline" onClick={() => setShowAll(v => !v)}>{showAll ? `Show the newest ${ROW_LIMIT}` : `Show all ${items.length} runs`}</button>{' '}</>}
        <button type="button" className="outline" onClick={() => void copy('Runs (CSV)', outcomesToCsv(items))}>Copy runs as CSV</button>
      </p>
      {exported && <div role="status">{exported.copied ? <p className="note">{exported.label} copied to the clipboard.</p> : <>
        <p className="note">The clipboard is unavailable; copy the {exported.label} text below.</p>
        <textarea readOnly aria-label={exported.label} value={exported.text} rows={8} style={{ width: '100%', fontFamily: 'monospace' }} /></>}</div>}
      <p className="note">Withheld means research finished but the independent review or brief fidelity check refused publication. Failed means the run stopped before a publication decision. Reasons are runtime codes; open the request's Run analysis tab for the full story.</p>
    </>}
  </Panel>
}

// ---- 2. Context growth per research step -----------------------------------------------------------

export function ContextGrowthPanel({ items }: { items: RunOutcomeItem[] }) {
  const growth = contextGrowth(items)
  return <Panel id="growth-h" title="Context growth per research step" purpose="How many input tokens each research-decision call sends as a run takes more steps."
    source="operation receipts of the research-decision calls">
    {!growth.length ? <p className="note">No research-decision receipts with token usage in this selection.</p> : <>
      <ColumnChart title="Median input tokens of the research-decision call, by step" scope={`${items.length} run(s) · n = runs that reached the step`}
        columns={growth.map(g => ({ label: `Step ${g.step}`, value: g.medianInput, muted: g.runs < MIN_STEP_RUNS,
          note: `n=${g.runs}${g.changeFromPrevious === null ? '' : ` · ${signed(g.changeFromPrevious)} vs previous step`}` }))}
        noteHeader="Runs reaching it · change" mutedLegend={`Grey: reached by fewer than ${MIN_STEP_RUNS} runs, so the median is unreliable`} />
      <p className="note">Each research step resends the accumulated context, so input grows with every step. Runs on different prompt versions are mixed here; select one topic to compare like with like.</p>
    </>}
  </Panel>
}

// ---- 3. Where tokens, time and cost go, by stage --------------------------------------------------

const STAGE_SWATCH = Object.fromEntries(STAGES.map((st, i) => [st, CATEGORICAL[i]]))
export function StageBreakdownPanel({ items }: { items: RunOutcomeItem[] }) {
  const rows = stageBreakdown(items)
  const toolCost = items.reduce((a, i) => a + (i.costs?.tool_usd ?? 0), 0)
  const sec = (ms: number) => `${(ms / 1000).toFixed(1)} s`
  const parts = (pick: (r: (typeof rows)[number]) => number): Part[] => rows.map(r => ({ key: r.stage, label: r.stage, value: pick(r), swatch: STAGE_SWATCH[r.stage] }))
  return <Panel id="stages-h" title="Where tokens, time and cost go" purpose="Each model call grouped by the pipeline stage it served: research steps, proposal, independent review and the brief."
    source="operation receipts (complete even when the trace index missed calls)">
    {!rows.length ? <p className="note">No model receipts in this selection.</p> : <>
      <div className="chart-row">
        <SegmentedBar title="Input tokens by stage" parts={parts(r => r.inputTokens)} />
        <SegmentedBar title="Run cost by stage, including paid search tools" parts={[...parts(r => r.costUsd), { key: 'tools', label: 'paid search tools', value: toolCost, swatch: CATEGORICAL[6] }]} format={v => usd(v, 4)} />
      </div>
      <div className="scroll-x"><table>
        <caption className="sr-only">Model calls, tokens, time and cost by stage</caption>
        <thead><tr><th>Stage</th><th>Calls</th><th>Runs</th><th>Input tokens</th><th>Avg input / call</th><th>Output tokens</th><th>Model time</th><th>Cost</th></tr></thead>
        <tbody>{rows.map(r => <tr key={r.stage}><td><span className="swatch-inline" style={{ background: STAGE_SWATCH[r.stage].color }} aria-hidden="true" /> {r.stage}</td>
          <td>{num(r.calls)}</td><td>{num(r.runs)}</td><td>{num(r.inputTokens)}</td><td>{num(Math.round(r.inputTokens / r.calls))}</td><td>{num(r.outputTokens)}</td><td>{sec(r.modelMs)}</td><td>{usd(r.costUsd, 6)}</td></tr>)}</tbody>
      </table></div>
      <p className="note">Model time is the sum of each call's own duration from its receipt, not wall-clock run time. Paid search tools (used by Live Internet runs) cost {usd(toolCost, 4)} in this selection; they appear in the cost bar but have no tokens.</p>
    </>}
  </Panel>
}

// ---- 4. Outcomes, quality and failures ------------------------------------------------------------------

const FAILURE_ROWS = 6
export function OutcomesPanel({ items }: { items: RunOutcomeItem[] }) {
  const [allFailures, setAllFailures] = useState(false)
  const summary = summarizeOutcomes(items)
  const o = summary.outcomes, cov = summary.trace_coverage, v = summary.review_verdicts ?? {}
  const other = (o.IN_PROGRESS ?? 0) + (o.CANCELLED ?? 0) + (o.COMPLETED_NO_BRIEF ?? 0)
  const ev = evidenceTotals(items), tools = toolTotals(items)
  const maxFail = Math.max(0, ...summary.failure_groups.map(g => g.runs))
  const failures = allFailures ? summary.failure_groups : summary.failure_groups.slice(0, FAILURE_ROWS)
  const hasDetail = summary.failure_groups.some(g => g.detail)
  const reviewed = Object.entries(v).filter(([k]) => k !== 'NOT_REVIEWED').reduce((a, [, n]) => a + n, 0)
  return <Panel id="outcomes-h" title="Outcomes, quality and failures" purpose="How runs ended, how the independent review judged them, why runs failed, how the agent used its tools, and whether trace data is complete."
    source="runtime run records, review verdicts and issue counts (no review text), research events and operation receipts">
    {!summary.runs ? <p className="note">No research runs match this selection.</p> : <>
      <div className="chart-row">
        <SegmentedBar title={`Outcome of ${summary.runs} research run(s)`} parts={[
          { key: 'p', label: 'Published', value: o.PUBLISHED ?? 0, swatch: STATUS.good },
          { key: 'w', label: 'Withheld', value: o.WITHHELD ?? 0, swatch: STATUS.caution },
          { key: 'f', label: 'Failed', value: o.FAILED ?? 0, swatch: STATUS.bad },
          { key: 'o', label: 'Other', value: other, swatch: STATUS.neutral }]} />
        <SegmentedBar title={`Independent review verdict (${reviewed} reviewed)`} scope="Live quality signal: the review agent's verdict on each run that reached review" parts={[
          { key: 'a', label: 'Accept', value: v.ACCEPT ?? 0, swatch: STATUS.good },
          { key: 'q', label: 'Qualify', value: v.QUALIFY ?? 0, swatch: STATUS.caution },
          { key: 'r', label: 'Reject', value: v.REJECT ?? 0, swatch: STATUS.bad },
          { key: 'n', label: 'Not reviewed (failed earlier)', value: v.NOT_REVIEWED ?? 0, swatch: STATUS.neutral }]} />
      </div>
      <Tiles tiles={[
        { label: 'Requirements established', value: ev.requirements ? `${ev.established} of ${ev.requirements}` : UNKNOWN, note: ev.requirements ? `${pct(ev.established, ev.requirements)} across ${ev.runs} reviewed run(s)` : 'No reviewed runs' },
        { label: 'Findings per published brief', value: ev.findingsPerPublished === null ? UNKNOWN : num(ev.findingsPerPublished), note: 'Median' },
        { label: 'Searches', value: num(tools.searches), note: tools.searchFailures ? `${tools.searchFailures} did not return results` : 'All returned results' },
        { label: 'Source inspections', value: num(tools.inspections), note: `${tools.blocked} blocked or unavailable · median ${tools.medianInspections ?? 0} per run` },
        { label: 'Snapshot / Live runs', value: `${tools.snapshot} / ${tools.live}` },
      ]} />

      <h3>Failures by error type</h3>
      {summary.failure_groups.length ? <><div className="scroll-x"><table>
        <caption className="sr-only">Failed runs grouped by error code, category and stage</caption>
        <thead><tr><th>Error code</th><th>Category</th><th>Stage where it failed</th>{hasDetail && <th>Why the output was rejected</th>}<th>Runs</th></tr></thead>
        <tbody>{failures.map(g => <tr key={`${g.code}|${g.stage}|${g.detail ?? ''}`}><td><code>{g.code}</code></td><td>{g.category ?? UNKNOWN}</td><td>{g.stage}</td>{hasDetail && <td><small className="wrap-any">{g.detail ?? '—'}</small></td>}<td><InlineBar value={g.runs} max={maxFail} /></td></tr>)}</tbody>
      </table></div>
      {summary.failure_groups.length > FAILURE_ROWS && <p><button type="button" className="quiet" onClick={() => setAllFailures(x => !x)}>{allFailures ? `Show the top ${FAILURE_ROWS}` : `Show all ${summary.failure_groups.length} error types`}</button></p>}</>
        : <p className="note">No failed runs in this selection.</p>}
      {summary.withheld_groups.length > 0 && <><h3>Withheld by the independent review</h3>
        <div className="scroll-x"><table>
          <caption className="sr-only">Withheld runs grouped by the most severe review issue</caption>
          <thead><tr><th>Most severe issue category</th><th>Stage</th><th>Runs</th></tr></thead>
          <tbody>{summary.withheld_groups.map(g => <tr key={`${g.code}|${g.category}`}><td>{g.category ?? UNKNOWN}</td><td>{g.stage}</td><td>{g.runs}</td></tr>)}</tbody>
        </table></div></>}

      <SegmentedBar title="Trace coverage" scope="Model attempts in each run's receipts compared with attempts captured in the trace index" parts={[
        { key: 'c', label: COVERAGE_TEXT.COMPLETE.label, value: cov.COMPLETE ?? 0, swatch: STATUS.good },
        { key: 'p', label: COVERAGE_TEXT.PARTIAL.label, value: cov.PARTIAL ?? 0, swatch: STATUS.caution },
        { key: 'n', label: COVERAGE_TEXT.NOT_CAPTURED.label, value: cov.NOT_CAPTURED ?? 0, swatch: STATUS.bad },
        { key: 'z', label: COVERAGE_TEXT.NO_MODEL_CALLS.label, value: cov.NO_MODEL_CALLS ?? 0, swatch: STATUS.neutral }]} />
      <p className="note">The trace-based Model execution section below undercounts runs marked Partial or Not captured.</p>
    </>}
  </Panel>
}
