import { useState } from 'react'
import type { FormEvent } from 'react'
import { Callout, ErrorBox, Loading } from '../components/ui'
import { useKnowledge } from '../knowledge'
import type { KnowledgeControls, Narrative } from '../types'

const BASIS: Record<Narrative['basis'], string> = {
  EXPLICIT: 'Based on what you said',
  OBSERVED: 'Based on past interactions',
  INFERRED: 'An interpretation, which may be uncertain',
  MIXED: 'A mix of statements and interpretation',
}

const SETTINGS = [
  { field: 'learning_enabled', label: 'Learn from conversations', description: 'Allow PIB to learn useful personal context from eligible interactions.' },
  { field: 'personalization_enabled', label: 'Use my knowledge', description: 'Allow PIB to use saved personal context when preparing future responses.' },
] as const

function KnowledgeStatus() {
  const state = useKnowledge()
  return <>
    {state.saving && <p role="status">Saving changes…</p>}
    {state.error && <ErrorBox message={state.error} onRetry={state.uncertain && !state.saving ? state.retryWrite : undefined} retryLabel="Retry same operation" />}
    {state.notice && <p role="status">{state.notice}</p>}
    {state.pending && (state.pollFailed ?
      <ErrorBox message="The review status could not be loaded. Check again to see whether the information was saved." onRetry={state.retryPoll} retryLabel="Check review status" /> :
      <p role="status">Reviewing your information. The review continues if you leave this page.</p>)}
  </>
}

export function PersonalizationInvitation() {
  const state = useKnowledge()
  const controls = state.view?.controls
  const eligible = controls?.revision === 0 && !controls.learning_enabled && !controls.personalization_enabled
  if (!eligible && !state.saving && !state.error && !state.notice && !state.pending) return null
  const choose = (enabled: boolean) => state.change({ kind: 'controls', learning_enabled: enabled, personalization_enabled: enabled })
  return <div className="narrow personalization-invitation">
    {eligible && <section className="card" aria-labelledby="personalization-invitation">
      <h2 id="personalization-invitation">Make your experience more personal</h2>
      <p>Allow PIB to learn useful preferences from eligible conversations and use your knowledge when answering future requests.</p>
      <div className="toolbar">
        <button disabled={state.saving || state.uncertain} onClick={() => void choose(true)}>Enable personalization</button>
        <button className="quiet" disabled={state.saving || state.uncertain} onClick={() => void choose(false)}>Not now</button>
      </div>
    </section>}
    <KnowledgeStatus />
  </div>
}

type KnowledgeAction =
  | { kind: 'add' }
  | { kind: 'correct' | 'delete'; item: Narrative }
  | { kind: 'clear'; generation: number }

export function KnowledgePage() {
  const state = useKnowledge()
  const { view } = state
  const [action, setAction] = useState<KnowledgeAction | null>(null)
  const [statement, setStatement] = useState('')
  const disabled = state.saving || state.uncertain || state.loading || !view
  const canReview = !disabled && !state.pending

  function open(next: KnowledgeAction) {
    setStatement('')
    setAction(next)
  }

  const item = action && 'item' in action ? action.item : null
  const actionStale = !!view && (item ? !view.narratives.some(n => n.id === item.id && n.version === item.version) :
    action?.kind === 'clear' && action.generation !== view.generation)

  async function save(event: FormEvent) {
    event.preventDefault()
    if (!canReview || actionStale || !statement.trim()) return
    const correction = item ? `Correct narrative ${item.id} at version ${item.version}. My correction: ${statement}` : statement
    if (await state.change({ kind: 'corrections', statement: correction }) !== 'rejected') setAction(null)
  }

  async function remove() {
    if (disabled || actionStale) return
    if (await state.change(item ? { kind: 'delete', narrative_id: item.id } : { kind: 'clear' }) !== 'rejected') setAction(null)
  }

  function changeSetting(field: keyof Omit<KnowledgeControls, 'revision'>, checked: boolean) {
    if (view) void state.change({
      kind: 'controls',
      learning_enabled: view.controls.learning_enabled,
      personalization_enabled: view.controls.personalization_enabled,
      [field]: checked,
    })
  }

  return <div className="narrow">
    <h1 tabIndex={-1}>My knowledge</h1>
    {state.loading && <Loading what="knowledge and settings" />}
    {state.loadError && <ErrorBox message={`Knowledge and personalization settings could not be loaded. ${state.loadError}`} />}
    {!state.loading && !state.loadError && !view && <Callout tone="caution"><p>Knowledge and personalization settings are unavailable.</p></Callout>}
    <KnowledgeStatus />

    <section aria-labelledby="personalization-settings">
      <h2 id="personalization-settings">Personalization settings</h2>
      {view && <div className="card">
        {SETTINGS.map(({ field, label, description }) => <div className="knowledge-setting" key={field}>
          <label><input type="checkbox" role="switch" checked={view.controls[field]} disabled={disabled}
            aria-describedby={`info-${field}`} onChange={event => changeSetting(field, event.target.checked)} /> {label}</label>
          <p className="note" id={`info-${field}`}>{description}</p>
        </div>)}
      </div>}
    </section>
    <section aria-labelledby="saved-knowledge">
      <div className="toolbar knowledge-heading">
        <h2 id="saved-knowledge">What PIB knows about me</h2>
        {view && <button className="outline" disabled={!canReview} onClick={() => open({ kind: 'add' })}>Add information</button>}
        <button className="quiet" disabled={state.loading || state.saving} onClick={state.refresh}>Refresh knowledge</button>
      </div>
      {view?.status === 'EMPTY' && <p>You haven't saved any personal knowledge yet.</p>}
      {view?.narratives.map(n => <article className="card knowledge-item" key={n.id}>
        <p className="utterance">{n.prose}</p>
        <p className="note">{BASIS[n.basis]}{n.applicability && ` · ${n.applicability}`}</p>
        <div className="toolbar">
          <button className="outline" disabled={!canReview} onClick={() => open({ kind: 'correct', item: n })}>Correct</button>
          <button className="quiet" disabled={disabled} onClick={() => open({ kind: 'delete', item: n })}>Delete</button>
        </div>
      </article>)}
      {actionStale ? <Callout tone="caution"><p>Knowledge changed. Review the current list before continuing.</p>
        <button className="quiet" onClick={() => setAction(null)}>Cancel</button></Callout> :
        (action?.kind === 'add' || action?.kind === 'correct') && <form className="card" onSubmit={event => void save(event)}>
          <h3>{item ? 'Correct this knowledge' : 'Add information'}</h3>
          {item && <p className="utterance">{item.prose}</p>}
          <label htmlFor="knowledge-statement">{item ? 'What should PIB understand instead?' : 'What would you like PIB to know about you?'}</label>
          <textarea id="knowledge-statement" rows={4} maxLength={4000} value={statement} autoFocus required
            disabled={!canReview} onChange={event => setStatement(event.target.value)} />
          <div className="toolbar">
            <button disabled={!canReview || !statement.trim()}>{item ? 'Review correction' : 'Review information'}</button>
            <button className="quiet" type="button" disabled={state.saving} onClick={() => setAction(null)}>Cancel</button>
          </div>
        </form>}
      {!actionStale && (action?.kind === 'delete' || action?.kind === 'clear') && <Callout tone="caution">
        <h3>{item ? 'Delete this knowledge item?' : 'Clear all knowledge?'}</h3>
        {item && <p className="utterance">{item.prose}</p>}
        <p>This removes {item ? 'the item' : 'all items'} from active knowledge. Source records, execution copies and backups may still be retained pending cleanup.</p>
        <div className="toolbar">
          <button className="danger" disabled={disabled} onClick={() => void remove()}>{item ? 'Confirm deletion' : 'Confirm clear all'}</button>
          <button className="quiet" autoFocus disabled={state.saving} onClick={() => setAction(null)}>Keep knowledge</button>
        </div>
      </Callout>}
      {!!view?.narratives.length && action?.kind !== 'clear' &&
        <button className="outline" disabled={disabled} onClick={() => open({ kind: 'clear', generation: view.generation })}>Clear all knowledge</button>}
    </section>
  </div>
}
