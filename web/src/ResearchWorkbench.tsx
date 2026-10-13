import { useEffect, useRef, useState } from 'react'
import { ApiError, request } from './api'

type Meaning = { text: string; authority: string; evidence_refs: string[] }
type Requirement = { meaning: Meaning; strength: string; polarity: string; condition?: Meaning | null }
export type Workbench = {
  tracking_id: string; research_status: 'NOT_RESEARCHED'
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
const views = ['Conversation', 'Finalized intent', 'Research activity', 'Final result', 'Evaluation'] as const

export function ResearchWorkbench({ token, id, etag, onExpired, onBack }: {
  token: string; id: string; etag?: string; onExpired: () => void; onBack: () => void
}) {
  const [value, setValue] = useState<Workbench | null>(null)
  const [error, setError] = useState('')
  const [view, setView] = useState<typeof views[number]>('Conversation')
  const heading = useRef<HTMLHeadingElement>(null)
  useEffect(() => {
    const controller = new AbortController()
    setValue(null); setError('')
    void request<Workbench>(`/api/v1/tracking/${id}/workbench`, token, undefined, controller.signal, { etag })
      .then(result => { if (!controller.signal.aborted) setValue(result) })
      .catch(cause => {
        if (controller.signal.aborted) return
        if (cause instanceof ApiError && cause.status === 401) onExpired()
        else setError(cause instanceof ApiError && cause.status === 409 ?
          'This item has changed. Return to the saved item and refresh.' :
          cause instanceof ApiError && cause.status === 404 ? 'Research details are unavailable.' :
          'Research details could not be loaded. Return to the saved item and try again.')
      })
    return () => controller.abort()
  }, [token, id, etag]) // onExpired is an event callback, not a read dependency.
  useEffect(() => { heading.current?.focus() }, [view, value, error])
  const intent = value?.canonical.semantic_payload
  return <section className="workbench" aria-labelledby="workbench-heading">
    <button className="quiet" onClick={onBack}>Back to saved item</button>
    <p className="eyebrow">Research Workbench</p>
    <h1 id="workbench-heading" ref={heading} tabIndex={-1}>{view}</h1>
    {error ? <p role="alert">{error}</p> : !value ? <p role="status">Loading research details…</p> : <>
      <p>Accepted intent · version {value.canonical.version}</p>
      <nav aria-label="Research views" className="workbench-nav">{views.map(name =>
        <button key={name} className="quiet" aria-current={view === name ? 'page' : undefined}
          onClick={() => setView(name)}>{name}</button>)}</nav>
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
      {views.slice(2).includes(view) && <><p role="status">Not researched yet.</p><p>{view === 'Evaluation' ?
        'No independent evaluation or publication decision is available.' : view === 'Final result' ?
        'No research result is available.' : 'Research execution is not connected yet.'}</p></>}
    </>}
  </section>
}
