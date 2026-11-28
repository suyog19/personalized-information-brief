import { useEffect, useRef, useState } from 'react'
import { ApiError } from '../api'
import { when } from '../analysis/formatters'
import { useAuth } from '../hooks'
import type { Workbench } from '../types'
import { BriefView } from '../components/BriefView'
import { ErrorBox } from '../components/ui'

export function WorkbenchRecords({ value, etag, run, openRun }: {
  value: Workbench; etag: string; run: string; openRun: (id: string) => void
}) {
  const { api, expire } = useAuth()
  const [working, setWorking] = useState(false)
  const [error, setError] = useState('')
  const [status, setStatus] = useState('')
  const pending = useRef<AbortController | null>(null)
  const tracking = value.tracking_id
  const result = value.research
  const conversation = value.conversation
  const monitoring = value.monitoring
  const intent = value.canonical.semantic_payload

  useEffect(() => () => pending.current?.abort(), [tracking, run, etag])

  async function download() {
    if (pending.current) return
    const controller = new AbortController()
    pending.current = controller
    setError('')
    setStatus('')
    setWorking(true)
    try {
      const current = await api.workbench(tracking, etag, run || undefined, controller.signal)
      if (controller.signal.aborted) return
      const record = current.research
      if (current.tracking_id !== tracking || !record || !/^res_[a-f0-9]{32}$/.test(record.run_id) ||
        record.run_id !== result?.run_id || (run && record.run_id !== run)) throw new ApiError(404)
      const deadline = Date.parse(record.retention_until ?? '')
      if (record.observations.length && (!Number.isFinite(deadline) || deadline <= Date.now())) {
        setError('Source retention is unavailable or expired. No record was exported.')
        return
      }
      const url = URL.createObjectURL(new Blob([JSON.stringify(current, null, 2)], { type: 'application/json' }))
      const link = document.createElement('a')
      link.href = url
      link.download = 'research-' + record.run_id + '.json'
      document.body.appendChild(link)
      try { link.click() } finally {
        link.remove()
        setTimeout(() => URL.revokeObjectURL(url), 1000)
      }
      setStatus('Authorized research record downloaded. Keep this owner record private and follow its retention deadline.')
    } catch (cause) {
      if (controller.signal.aborted) return
      if (cause instanceof ApiError && cause.status === 401) expire()
      else setError('Research record could not be exported. Refresh the saved request and try again.')
    } finally {
      if (!controller.signal.aborted) {
        pending.current = null
        setWorking(false)
      }
    }
  }

  return <section className="card workbench-records">
    <h3>Research Workbench records</h3>
    {result && <div>
      <button className="outline" disabled={working} onClick={() => void download()}>
        {working ? 'Checking record access…' : 'Export research record'}
      </button>
      <p className="note">Private owner review only. Access is checked again before download.
        {result.retention_until && <> Delete the exported record by {when(result.retention_until)}.</>}
      </p>
      {status && <p role="status">{status}</p>}
      {error && <ErrorBox message={error} />}
    </div>}
    {conversation && <details><summary>Retained conversation</summary>
      <p>{conversation.status === 'UNAVAILABLE' ? 'Historical conversation unavailable.' : 'Retained conversation · incomplete history'}</p>
      <ul>{conversation.limitations.map(text => <li key={text}>{text}</li>)}</ul>
      <ol>{conversation.turns.map((turn, index) => <li key={turn.evidence_ref + '-' + index}>
        <strong>{turn.role === 'user' ? 'You' : 'Intent Formation Agent'}</strong>
        <p className="utterance">{turn.text}</p>
        {turn.recorded_at ? <time dateTime={turn.recorded_at}>{when(turn.recorded_at)}</time> : <small>Timestamp unavailable</small>}
      </li>)}</ol>
    </details>}
    <details><summary>Finalized intent and provenance</summary>
      {intent && <dl className="facts">
        <dt>Accepted version</dt><dd>{value.canonical.version}</dd>
        <dt>Lifecycle</dt><dd>{intent.lifecycle}</dd>
        {intent.goal && <><dt>Goal</dt><dd>{intent.goal.text}</dd></>}
        {intent.geography && <><dt>Geography</dt><dd>{intent.geography.text}</dd></>}
        {intent.temporal_scope && <><dt>Time scope</dt><dd>{intent.temporal_scope.text}</dd></>}
        {intent.cadence && <><dt>Cadence</dt><dd>{intent.cadence.text}</dd></>}
        {intent.delivery && <><dt>Delivery</dt><dd>{intent.delivery.text}</dd></>}
      </dl>}
      <pre>{JSON.stringify(value.canonical, null, 2)}</pre>
    </details>
    {monitoring && <details><summary>Recurring fulfilment records</summary>
      <p><strong>{monitoring.status}</strong> · {monitoring.reason}</p>
      {monitoring.schedule && <p>Schedule {monitoring.schedule.version} · {monitoring.schedule.schedule_ref}</p>}
      {monitoring.plans?.map(plan => <details key={plan.data.accepted_plan.plan_ref}>
        <summary>Accepted execution plan · {plan.data.version}</summary><pre>{JSON.stringify(plan, null, 2)}</pre>
      </details>)}
      {!!monitoring.history.length && <ol>{monitoring.history.map(item => <li key={item.occurrence_ref}>
        <time dateTime={item.due_at}>{when(item.due_at)}</time> · {item.status}
        <p>{item.decision}</p>
        {item.run_ref && <button className="quiet" onClick={() => openRun(item.run_ref!)}>Inspect investigation</button>}
      </li>)}</ol>}
      {!!monitoring.transitions?.length && <details><summary>Lifecycle decisions</summary><ol>
        {monitoring.transitions.map((item, index) => <li key={index}>{when(item.occurred_at)} · {item.status} · {item.reason}</li>)}
      </ol></details>}
      {!!monitoring.executions?.length && <details><summary>Execution accounting and historical context references</summary>
        <pre>{JSON.stringify(monitoring.executions.map(record => ({
          run_id: record.run_id, status: record.status, usage: record.usage,
          historical_context_refs: record.historical_context_refs, versions: record.versions,
        })), null, 2)}</pre>
      </details>}
    </details>}
    {!!value.brief_history?.length && <details><summary>Persisted final briefs</summary>
      {value.brief_history.map(brief => <details key={brief.brief_id}>
        <summary>{brief.title} · {when(brief.published_at)}</summary>
        <p className="note">Research {brief.run_ref} · outcome {brief.outcome_ref} · review {brief.research_review_ref}</p>
        <p className="note">Intent version {brief.need_version} · {brief.research_eligibility}</p>
        <p className="note">Composer {brief.composition?.composer_version} · prompt {brief.composition?.prompt_version} · Fidelity {brief.composition?.fidelity_version}</p>
        <BriefView brief={brief} />
      </details>)}
    </details>}
    {result?.publication.disposition === 'WITHHELD' && result.outcome && <details>
      <summary>Withheld research proposal · diagnostic only</summary><pre>{JSON.stringify(result.outcome, null, 2)}</pre>
    </details>}
    {result?.knowledge_proposal != null && <details><summary>Knowledge reconciliation and provenance</summary>
      <p>Commit: {result.knowledge_commit ?? 'Not committed'}</p>
      <pre>{JSON.stringify(result.knowledge_proposal, null, 2)}</pre>
    </details>}
    {result?.composition?.attempts.filter(attempt => attempt.content != null).map(attempt => <details key={attempt.operation_ref}>
      <summary>Persisted composition attempt {attempt.attempt + 1}</summary><pre>{JSON.stringify(attempt.content, null, 2)}</pre>
    </details>)}
  </section>
}
