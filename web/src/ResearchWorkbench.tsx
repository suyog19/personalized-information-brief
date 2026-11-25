import { useEffect, useRef, useState } from 'react'
import { ApiError, request } from './api'
import { ResearchSummary, SourceReferences } from './ResearchResult'
import { activeResearch } from './research-api'
import type { ResearchView } from './research-api'
import { BriefContent } from './BriefInbox'
import type { FinalBrief } from './BriefInbox'
import { RunLlmWaterfall, SvgEvidenceGraph } from './OverallAnalysisAdmin'

type Meaning = { text: string; authority: string; evidence_refs: string[] }
type Requirement = { meaning: Meaning; strength: string; polarity: string; condition?: Meaning | null }
export type Workbench = {
  brief_history?: (FinalBrief & { run_ref: string; outcome_ref: string; research_review_ref: string; research_eligibility: string; composition: ResearchView['composition'] })[]
  monitoring?: {
    status: string; reason: string
    schedule?: { schedule_ref: string; version: string; canonical_version: number; plan_run_ref?: string } | null
    plans?: { run_ref: string; revoked_at?: string | null; data: { version: string; accepted_plan: {
      plan_ref: string; required_capabilities: string[]; valid_until: string
      recurrence: { kind: string; timezone: string; interval_minutes?: number | null; starts_at: string; expires_at: string | null }
    } } }[]
    history: { occurrence_ref: string; due_at: string; status: string; decision: string; run_ref?: string | null }[]
    executions?: ResearchView[]; transitions?: { status: string; reason: string; occurred_at: string }[]
  } | null
  tracking_id: string; research_status: string; research?: ResearchView | null; research_available?: boolean
  canonical: {
    canonical_ref: string; version: number; provenance_refs: string[]
    semantic_payload: {
      goal?: Meaning | null; subjects: Meaning[]; requirements: Requirement[]; source_requirements: Requirement[]
      geography?: Meaning | null; temporal_scope?: Meaning | null; lifecycle: string
      lifecycle_basis?: Meaning | null; cadence?: Meaning | null; delivery?: Meaning | null
      unresolved_items: { item_ref: string; target: string; reason: string }[]
    }
  }
  conversation: {
    status: 'PARTIAL' | 'UNAVAILABLE'; limitations: string[]
    turns: { role: 'user' | 'assistant'; text: string; evidence_ref: string; recorded_at?: string | null }[]
  }
}
const views = ['Conversation', 'Finalized intent', 'Research activity', 'Final result', 'Evaluation', 'Monitoring'] as const

export function ResearchWorkbench({ token, id, etag, onExpired, onBack, traceAdmin = false }: {
  token: string; id: string; etag?: string; onExpired: () => void; onBack: () => void; traceAdmin?: boolean
}) {
  const [value, setValue] = useState<Workbench | null>(null)
  const [error, setError] = useState('')
  const [view, setView] = useState<typeof views[number]>('Conversation')
  const [reload, setReload] = useState(0)
  const [exportBusy, setExportBusy] = useState(false)
  const [exportStatus, setExportStatus] = useState('')
  const [selectedRun, setSelectedRun] = useState(() => new URLSearchParams(location.search).get('run_id') || '')
  const [runInput, setRunInput] = useState(selectedRun)
  const readPath = `/api/v1/tracking/${id}/workbench${selectedRun ? `?run_id=${encodeURIComponent(selectedRun)}` : ''}`
  const exportController = useRef<AbortController | null>(null)
  const exportInFlight = useRef(false)
  const heading = useRef<HTMLHeadingElement>(null)
  useEffect(() => () => { exportController.current?.abort() }, [token, id, etag, selectedRun])
  useEffect(() => {
    const controller = new AbortController()
    setValue(null); setError('')
    let timer: ReturnType<typeof setTimeout>
    function poll() { void request<Workbench>(readPath, token, undefined, controller.signal, { etag })
      .then(result => { if (!controller.signal.aborted) {
        if (selectedRun && result.research?.run_id !== selectedRun) {
          setValue(null); setError('The requested saved run is unavailable. No other attempt was substituted.'); return
        }
        setValue(result)
        if (activeResearch(result.research)) timer = setTimeout(poll, 5000)
      } })
      .catch(cause => {
        if (controller.signal.aborted) return
        setValue(null)
        if (cause instanceof ApiError && cause.status === 401) onExpired()
        else setError(cause instanceof ApiError && cause.status === 409 ?
          'This item has changed. Return to the saved item and refresh.' :
          cause instanceof ApiError && cause.status === 404 ? 'Research details are unavailable.' :
          'Research details could not be loaded. Return to the saved item and try again.')
      }) }
    poll()
    return () => { controller.abort(); clearTimeout(timer) }
  }, [token, id, etag, reload, readPath]) // onExpired is an event callback, not a read dependency.
  const loaded = !!value
  useEffect(() => { heading.current?.focus() }, [view, loaded, error])
  async function exportRecord() {
    if (exportInFlight.current || !value?.research || !etag) return
    exportInFlight.current = true; setExportBusy(true); setExportStatus('')
    const controller = new AbortController()
    exportController.current = controller
    try {
      const current = await request<Workbench>(readPath, token, undefined, controller.signal, { etag })
      if (controller.signal.aborted) return
      if (!current.research || !/^res_[a-f0-9]{32}$/.test(current.research.run_id) || current.tracking_id !== id || (selectedRun && current.research.run_id !== selectedRun)) {
        setValue(null); setError('Research details are unavailable. No record was exported.'); return
      }
      const deadline = current.research.retention_until ? Date.parse(current.research.retention_until) : NaN
      if (current.research.observations.length && (!Number.isFinite(deadline) || deadline <= Date.now())) {
        setValue(null); setError('Source retention is unavailable or expired. No record was exported.'); return
      }
      setValue(current)
      const objectUrl = URL.createObjectURL(new Blob([JSON.stringify(current, null, 2)], { type: 'application/json' }))
      const link = document.createElement('a')
      link.href = objectUrl; link.download = `research-${current.research.run_id}.json`
      document.body.appendChild(link)
      try { link.click() } finally {
        link.remove()
        setTimeout(() => URL.revokeObjectURL(objectUrl), 1000)
      }
      setExportStatus('Authorized research record downloaded. Keep this owner record private and follow its retention deadline.')
    } catch (cause) {
      if (controller.signal.aborted) return
      setValue(null)
      if (cause instanceof ApiError && cause.status === 401) onExpired()
      else setError(cause instanceof ApiError && cause.status === 409 ?
        'This item has changed. Return to the saved item and refresh. No record was exported.' :
        cause instanceof ApiError && cause.status === 404 ? 'Research details are unavailable. No record was exported.' :
        'Research record could not be exported. Refresh the saved item and try again.')
    } finally { exportInFlight.current = false; if (!controller.signal.aborted) setExportBusy(false) }
  }
  const intent = value?.canonical.semantic_payload
  return <section className="workbench" aria-labelledby="workbench-heading">
    <button className="quiet" onClick={onBack}>Back to saved item</button>
    <p className="eyebrow">Research Workbench</p>
    <h1 id="workbench-heading" ref={heading} tabIndex={-1}>{view}</h1>
    <form className="research-history" onSubmit={event => {
      event.preventDefault()
      const ref = runInput.trim()
      if (!/^res_[a-f0-9]{32}$/.test(ref)) return
      history.replaceState(null, '', `${location.pathname}?run_id=${encodeURIComponent(ref)}`)
      setSelectedRun(ref); setExportStatus(''); setReload(current => current + 1)
    }}>
      <label htmlFor="saved-run-id">Saved research run ID</label>
      <input id="saved-run-id" value={runInput} onChange={event => setRunInput(event.target.value)} pattern="res_[a-f0-9]{32}" required />
      <button className="quiet">Open saved run</button>
      {selectedRun && <button className="quiet" type="button" onClick={() => {
        history.replaceState(null, '', location.pathname)
        setSelectedRun(''); setRunInput(''); setExportStatus(''); setReload(current => current + 1)
      }}>Show latest attempt</button>}
    </form>
    {selectedRun && <p className="note">Viewing a selected saved run. The latest attempt and its status are unchanged.</p>}
    {error ? <><p role="alert">{error}</p><button className="quiet" onClick={() => setReload(current => current + 1)}>Refresh research details</button></> : !value ? <p role="status">Loading research details…</p> : <>
      <p>Accepted intent · version {value.canonical.version}</p>
      {value.research && <div className="research-export">
        <button className="quiet" disabled={exportBusy || !etag} onClick={() => void exportRecord()}>{exportBusy ? 'Checking record access…' : 'Export research record'}</button>
        <p className="note">Private owner review only. Access is checked again before download.{value.research.retention_until && <> Delete the exported record by {new Date(value.research.retention_until).toLocaleString()}.</>}</p>
        {exportStatus && <p role="status">{exportStatus}</p>}
      </div>}
      <nav aria-label="Research views" className="workbench-nav">{views.map(name =>
        <button key={name} className="quiet" aria-current={view === name ? 'page' : undefined}
          onClick={() => setView(name)}>{name}</button>)}</nav>
      {view === 'Monitoring' && <section><h2>Recurring fulfilment</h2>
          <p>Schedule versions, decisions, occurrences, associated research and accounting references.</p>
          {value.monitoring ? <>
            <p><strong>{value.monitoring.status}</strong>: {value.monitoring.reason}</p>
            {value.monitoring.schedule && <dl><dt>Schedule version</dt><dd>{value.monitoring.schedule.version} ? {value.monitoring.schedule.schedule_ref}</dd>
              <dt>Accepted need version</dt><dd>{value.monitoring.schedule.canonical_version}</dd></dl>}
            {value.monitoring.plans?.map(plan => <article key={plan.data.accepted_plan.plan_ref}><h3>Accepted execution plan - {plan.data.version}</h3>
              <p>{plan.data.accepted_plan.plan_ref}</p>
              <p>Required capabilities: {plan.data.accepted_plan.required_capabilities.join(', ')}</p>
              <p>Schedule: {plan.data.accepted_plan.recurrence.kind.toLowerCase()} in {plan.data.accepted_plan.recurrence.timezone}.
                {plan.data.accepted_plan.recurrence.interval_minutes && <> Every {plan.data.accepted_plan.recurrence.interval_minutes} minutes.</>}</p>
              <p>Authority ends: {new Date(plan.data.accepted_plan.valid_until).toLocaleString()}</p>
              {plan.revoked_at && <p>Revoked: {new Date(plan.revoked_at).toLocaleString()}</p>}
              <p>Assessment run: {plan.run_ref}</p>
              <p>Planning execution details have separate authorization and retention. They may be unavailable while the accepted execution plan remains valid.</p>
              <details><summary>Accepted execution controls and provenance</summary><pre>{JSON.stringify(plan.data.accepted_plan, null, 2)}</pre></details>
            </article>)}
            <h3>Scheduled investigation history</h3><ol>{value.monitoring.history.map(item => <li key={item.occurrence_ref}>
              <time>{new Date(item.due_at).toLocaleString()}</time> ? {item.status}<p>{item.decision}</p>
              {item.run_ref && <button className="quiet" onClick={() => { setSelectedRun(item.run_ref!); setRunInput(item.run_ref!); setView('Research activity') }}>Inspect investigation</button>}
            </li>)}</ol>
            <h3>Lifecycle decisions</h3><ol>{value.monitoring.transitions?.map((item, index) => <li key={index}>
              {new Date(item.occurred_at).toLocaleString()} ? {item.status}: {item.reason}</li>)}</ol>
            <details><summary>Execution accounting and historical context references</summary>
              <pre className="monitoring-diagnostics">{JSON.stringify(value.monitoring.executions?.map(run => ({ run_id: run.run_id, status: run.status, usage: run.usage,
                historical_context_refs: run.historical_context_refs, versions: run.versions })), null, 2)}</pre></details>
          </> : <p>No recurring fulfilment record is available.</p>}</section>}
        {view === 'Conversation' && <>
        <p role="status">{value.conversation.status === 'UNAVAILABLE' ? 'Historical conversation unavailable.' : 'Retained conversation · incomplete history'}</p>
        <ul className="note">{value.conversation.limitations.map(text => <li key={text}>{text}</li>)}</ul>
        <ol className="conversation-history">{value.conversation.turns.map((turn, index) => <li key={`${turn.evidence_ref}-${index}`}>
          <strong>{turn.role === 'user' ? 'You' : 'Intent Formation Agent'}</strong>
          <p className="utterance">{turn.text}</p>
          {turn.recorded_at ? <time dateTime={turn.recorded_at}>Recorded {new Date(turn.recorded_at).toLocaleString()}</time> : <small>Timestamp unavailable</small>}
        </li>)}</ol>
      </>}
      {view === 'Finalized intent' && intent && <>
        <dl className="saved-details">
          {([['Goal', intent.goal], ['Geography', intent.geography], ['Time scope', intent.temporal_scope],
            ['Cadence', intent.cadence], ['Delivery', intent.delivery]] as const).map(([label, meaning]) => meaning &&
            <div key={label}><dt>{label}</dt><dd>{meaning.text}</dd></div>)}
          <div><dt>Lifecycle</dt><dd>{intent.lifecycle.replaceAll('_', ' ').toLowerCase()}</dd></div>
        </dl>
        {!!intent.subjects.length && <><h2>Subjects</h2><ul>{intent.subjects.map((subject, index) => <li key={index}>{subject.text}</li>)}</ul></>}
        {([['Requirements and exclusions', intent.requirements], ['Source requirements', intent.source_requirements]] as const).map(([label, requirements]) =>
          !!requirements.length && <section key={label}><h2>{label}</h2><ul>{requirements.map((requirement, index) =>
            <li key={index}>{requirement.meaning.text} <small>({requirement.strength.toLowerCase()} · {requirement.polarity.toLowerCase()})</small>
              {requirement.condition && <p>When: {requirement.condition.text}</p>}</li>)}</ul></section>)}
        {!!intent.unresolved_items.length && <><h2>Unresolved information</h2><ul>{intent.unresolved_items.map(item =>
          <li key={item.item_ref}>{item.target}: {item.reason}</li>)}</ul></>}
        <details><summary>Accepted canonical JSON and provenance</summary><pre>{JSON.stringify(value.canonical, null, 2)}</pre></details>
      </>}
      {views.slice(2).includes(view) && !value.research && <><p role="status">Not researched yet.</p><p>{view === 'Evaluation' ?
        'No independent evaluation or publication decision is available.' : view === 'Final result' ?
        'No research result is available.' : 'No research execution has been recorded.'}</p></>}
      {value.research && view === 'Research activity' && <>
        {traceAdmin && <p><a href={`/admin/executions?run=${encodeURIComponent(value.research.run_id)}`} onClick={event => {
          event.preventDefault(); history.pushState({ pibIndex: (history.state?.pibIndex ?? 0) + 1 }, '', event.currentTarget.href); dispatchEvent(new PopStateEvent('popstate'))
        }}>Open Admin LLM Execution Trace</a> · <a href={`/admin/executions?need=${encodeURIComponent(id)}`} onClick={event => {
          event.preventDefault(); history.pushState({ pibIndex: (history.state?.pibIndex ?? 0) + 1 }, '', event.currentTarget.href); dispatchEvent(new PopStateEvent('popstate'))
        }}>All LLM calls for this information need</a> · <a href="/admin/analysis" onClick={event => {
          event.preventDefault(); history.pushState({ pibIndex: (history.state?.pibIndex ?? 0) + 1 }, '', event.currentTarget.href); dispatchEvent(new PopStateEvent('popstate'))
        }}>Overall Analysis &amp; Benchmarks</a></p>}
        {traceAdmin && <RunLlmWaterfall token={token} runId={value.research.run_id} trackingId={id} onInspect={url => {
          history.pushState({ pibIndex: (history.state?.pibIndex ?? 0) + 1 }, '', url); dispatchEvent(new PopStateEvent('popstate'))
        }} />}
        {(value.research.briefing?.findings?.length || value.research.outcome?.findings?.length) && <SvgEvidenceGraph
          findings={value.research.briefing?.findings ?? value.research.outcome?.findings ?? []}
          observations={value.research.observations} />}
        <label htmlFor="research-run">Research run</label>
        <select id="research-run" value={value.research.run_id} disabled><option value={value.research.run_id}>{selectedRun ? 'Selected saved run' : 'Latest attempt'} · {value.research.run_id}</option></select>
        <p role="status">{value.research.status.toLowerCase().replaceAll('_', ' ')}</p>
        <dl className="saved-details"><div><dt>Accepted intent version</dt><dd>{value.research.canonical_version}</dd></div>
          <div><dt>Runtime recorded usage</dt><dd>${Number(value.research.usage.cost_usd).toFixed(4)} recorded cost · ${Number(value.research.usage.reserved_cost_usd).toFixed(4)} runtime reserved<br />
            {value.research.usage.model_calls} model calls · {value.research.usage.tool_calls} tool calls · {value.research.usage.input_tokens} input / {value.research.usage.output_tokens} output tokens</dd></div></dl>
        {[value.research.usage.programme_actual_cost_usd, value.research.usage.programme_unresolved_cost_usd, value.research.usage.programme_unsettled_operation_count].some(amount => amount !== undefined) && <dl className="saved-details">
          <div><dt>Programme accounting for this run</dt><dd>
            {value.research.usage.programme_actual_cost_usd !== undefined ? `$${Number(value.research.usage.programme_actual_cost_usd).toFixed(4)} known committed cost` : 'Known committed cost unavailable'}<br />
            {value.research.usage.programme_unresolved_cost_usd !== undefined ? `$${Number(value.research.usage.programme_unresolved_cost_usd).toFixed(4)} unresolved-charge exposure` : 'Unresolved-charge exposure unavailable'}<br />
            {value.research.usage.programme_unsettled_operation_count !== undefined ? `${value.research.usage.programme_unsettled_operation_count} unsettled operations` : 'Operation settlement count unavailable'}
          </dd></div>
        </dl>}
        {((value.research.usage.programme_unresolved_cost_usd || 0) > 0 || (value.research.usage.programme_unsettled_operation_count || 0) > 0) && <p role="status">Some charges are unresolved. This exposure is a conservative amount, not settled spend. A new paid run requires server-confirmed settlement.</p>}
        {value.research.error && <p role="alert">{value.research.error}</p>}
        {!value.research.events.length ? <p>No research actions have been recorded yet.</p> :
          <ol className="research-timeline">{[...value.research.events].sort((a, b) => a.sequence - b.sequence).map(event => <li key={event.event_ref}>
            <p><strong>{event.actor} · {event.kind.replaceAll('_', ' ').toLowerCase()}</strong><br /><time dateTime={event.occurred_at}>{new Date(event.occurred_at).toLocaleString()}</time></p>
            <p className="utterance">{event.summary}</p>
            {!!Object.keys(event.data).length && <details><summary>Recorded action references and details</summary><pre>{JSON.stringify(event.data, null, 2)}</pre></details>}
          </li>)}</ol>}
        {!!value.research.observations.length && <><h2>Inspected evidence</h2><ul>{value.research.observations.map(source => <li key={source.observation_ref}>
          <SourceReferences run={value.research!} refs={[source.observation_ref]} diagnostic />
          <small>{source.observation_ref}</small>{source.excerpt && <details><summary>Authorized source passage</summary><blockquote className="utterance">{source.excerpt}</blockquote></details>}
        </li>)}</ul></>}
      </>}
      {value.research && view === 'Final result' && <>
        <ResearchSummary run={value.research} />
        {value.research.publication.disposition === 'WITHHELD' && value.research.outcome && <details><summary>Withheld research proposal — diagnostic only</summary><pre>{JSON.stringify(value.research.outcome, null, 2)}</pre></details>}
      </>}
      {view === 'Final result' && !!value.brief_history?.length && <section aria-label="Persisted final briefs">
        <h2>Persisted final briefs</h2>
        <p className="note">Original publication associations are retained. This does not restore revoked research execution or purged research activity.</p>
        {value.brief_history.map(brief => <details key={brief.brief_id}>
          <summary>{brief.title} · {new Date(brief.published_at).toLocaleString()}</summary>
          <dl className="saved-details"><div><dt>Publication</dt><dd>{brief.brief_id}</dd></div>
            <div><dt>Research / outcome</dt><dd>{brief.run_ref} / {brief.outcome_ref}</dd></div>
            <div><dt>Original intent version</dt><dd>{brief.need_version}</dd></div>
            <div><dt>Research eligibility</dt><dd>{brief.research_eligibility} · {brief.research_review_ref}</dd></div>
            <div><dt>Composition / fidelity</dt><dd>{brief.composition?.composer_version} · {brief.composition?.prompt_version} · {brief.composition?.fidelity_version}</dd></div>
          </dl><BriefContent brief={brief} />
        </details>)}
      </section>}
      {value.research && view === 'Evaluation' && <>
        <h2>Independent evaluation</h2>
        {!value.research.evaluation ? <p role="status">Not evaluated. No independent assessment has been recorded.</p> : <>
          <p role="status">Verdict: {value.research.evaluation.verdict}</p>
          {value.research.evaluation.summary && <><h3>End-to-end assessment</h3><p className="utterance">{value.research.evaluation.summary}</p></>}
          <p className="note">Criteria {value.research.evaluation.criteria_version} · {new Date(value.research.evaluation.evaluated_at).toLocaleString()}</p>
          {!!value.research.evaluation.caveats?.length && <><h3>Evaluation caveats</h3><ul>{value.research.evaluation.caveats.map(text => <li key={text}>{text}</li>)}</ul></>}
          {!!value.research.evaluation.issues.length ? <ul>{value.research.evaluation.issues.map((issue, index) => <li key={index}>
            <strong>{issue.severity}</strong><p className="utterance">{issue.message}</p>
            {!!issue.finding_refs.length && <p className="note">Findings: {issue.finding_refs.join(', ')}</p>}
            <SourceReferences run={value.research!} refs={issue.observation_refs} />
          </li>)}</ul> : <p>No objections were reported. This does not establish independent human acceptance.</p>}
          <h3>Observed checkpoint assessments</h3>
          {!value.research.evaluation.checkpoints.length ? <p>No checkpoint assessment is available.</p> : <ul>{value.research.evaluation.checkpoints.map((checkpoint, index) => <li key={index}>
            <strong>{checkpoint.name} · {checkpoint.status}</strong><p className="utterance">{checkpoint.summary}</p>
            <SourceReferences run={value.research!} refs={checkpoint.observation_refs} />
          </li>)}</ul>}
        </>}
        <h2>Publication decision</h2><p>{value.research.publication.disposition.replaceAll('_', ' ').toLowerCase()} · {value.research.publication.eligible ? 'Eligible' : 'Not eligible'}</p>
        <p>{value.research.publication.reason}</p>
        <h2>Final brief composition and fidelity</h2>
        {!value.research.composition ? <p>No completed final composition receipt is available. Recorded activity shows any initiation or failure.</p> : <>
          <p role="status">{value.research.final_brief_status === 'WITHHELD' ? 'Publication withheld' : value.research.composition.disposition.toLowerCase()}</p>
          {value.research.knowledge_commit === 'CONFLICT' && <p>This is a retained composition attempt, not a published brief. World reconciliation is required.</p>}
          <p className="note">Composer {value.research.composition.composer_version} · Prompt {value.research.composition.prompt_version} · Schema {value.research.composition.schema_version} · Fidelity {value.research.composition.fidelity_version}</p>
          <ol>{value.research.composition.attempts.map(attempt => <li key={attempt.operation_ref}>
            <p>Attempt {attempt.attempt + 1} · {attempt.provider} / {attempt.model}</p>
            <small>Usage receipt: {attempt.operation_ref}</small>
            {attempt.withholding_reason && <p>{attempt.withholding_reason}</p>}
            {attempt.fidelity && <><p>{attempt.fidelity.verdict} · {attempt.fidelity.summary}</p>
              <small>{attempt.fidelity.review_ref} · {new Date(attempt.fidelity.reviewed_at).toLocaleString()}</small>
              <ul>{attempt.fidelity.objections.map((item, index) => <li key={index}>{item.severity} · {item.category}: {item.message}
                {!!item.context_refs?.length && <><small>References: {item.context_refs.join(', ')}</small>
                  <SourceReferences run={value.research!} refs={item.context_refs.filter(ref => value.research!.observations.some(source => source.observation_ref === ref))} /></>}
              </li>)}</ul></>}
            {attempt.content != null && <details><summary>Persisted composition</summary><pre>{JSON.stringify(attempt.content, null, 2)}</pre></details>}
          </li>)}</ol>
        </>}
        {value.research.knowledge_proposal != null && <details><summary>Knowledge reconciliation and provenance</summary>
          <p>Commit: {value.research.knowledge_commit || 'Not committed'}</p>
          <pre>{JSON.stringify(value.research.knowledge_proposal, null, 2)}</pre>
        </details>}
        {!!value.research.final_publications?.length && <><h3>Published brief history</h3><ul>{value.research.final_publications.map(item =>
          <li key={item.brief_id}>{item.title} · {item.brief_id} · intent version {item.need_version} · {new Date(item.published_at).toLocaleString()} · {item.current_need ? 'current need' : 'historical need'}</li>)}</ul></>}
      </>}
    </>}
  </section>
}
