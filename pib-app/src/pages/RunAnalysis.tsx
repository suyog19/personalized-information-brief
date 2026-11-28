import { lazy, Suspense, useState } from 'react'
import type { ResearchProgressStep, ResearchView } from '../types'
import { DISPOSITION_TEXT, active, deriveStages, disposition, qualifiers, usageTiles } from '../analysis/run-view-model'
import type { StageId } from '../analysis/run-view-model'
import { humanize, when } from '../analysis/formatters'
import { useAuth } from '../hooks'
import { Badge, Callout, DispositionBadge, StageBadge, Tiles } from '../components/ui'
import { Timeline } from '../components/Timeline'
import { browserSession } from '../config'
import { Developments } from '../components/ResearchFindings'

const TraceWaterfall = browserSession ? null : lazy(async () => ({
  default: (await import('../admin/OverallAnalysisAdmin')).RunLlmWaterfall,
}))

const STEP_LABELS: Record<string, string> = {
  'research.decision': 'Researcher decided', 'research.search': 'Web search', 'research.inspect': 'Page read',
  'evaluation.started': 'Independent review started', 'evaluation.completed': 'Independent review finished',
  'research.gap-recovery.admission': 'Gap recovery check', 'research.correction.admission': 'Correction check',
  'publication.decision': 'Research approved for brief writing',
  'brief.composition.started': 'Brief writing started', 'brief.composition.completed': 'Brief writing finished',
  'brief.publication.completed': 'Brief publication',
}

function stepLabel(step: ResearchProgressStep): string {
  if (step.kind !== 'operation.completed') return STEP_LABELS[step.kind] || step.kind
  if (step.operation === 'propose') return 'Findings drafted from inspected pages'
  if (step.operation === 'review') return 'Independent reviewer assessed the findings'
  const match = /^brief:(compose|fidelity):(\d+)$/.exec(step.operation || '')
  if (!match) return 'Model step completed'
  const draft = Number(match[2]) + 1
  return match[1] === 'compose' ? `Brief draft ${draft} written` : `Fidelity check of draft ${draft} done`
}

export function LiveProgressPanel({ run }: { run: ResearchView }) {
  const steps = run.progress ?? []
  const isRunning = active(run)
  if (!steps.length && !isRunning) return null
  const split = steps.findIndex(s => s.kind === 'brief.composition.started')
  const research = split < 0 ? steps : steps.slice(0, split)
  const brief = split < 0 ? [] : steps.slice(split)
  const briefDone = brief.some(s => s.kind === 'brief.publication.completed')
  const renderSteps = (list: ResearchProgressStep[], activeFlag: boolean, activeText: string) => (
    <ol>{list.map((s, i) => <li key={i}>
      <span aria-hidden="true">✓ </span><strong>{stepLabel(s)}</strong>
      {s.occurred_at && <small> · {new Date(s.occurred_at).toLocaleTimeString()}</small>}
      {typeof s.latency_ms === 'number' && <small> · {(s.latency_ms / 1000).toFixed(1)} s</small>}
      {s.summary && s.kind !== 'operation.completed' && <div><small className="utterance">{s.summary}</small></div>}
    </li>)}{activeFlag && <li aria-live="polite"><span aria-hidden="true">⏳ </span><strong>{activeText}</strong></li>}</ol>
  )
  return <section className="card" aria-label="Owner-visible step progress" style={{ marginBottom: 16 }}>
    <h3 style={{ marginTop: 0 }}>Research steps</h3>
    {renderSteps(research, isRunning && split < 0, 'Research in progress…')}
    {split >= 0 && <><h3>Brief writing steps</h3>{renderSteps(brief, isRunning && !briefDone, 'Writing and checking the brief…')}</>}
  </section>
}

function RunTraceWaterfall({ runId, go }: { runId: string; go: (path: string) => void }) {
  const { session, capabilities, expire } = useAuth()
  if (!TraceWaterfall || !capabilities.admin || !capabilities.trace) return null
  return <Suspense fallback={<p role="status">Loading execution waterfall…</p>}>
    <TraceWaterfall token={session.accessToken} runId={runId} onExpired={expire}
      onInspect={go} />
  </Suspense>
}

function StageStrip({ run, detail, selected, onSelect }: { run: ResearchView; detail: boolean; selected: StageId | null; onSelect: (id: StageId | null) => void }) {
  const stages = deriveStages(run, detail)
  return <section aria-labelledby="stages-h"><h2 id="stages-h">Observed journey</h2>
    <p className="note">Status comes from fields recorded on this run. A stage downstream never implies an upstream one, and nothing is marked complete because a later step exists.</p>
    <ol className="stages">{stages.map((s, i) => <li key={s.id}>
      <button className="stage" aria-pressed={selected === s.id} onClick={() => onSelect(selected === s.id ? null : s.id)}>
        <small>{i + 1}</small> <strong>{s.label}</strong><br /><StageBadge status={s.status} /><br /><small>{s.detail}</small></button></li>)}</ol>
    {selected && <p className="note" role="status">Showing recorded events for {stages.find(s => s.id === selected)!.label} only. <button className="quiet" onClick={() => onSelect(null)}>Clear</button></p>}
  </section>
}

function Why({ run, detail }: { run: ResearchView; detail: boolean }) {
  const published = disposition(run).startsWith('PUBLISHED')
  const findings = run.outcome?.findings ?? []; const unmet = run.outcome?.unmet_requirements ?? []
  const limits = [...new Set([...(run.outcome?.limitations ?? []), ...(run.briefing?.limitations ?? [])])]
  const ev = run.evaluation
  const attempts = run.composition?.attempts.filter(a => a.fidelity || a.withholding_reason) ?? []
  return <section aria-labelledby="why-h"><h2 id="why-h">Why it reached this outcome</h2>
    <div className="two">
      <div className="card"><h3 style={{ marginTop: 0 }}>{published ? 'Supported findings' : 'Findings proposed by the research agent'} <Badge tone="neutral">{findings.length}</Badge></h3>
        {!published && findings.length > 0 && <Callout tone="caution"><p style={{ margin: 0 }}><strong>Not published.</strong> These are the research agent's proposed findings, shown for inspection. They are not a published answer{run.evaluation ? <> and the independent reviewer's verdict was <strong>{run.evaluation.verdict}</strong></> : null}.</p></Callout>}
        {findings.length ? <ol>{findings.map(f => <li key={f.finding_ref}><span className="utterance">{f.claim}</span>{f.uncertainty && <><br /><small className="utterance">Uncertainty: {f.uncertainty}</small></>}</li>)}</ol> : <p>{published && !run.outcome ? 'The research findings are not included in this view. The published brief carries the supported content.' : 'No supported findings are recorded.'}</p>}</div>
      <div className="card"><h3 style={{ marginTop: 0 }}>Still unanswered <Badge tone={unmet.length ? 'caution' : 'neutral'}>{unmet.length}</Badge></h3>
        {unmet.length ? <ul>{unmet.map((t, i) => <li key={i} className="utterance">{t}</li>)}</ul> : <p>No unmet requirement is recorded.</p>}
        {limits.length > 0 && <><h3>Limitations</h3><ul>{limits.map((t, i) => <li key={i} className="utterance">{t}</li>)}</ul></>}</div>
    </div>
    <p className="note">Counts are of recorded items. They are not a coverage percentage: one finding can serve several requirements. Per-requirement coverage scoring is unavailable from this data.</p>

    <h3>Independent review</h3>
    {!ev && !detail ? <p>The independent evaluation record is not included in the view available to this account. That does not mean no review took place.</p> : !ev ? <p>No independent evaluation is recorded for this run.</p> : <div className="card">
      <p><strong>Verdict: {ev.verdict}</strong> <small>· criteria {ev.criteria_version} · {when(ev.evaluated_at)}</small></p>
      {ev.summary && <p className="utterance">{ev.summary}</p>}
      {ev.caveats?.length ? <ul>{ev.caveats.map((t, i) => <li key={i} className="utterance">{t}</li>)}</ul> : null}
      {ev.issues.length ? <ul>{ev.issues.map((i, n) => <li key={n}><Badge tone={i.severity === 'CAVEAT' ? 'caution' : 'bad'}>{i.severity}</Badge> <span className="utterance">{i.message}</span></li>)}</ul> : <p>No objections were reported. This does not establish human acceptance.</p>}
      {ev.checkpoints.length > 0 && <details><summary>Observed checkpoints ({ev.checkpoints.length})</summary><ul>{ev.checkpoints.map((c, n) => <li key={n}><strong>{c.name} · {c.status}</strong><br /><span className="utterance">{c.summary}</span></li>)}</ul></details>}
    </div>}
    {(ev || detail) && <p className="note">A reviewer ACCEPT is not the same as publication. See the publication decision below.</p>}

    <h3>Publication and fidelity</h3>
    <div className="card"><p><strong>{humanize(run.publication.disposition)}</strong> · {run.publication.eligible ? 'eligible' : 'not eligible'}</p><p className="utterance">{run.publication.reason}</p>
      {attempts.map(a => <div key={a.operation_ref}><hr /><p>Composition attempt {a.attempt + 1}{a.model ? ` · ${a.provider ?? 'Unknown'} / ${a.model}` : ''}</p>
        {a.withholding_reason && <p className="utterance">{a.withholding_reason}</p>}
        {a.fidelity && <><p>Fidelity <strong>{a.fidelity.verdict}</strong>: <span className="utterance">{a.fidelity.summary}</span></p>
          {a.fidelity.objections.length > 0 && <ul>{a.fidelity.objections.map((o, n) => <li key={n}><Badge tone="caution">{o.severity}</Badge> {o.category}: <span className="utterance">{o.message}</span></li>)}</ul>}</>}</div>)}
      {!run.composition && !detail && <p className="note">The composition and fidelity receipts are not included in the view available to this account.</p>}
      {run.composition && <p className="note">Composer {run.composition.composer_version} · fidelity {run.composition.fidelity_version}</p>}</div>
  </section>
}

export function RunAnalysis({ run, detail, latestLabel, onOpenSources, go }: { run: ResearchView; detail: boolean; latestLabel: string; onOpenSources: (ref?: string) => void; go: (path: string) => void }) {
  const [stage, setStage] = useState<StageId | null>(null)
  const d = disposition(run); const quals = qualifiers(run)
  return <div>
    <header>
      <p className="note">Run analysis · {latestLabel}</p>
      <h2 style={{ marginTop: 0 }}>Run <code>{run.run_id}</code></h2>
      <p><DispositionBadge value={d} />{' '}<Badge tone="neutral">Status {humanize(run.status)}</Badge>{' '}
        {run.source_binding && <Badge tone="neutral">{run.source_binding.mode === 'SNAPSHOT' ? 'Snapshot Library (not live)' : 'Live Internet'}</Badge>}</p>
      <p className="note">Accepted intent version {run.canonical_version}.{run.evaluation && <> Evaluated {when(run.evaluation.evaluated_at)}.</>}{run.retention_until && <> Retained until {when(run.retention_until)}.</>}</p>
    </header>
    {quals.map(q => <Callout key={q} tone={d === 'FAILED' || /WITHHELD/.test(q) ? 'bad' : 'caution'}><p style={{ margin: 0 }}>{q}</p></Callout>)}
    {run.error && <Callout tone="bad" role="alert"><p style={{ margin: 0 }}>{run.error}</p></Callout>}
    <h2>Usage for this run</h2>
    <Tiles tiles={usageTiles(run)} />
    <p className="note">Runtime recorded cost and the reservation ceiling are different things and are never added. They are not a provider invoice. Unknown means the value was not provided.</p>
    {!detail && <Callout tone="caution"><p style={{ margin: 0 }}><strong>Detailed run records are not available to this account.</strong> The event history, independent evaluation and composition receipts are included only in the Research Workbench view, which this account is not permitted to read. Their absence below is <em>not</em> evidence that nothing happened. The outcome, publication decision, sources and usage shown here are the owner-visible record.</p></Callout>}
    <LiveProgressPanel run={run} />
    <Developments run={run} />
    <RunTraceWaterfall key={run.run_id} runId={run.run_id} go={go} />
    <StageStrip run={run} detail={detail} selected={stage} onSelect={setStage} />
    {detail ? <Timeline run={run} stageFilter={stage} onSelectEvidence={onOpenSources} /> : <section aria-labelledby="timeline-h"><h2 id="timeline-h">Recorded events</h2><p>The recorded event timeline and replay need Research Workbench access and are unavailable for this account.</p></section>}
    <Why run={run} detail={detail} />
    <p style={{ marginTop: 24 }}><button className="outline" onClick={() => onOpenSources()}>Explore claims and sources →</button></p>
    <p className="note">Status label: {DISPOSITION_TEXT[d].label}</p>
  </div>
}
