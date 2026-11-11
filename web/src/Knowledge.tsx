import { useEffect, useRef, useState } from 'react'
import { ApiError, request } from './api'
import type { Correction, KnowledgeView, Narrative } from './api'

const basis = { EXPLICIT: 'Based on what you said', OBSERVED: 'Based on past interactions', INFERRED: 'An interpretation, which may be uncertain', MIXED: 'A mix of statements and interpretation' }

export function Knowledge({ token, onExpired, onControlsChanged, controlsRevision }: { token: string; onExpired: () => void; onControlsChanged?: () => void; controlsRevision?: number }) {
  const [view, setView] = useState<KnowledgeView | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [editing, setEditing] = useState<Narrative | 'new' | null>(null)
  const [statement, setStatement] = useState('')
  const [confirming, setConfirming] = useState<Narrative | 'all' | null>(null)
  const [pending, setPending] = useState<Correction | null>(null)
  const [reload, setReload] = useState(0)
  const mounted = useRef(true)
  const heading = useRef<HTMLHeadingElement>(null)
  const retry = useRef<{ payload: string; key: string } | null>(null)
  useEffect(() => { mounted.current = true; heading.current?.focus(); return () => { mounted.current = false } }, [])
  function failed(cause: unknown) {
    if (!mounted.current) return
    if (cause instanceof ApiError && cause.status === 401) { onExpired(); return }
    setError(cause instanceof ApiError && cause.status === 422 ?
      'This information was not admitted by the privacy review. No knowledge was saved.' :
      cause instanceof ApiError && cause.status === 409 ?
      'Your knowledge has changed. Refresh before trying again.' : 'Knowledge is unavailable right now. Please try again.')
  }
  useEffect(() => {
    const controller = new AbortController()
    setView(null); setError('')
    void request<KnowledgeView>('/api/v1/knowledge', token, undefined, controller.signal)
      .then(value => { if (!controller.signal.aborted) setView(value) })
      .catch(cause => { if (!controller.signal.aborted) failed(cause) })
    return () => controller.abort()
  }, [token, reload, controlsRevision])
  useEffect(() => {
    if (!pending) return
    const controller = new AbortController()
    let timer: ReturnType<typeof setTimeout>
    async function poll() {
      try {
        const result = await request<Correction>(`/api/v1/knowledge/corrections/${pending!.id}`, token, undefined, controller.signal)
        if (controller.signal.aborted) return
        if (['COMPLETED', 'FAILED', 'CANCELLED'].includes(result.status)) {
          setPending(null); setReload(value => value + 1)
          if (result.outcome === 'COMMITTED') setNotice('Your information has been reviewed and saved.')
          else if (result.outcome === 'NO_CHANGE') setNotice('Review complete. No knowledge change was needed.')
          else setError('Your information could not be saved. Refresh your knowledge to check its current state.')
        } else timer = setTimeout(poll, 1000)
      } catch (cause) { if (!controller.signal.aborted) failed(cause) }
    }
    void poll()
    return () => { controller.abort(); clearTimeout(timer) }
  }, [pending?.id, token, reload])

  async function mutate(path: string, fields: Record<string, unknown>) {
    if (view?.generation === undefined) return
    setBusy(true); setError(''); setNotice('')
    const payload = JSON.stringify({ path, ...fields, expected_generation: view.generation })
    if (retry.current?.payload !== payload) retry.current = { payload, key: crypto.randomUUID() }
    try {
      const result = await request<KnowledgeView & { knowledge?: KnowledgeView; deletion?: unknown } & Correction>(path, token,
        { ...fields, expected_generation: view.generation, idempotency_key: retry.current.key })
      if (!mounted.current) return
      retry.current = null
      if (path.endsWith('/corrections')) { setPending(result); setEditing(null); setStatement(''); setReload(value => value + 1) }
      else {
        setView(result.knowledge || result); setConfirming(null)
        if (path.endsWith('/controls')) onControlsChanged?.()
        if (result.deletion) setNotice('Removed from active knowledge. Source records and execution copies may still await cleanup; backup erasure has not been verified.')
      }
    } catch (cause) { failed(cause) }
    finally { if (mounted.current) setBusy(false) }
  }

  return <section aria-busy={busy}>
    <p className="eyebrow">Your understanding, under your control</p>
    <h1 ref={heading} tabIndex={-1}>What I know about you</h1>
    <p>This context can help with future conversations. Your current request always takes priority.</p>
    <p className="note">Interpretations may be incomplete or uncertain. You can correct or remove them.</p>
    {error && <p role="alert" className="error">{error}</p>}
    {notice && <p role="status">{notice}</p>}
    {pending && <p role="status">Reviewing your information. You can leave this page; the review continues.</p>}
    <button className="quiet" disabled={busy} onClick={() => { setError(''); setReload(value => value + 1) }}>Refresh knowledge</button>
    {!view && !error && <p role="status">Loading knowledge…</p>}
    {view?.status === 'UNAVAILABLE' && <p role="status">Knowledge is unavailable in this environment. Learning and personalization are not active here.</p>}
    {view?.controls && <fieldset disabled={busy} className="knowledge-controls">
      <legend>Your choices</legend>
      <label className="choice"><input type="checkbox" checked={view.controls.learning_enabled}
        onChange={event => void mutate('/api/v1/knowledge/controls', {
          learning_enabled: event.target.checked, personalization_enabled: view.controls!.personalization_enabled,
        })} />Learn from eligible conversations</label>
      <p className="note">Off by default. Eligible conversations may contribute useful personal context; task instructions alone are not personal knowledge. Turning this off stops pending learning writes.</p>
      <label className="choice"><input type="checkbox" checked={view.controls.personalization_enabled}
        onChange={event => void mutate('/api/v1/knowledge/controls', {
          learning_enabled: view.controls!.learning_enabled, personalization_enabled: event.target.checked,
        })} />Use knowledge to personalize conversations</label>
      <p className="note">Turning this off keeps your knowledge but stops its use. These choices are independent.</p>
    </fieldset>}
    {view?.status === 'EMPTY' && <p>There is no active knowledge about you yet.</p>}
    {view?.generation !== undefined && view.status !== 'UNAVAILABLE' && <button disabled={busy || !!pending}
      onClick={() => { setEditing('new'); setStatement(''); setConfirming(null); setError('') }}>Add information</button>}
    {view?.narratives?.map(n => <article className="knowledge-card" key={n.id}>
      <p>{n.prose}</p><p className="note">{basis[n.basis]}{n.applicability ? ` · ${n.applicability}` : ''}</p>
      <button disabled={busy || !!pending} onClick={() => { setEditing(n); setStatement(''); setConfirming(null); setError('') }}>Correct</button>
      <button className="quiet" disabled={busy} onClick={() => { setConfirming(n); setEditing(null) }}>Delete</button>
    </article>)}
    {editing && <form onSubmit={event => { event.preventDefault(); void mutate('/api/v1/knowledge/corrections', {
      statement: editing === 'new' ? statement : `Correct narrative ${editing.id} at version ${editing.version}. My correction: ${statement}`,
    }) }}>
      <h2>{editing === 'new' ? 'Tell PIB about yourself' : 'Correct this understanding'}</h2>
      {editing === 'new' ? <p>Share interests, preferences or general context you want PIB to review and store. Saving does not turn on automatic learning or use of your knowledge; those choices stay separate.</p> : <p>{editing.prose}</p>}
      <label htmlFor="knowledge-correction">{editing === 'new' ? 'What would you like PIB to know?' : 'What should I understand instead?'}</label>
      <textarea id="knowledge-correction" autoFocus rows={4} maxLength={4000} disabled={busy} required
        value={statement} onChange={event => setStatement(event.target.value)} />
      <button disabled={busy || !statement.trim()}>{editing === 'new' ? 'Review and save information' : 'Review correction'}</button>
      <button type="button" className="quiet" disabled={busy} onClick={() => setEditing(null)}>Cancel</button>
    </form>}
    {confirming && <section aria-label="Confirm deletion">
      <h2>{confirming === 'all' ? 'Clear all knowledge?' : 'Delete this understanding?'}</h2>
      {confirming !== 'all' && <p>{confirming.prose}</p>}
      <p>It will stop being used immediately. Source records, execution copies and backups may remain until cleanup is completed and verified.</p>
      <button disabled={busy} onClick={() => void mutate(`/api/v1/knowledge/${confirming === 'all' ? 'clear' : 'delete'}`,
        confirming === 'all' ? {} : { narrative_id: confirming.id })}>Confirm deletion</button>
      <button className="quiet" disabled={busy} onClick={() => setConfirming(null)}>Keep knowledge</button>
    </section>}
    {!!view?.narratives?.length && !confirming && <button className="quiet" disabled={busy}
      onClick={() => { setConfirming('all'); setEditing(null) }}>Clear all knowledge</button>}
  </section>
}
