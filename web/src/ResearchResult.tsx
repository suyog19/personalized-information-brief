import { useEffect, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { ApiError, request } from './api'
import { activeResearch, readResearch, researchPath, safeSourceUrl } from './research-api'
import type { ResearchAvailability, ResearchProgressStep, ResearchView } from './research-api'
import { BriefInbox } from './BriefInbox'
import { SvgEvidenceGraph } from './OverallAnalysisAdmin'

export function SourceReferences({ run, refs, diagnostic = false, citationOnly = false }: { run: ResearchView; refs: string[]; diagnostic?: boolean; citationOnly?: boolean }) {
  return <ul className="research-sources">{refs.map(ref => {
    const source = run.observations.find(item => item.observation_ref === ref)
    const url = source && safeSourceUrl(source.source_url)
    const license = source?.license_url && safeSourceUrl(source.license_url)
    const mapping = source?.source_mapping_url && safeSourceUrl(source.source_mapping_url)
    return <li key={ref}>{source && url ? <a href={url} target="_blank" rel="noopener noreferrer">{source.source_title || new URL(url).hostname}</a> : source?.snapshot ? `${source.source_title || 'Snapshot'} (local ${source.snapshot.kind} replay)` : 'Source unavailable'}
      {citationOnly && source && <details><summary>Evidence window reference</summary><small>{ref}</small></details>}
      {!citationOnly && source && <small> Retrieved {new Date(source.retrieved_at).toLocaleString()}</small>}
      {!citationOnly && source?.attribution_notice && <small className="utterance">{source.attribution_notice}</small>}
      {!citationOnly && (license || mapping) && <small>{license && <a href={license} target="_blank" rel="noopener noreferrer">Source licence</a>}
        {license && mapping && ' · '}{mapping && (source?.snapshot ? `Original source (attribution only): ${mapping}` : <a href={mapping} target="_blank" rel="noopener noreferrer">Original-source mapping</a>)}</small>}
      {!citationOnly && diagnostic && source?.acquisition_origin && <small>Acquisition: {source.acquisition_origin === 'CONTROLLED_FIXTURE' ? 'Controlled fixture' : source.acquisition_origin === 'INDEPENDENT_ORIGINAL' ? 'Independently acquired original source' : 'Unavailable'}</small>}</li>
  })}</ul>
}

export function SafeResearchSummaryText({ text, run }: { text: string; run: ResearchView }) {
  const admitted = new Set(run.observations.map(source => source.source_url))
  const nodes: ReactNode[] = []
  const pattern = /\[([^\]\n]+)\]\(([^)\s]+)\)/g
  let position = 0
  for (const match of text.matchAll(pattern)) {
    nodes.push(text.slice(position, match.index))
    const url = safeSourceUrl(match[2])
    nodes.push(url && admitted.has(match[2]) ? <a key={match.index} href={url} target="_blank" rel="noopener noreferrer">{match[1]}</a> : match[0])
    position = match.index! + match[0].length
  }
  nodes.push(text.slice(position))
  return <p className="utterance">{nodes}</p>
}

function BriefingSources({ run }: { run: ResearchView }) {
  const groups = new Map<string, ResearchView['observations']>()
  for (const source of run.observations) {
    const key = JSON.stringify([source.source_url, source.license_url || null, source.source_mapping_url || null, source.attribution_notice || null])
    const group = groups.get(key)
    if (group) group.push(source)
    else groups.set(key, [source])
  }
  return !!groups.size && <section aria-label="Briefing sources"><h3>Sources</h3>
    <ol className="research-source-groups">{[...groups.entries()].map(([key, sources]) => <li key={key}>
      <SourceReferences run={run} refs={[sources[0].observation_ref]} />
      <details><summary>Inspected windows and retrieval times ({sources.length})</summary>
        <ul>{sources.map(source => <li key={source.observation_ref}><small>{source.observation_ref}</small><br />
          <time dateTime={source.retrieved_at}>{new Date(source.retrieved_at).toLocaleString()}</time></li>)}</ul>
      </details>
    </li>)}</ol>
  </section>
}

const changeLabels: Record<string, string> = {
  WORLD_CHANGE: 'A real-world development', KNOWLEDGE_CHANGE: 'Our understanding changed',
  SOURCE_CORRECTION: 'A source corrected its report', REPEATED_INFORMATION: 'Repeated reporting',
  HISTORICAL_DISCOVERY: 'An earlier event discovered later', NO_CHANGE: 'No change substantiated',
  INDETERMINATE: 'Insufficient evidence to determine change',
}

export function Developments({ run }: { run: ResearchView }) {
  if (run.status === 'COMPLETED' && run.knowledge_commit === 'CONFLICT') return <section aria-label="What changed"><h3>Reconciliation required</h3>
    <p>Research is retained. Updating reusable understanding needs reconciliation with another investigation. The rejected interpretation is not current understanding; no final brief was published.</p>
  </section>
  if (run.status !== 'COMPLETED' || run.knowledge_commit !== 'COMMITTED' || !run.publication.eligible || !run.developments?.length) return null
  return <section aria-label="What changed"><h3>What changed</h3>
    {run.developments.map((item, index) => <article key={index}>
      <h4>{item.title}</h4>
      {!!item.changes.length && <p>{item.changes.map(change => changeLabels[change] || 'Qualified assessment').join('. ')}</p>}
      {item.previous && <><strong>Previously understood</strong><SafeResearchSummaryText text={item.previous} run={run} /></>}
      {item.understanding_status === 'INVALID' && <p>Prior conclusion invalidated</p>}
      {item.understanding_status === 'SUPERSEDED' && <p>Superseded understanding</p>}
      {item.understanding_status === 'DISPUTED' && <p>Conflicting evidence remains</p>}
      <strong>Understanding recorded by this investigation</strong><SafeResearchSummaryText text={item.recorded || item.current || 'Interpretation unavailable'} run={run} />
      <SafeResearchSummaryText text={item.explanation} run={run} />
      <p className="note">{item.uncertainty}</p><p className="note">Applies to: {item.applicability}</p>
      <p>{item.time.qualification}</p>
      {item.time.effective_from && <p>Effective from {new Date(item.time.effective_from).toLocaleString()}</p>}
      {item.time.planned_for && <p>{item.time.state === 'CANCELLED' ? 'Cancelled plan for' : 'Planned for'} {new Date(item.time.planned_for).toLocaleString()}</p>}
      <p className="note">Investigated through {new Date(item.observed_at).toLocaleString()}.</p>
      <SourceReferences run={run} refs={item.evidence_refs} />
    </article>)}
  </section>
}

const STEP_LABELS: Record<string, string> = {
  'research.checkpoint_resumed': 'Resumed from checkpoint',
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

function StepList({ steps, active, activeText }: { steps: ResearchProgressStep[]; active: boolean; activeText: string }) {
  return <ol className="research-progress">
    {steps.map((step, index) => <li key={index}>
      <span aria-hidden="true">✓ </span><strong>{stepLabel(step)}</strong>
      {step.occurred_at && <small> · {new Date(step.occurred_at).toLocaleTimeString()}</small>}
      {typeof step.latency_ms === 'number' && <small> · {(step.latency_ms / 1000).toFixed(1)} s</small>}
      {step.summary && step.kind !== 'operation.completed' && <div><small>{step.summary}</small></div>}
    </li>)}
    {active && <li aria-live="polite"><span aria-hidden="true">⏳ </span><strong>{activeText}</strong></li>}
  </ol>
}

/** Owner-visible step timeline; stays outside collapsible result sections. */
export function ResearchProgress({ run }: { run: ResearchView }) {
  const steps = run.progress || []
  const active = activeResearch(run)
  if (!steps.length && !active) return null
  const split = steps.findIndex(step => step.kind === 'brief.composition.started')
  const research = split < 0 ? steps : steps.slice(0, split)
  const brief = split < 0 ? [] : steps.slice(split)
  const briefDone = brief.some(step => step.kind === 'brief.publication.completed')
  return <div className="research-progress-panel">
    <h3>Research steps</h3>
    <StepList steps={research} active={active && split < 0} activeText="Research in progress…" />
    {split >= 0 && <><h3>Brief writing steps</h3>
      <StepList steps={brief} active={active && !briefDone} activeText="Writing and checking the brief…" /></>}
  </div>
}

export function ResearchSummary({ run }: { run: ResearchView }) {
  const completed = run.status === 'COMPLETED'
  const published = completed && run.publication.eligible && run.publication.disposition === 'PUBLISHED'
    && run.knowledge_commit !== 'CONFLICT' && run.knowledge_commit !== 'WITHHELD'
  const deliverable = published && !!run.outcome && !!run.briefing
  const limitations = completed ? [...new Set([...(run.outcome?.limitations || []), ...(run.briefing?.limitations || [])])] : []
  return <div className="research-summary">
    <p role="status">{run.status === 'FAILED' && run.publication_stopped_at === 'ATTENTION' ? 'Reviewed research · final brief not published' : run.status === 'FAILED' ? 'Technical failure' : completed && !published ? 'Research completed · publication withheld' : completed && !deliverable ? 'Research completed · briefing unavailable' : completed ?
      run.outcome?.assessment === 'SUFFICIENT' ? 'Supported result' : run.outcome?.assessment === 'PARTIAL' ? 'Partial result' : 'Inconclusive result' :
      run.waiting_for_authority ? 'Research paused temporarily' : run.status === 'QUEUED' ? 'Research queued' : run.status === 'RUNNING' ? 'Research in progress' : run.status.toLowerCase().replaceAll('_', ' ')}</p>
    {run.waiting_for_authority && <p>Authorization is temporarily unavailable. Your progress is preserved. PIB will check again within a bounded recovery period; you can cancel this run.</p>}
    {activeResearch(run) && <p>You can leave and return. This run will be retained for the accepted intent.</p>}
    {run.error && <p>{run.error}</p>}
    {run.final_brief_status === 'WITHHELD' && <p role="status">A final brief could not be prepared faithfully. The evaluated research below is retained.</p>}
    {run.status === 'SUPERSEDED' && <p>This research belongs to an earlier intent and is no longer current.</p>}
    {run.status === 'REVOKED' && <p>Access to this research has been revoked.</p>}
    {run.status === 'COMPLETED' && !published && <p>Result withheld. {run.publication.reason}</p>}
    {!!run.review_report?.length && <details open={run.final_brief_status !== 'PUBLISHED'}>
      <summary>Review report</summary>
      <ol>{run.review_report.map((check, index) => <li key={index}>
        <strong>{check.checkpoint}</strong> · {check.verdict.toLowerCase().replaceAll('_', ' ')}
        {check.withheld && ' · candidate withheld'}
        {check.correction && <small> · Correction {check.correction.toLowerCase()}</small>}
        {!!check.findings?.length && <small> · Findings: {check.findings.join(', ')}</small>}
      </li>)}</ol>
    </details>}
    {published && !deliverable && <p>The retained briefing is unavailable. Refresh research to check the saved result.</p>}
    <Developments run={run} />
    {deliverable && run.briefing && <>
      <h3>{run.briefing.title}</h3><SafeResearchSummaryText text={run.briefing.summary} run={run} />
      <SvgEvidenceGraph findings={run.briefing.findings} observations={run.observations} />
      <ol className="research-findings">{run.briefing.findings.map(finding => <li key={finding.finding_ref}>
        <p className="utterance">{finding.text}</p>
        {run.outcome?.findings.find(item => item.finding_ref === finding.finding_ref)?.uncertainty && <p className="note">{run.outcome.findings.find(item => item.finding_ref === finding.finding_ref)!.uncertainty}</p>}
        <SourceReferences run={run} refs={finding.citation_observation_refs} citationOnly />
      </li>)}</ol>
      <p className="note">Evidence observed through {new Date(run.briefing.observed_through).toLocaleString()}.</p>
    </>}
    {completed && !!run.outcome?.unmet_requirements.length && <><h3>Unresolved requirements</h3><ul>{run.outcome.unmet_requirements.map(text => <li key={text}>{text}</li>)}</ul></>}
    {!!limitations.length && <><h3>Limitations</h3><ul>{limitations.map(text => <li key={text}>{text}</li>)}</ul></>}
    {deliverable && <BriefingSources run={run} />}
  </div>
}

export function ResearchResult({ token, id, etag, onExpired, onBriefsAvailable, library = false }: {
  token: string; id: string; etag?: string; onExpired: () => void
  onBriefsAvailable?: (available: boolean) => void; library?: boolean
}) {
  const [value, setValue] = useState<ResearchAvailability | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [refresh, setRefresh] = useState(0)
  const [sourceMode, setSourceMode] = useState<'LIVE' | 'SNAPSHOT'>('LIVE')
  const sourceSelection = import.meta.env.VITE_PIB_ACADEMIC_DEMO === '1' && value?.source_selection === true
  const inFlight = useRef(false)
  const commandController = useRef<AbortController | null>(null)
  const expired = useRef(onExpired)
  expired.current = onExpired
  const availability = useRef(onBriefsAvailable)
  availability.current = onBriefsAvailable
  useEffect(() => () => { commandController.current?.abort() }, [])
  function failure(cause: unknown) {
    availability.current?.(false)
    if (cause instanceof ApiError && cause.status === 401) expired.current()
    else setError(cause instanceof ApiError && cause.status === 409 ? 'This item has changed. Refresh the saved item before researching.' :
      cause instanceof ApiError && cause.status === 403 ? 'Research is not currently authorized.' :
      cause instanceof ApiError && cause.status === 404 ? 'This research is no longer available.' : 'Research could not be loaded. Refresh to check the retained run before trying again.')
  }
  useEffect(() => {
    const controller = new AbortController()
    let timer: ReturnType<typeof setTimeout>
    setError(''); setValue(null)
    availability.current?.(false)
    async function poll() {
      try {
        const next = await readResearch(id, token, controller.signal)
        if (controller.signal.aborted) return
        setValue(next)
        availability.current?.(next.briefs_available === true)
        if (activeResearch(next.run)) timer = setTimeout(poll, 5000)
      } catch (cause) { if (!controller.signal.aborted) { setValue(null); failure(cause) } }
    }
    void poll()
    return () => { controller.abort(); clearTimeout(timer); availability.current?.(false) }
  }, [token, id, etag, refresh])
  async function command(action: 'start' | 'cancel' | 'rerun' | 'resume' = 'start') {
    if (inFlight.current) return
    inFlight.current = true; setBusy(true); setError('')
    const controller = new AbortController()
    commandController.current = controller
    try {
      const path = action === 'cancel' ? `${researchPath(id)}/${encodeURIComponent(value!.run!.run_id)}/cancel` : researchPath(id)
      const predecessor = value?.on_demand_run_id === undefined ? value?.run?.run_id ?? null : value.on_demand_run_id
      const body = action === 'resume'
        ? (sourceSelection ? { source_mode: sourceMode, previous_run: predecessor, resume_from: value!.run!.run_id } : { resume_from: value!.run!.run_id })
        : action !== 'cancel' && sourceSelection
          ? { source_mode: sourceMode, previous_run: predecessor }
          : action === 'rerun'
            ? { rerun_of: value!.run!.run_id }
            : {}
      const run = await request<ResearchView>(path, token, body, controller.signal, action === 'cancel' ? undefined : { etag })
      if (controller.signal.aborted) return
      setValue(previous => ({ ...previous, available: previous?.available || false, run })); setRefresh(current => current + 1)
    } catch (cause) { if (!controller.signal.aborted) { setValue(null); failure(cause) } }
    finally { inFlight.current = false; if (!controller.signal.aborted) setBusy(false) }
  }
  return <>{value?.briefs_available && <BriefInbox token={token} id={id} refreshKey={`${etag}-${value?.run?.status}-${refresh}`} onExpired={onExpired} library={library} />}
    <section className="research-result" aria-labelledby="research-heading" aria-busy={busy}>
    <h2 id="research-heading">Research</h2>
    {sourceSelection && <label>Research source <select aria-label="Research source" value={sourceMode} disabled={busy || activeResearch(value?.run)} onChange={event => setSourceMode(event.target.value as 'LIVE' | 'SNAPSHOT')}><option value="LIVE">Live Internet</option><option value="SNAPSHOT">Snapshot Library</option></select></label>}
    {value?.run?.source_binding && <p className="note">Research source: {value.run.source_binding.mode === 'SNAPSHOT' ? 'Snapshot Library' : 'Live Internet'}. This attribution belongs to the retained run.</p>}
    {value?.run?.resumed_from && <p className="note">Resumed safely from checkpoint of prior run <code>{value.run.resumed_from}</code> (prior run preserved untouched).</p>}
    {value?.run && <ResearchProgress run={value.run} />}
    {error ? <><p role="alert">{error}</p><button className="quiet" disabled={busy} onClick={() => setRefresh(current => current + 1)}>Refresh research</button></> :
      !value ? <p role="status">Loading research…</p> : value.run ? <>
        {value.run.final_brief_status === 'PUBLISHED' ? <details><summary>Research result</summary><ResearchSummary run={value.run} /></details> : <ResearchSummary run={value.run} />}
        {value.available && value.run.scheduled && ['COMPLETED', 'FAILED', 'CANCELLED', 'REVOKED'].includes(value.run.status) &&
          <button disabled={busy || !etag} onClick={() => void command()}>Research now</button>}
        {activeResearch(value.run) && <button className="quiet" disabled={busy} onClick={() => void command('cancel')}>Cancel research</button>}
        {value.available && !value.run.scheduled && (value.run.rerun_eligible === true || sourceSelection && value.run.demo_again_eligible === true) && (value.run.status === 'COMPLETED' || value.run.status === 'FAILED' || sourceSelection && value.run.status === 'CANCELLED') && <div className="research-rerun">
          {value.run.status === 'FAILED' && !sourceSelection && <p className="note">The server has confirmed that this failed run is settled and eligible for a new attempt.</p>}
          <p className="note" id="research-rerun-notice">This starts a new research run within your approved budget.</p>
          <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
            {value.run.status === 'FAILED' && value.run.resume_eligible === true && (
              <button disabled={busy || !etag} onClick={() => void command('resume')}>
                Resume from checkpoint{value.run.completed_steps ? ` (step ${value.run.completed_steps})` : ''}
              </button>
            )}
            <button className="quiet" disabled={busy || !etag} aria-describedby="research-rerun-notice" onClick={() => void command('rerun')}>Research again</button>
          </div>
        </div>}</> :
      <><p>Not researched yet.</p>{value.available ? <button disabled={busy || !etag} onClick={() => void command()}>Research now</button> :
        <p className="note">Research is currently unavailable under the current execution, source access or budget controls.</p>}</>}
  </section></>
}
