import { useEffect, useRef, useState } from 'react'
import { ApiError, request } from './product-api'

type Effect = { capability: string; status: string; reason_code: string }
type Turn = {
  id: string; submission_key?: string; expression: string; state: string; message: string | null
  responses: { kind: string; text: string; claims: { claim: string; evidence_refs: string[]; counterevidence_refs: string[]; qualifications: string[] }[] }[]
  investigation?: { id: string; state: string; question?: string; time_scope?: string; as_of?: string | null;
    title?: string; summary?: string; observed_through?: string; findings: { finding_ref: string; text: string; citation_observation_refs: string[] }[];
    limitations: string[]; sources: { id: string; url: string; observed_at: string; attribution_notice?: string; license_url?: string }[] } | null
  feedback?: { state: string; message?: string; effects: { owner: string; status: string }[] } | null
  effects: Effect[]
}
type Thread = { id: string; state: string; revision: number; created_at: string; expires_at: string }
type View = Thread & { sources: { id: string; url: string; title?: string }[]; turns: Turn[]; valid_until: string; valid_for_seconds: number; execution_available: boolean; historical: boolean }
type Page = { threads: Thread[]; execution_available: boolean }

export function BriefConversation({ token, trackingId, briefId, onExpired }: {
  token: string; trackingId: string; briefId: string; onExpired: () => void
}) {
  const base = `/api/v1/tracking/${encodeURIComponent(trackingId)}/briefs/${encodeURIComponent(briefId)}/conversations`
  const [page, setPage] = useState<Page | null>(null)
  const [view, setView] = useState<View | null>(null)
  const [selected, setSelected] = useState('')
  const [draft, setDraft] = useState('')
  const [mode, setMode] = useState<'QUESTION' | 'INVESTIGATE' | 'FEEDBACK'>('QUESTION')
  const [historical, setHistorical] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [reload, setReload] = useState(0)
  const mounted = useRef(true)
  const callback = useRef(onExpired); callback.current = onExpired
  const lease = useRef<ReturnType<typeof setTimeout> | undefined>(undefined)
  const action = useRef<AbortController | null>(null)
  const epoch = useRef(0)
  const pending = useRef<{ key: string; expression: string; mode: string; revision: number; historical: boolean } | null>(null)

  function clear(preserveSubmission = false) {
    setView(null); setDraft(''); if (!preserveSubmission) pending.current = null
    if (lease.current) clearTimeout(lease.current)
  }
  function failure(cause: unknown) {
    const uncertain = pending.current && (!(cause instanceof ApiError) || cause.status >= 500)
    clear(Boolean(uncertain))
    if (cause instanceof ApiError && cause.status === 401) callback.current()
    else setError(cause instanceof ApiError && cause.status === 409 ?
      'This conversation changed. Refresh it before sending again.' :
      'This conversation is unavailable. Refresh to check its current status.')
  }
  function install(value: View, started: number) {
    if (!Array.isArray(value.turns) || typeof value.id !== 'string' || typeof value.valid_for_seconds !== 'number') throw new Error('Invalid conversation response')
    const remaining = Math.min(Date.parse(value.valid_until) - Date.now(), value.valid_for_seconds * 1000 - (performance.now() - started))
    if (!Number.isFinite(remaining) || remaining <= 0) { clear(); return }
    if (lease.current) clearTimeout(lease.current)
    lease.current = setTimeout(() => { clear(); setError('Refresh to check access to this conversation.') }, remaining)
    if (pending.current && value.turns.some(turn => turn.submission_key === pending.current?.key)) pending.current = null
    setView(value); setError('')
  }
  useEffect(() => {
    mounted.current = true
    return () => { mounted.current = false; action.current?.abort(); if (lease.current) clearTimeout(lease.current) }
  }, [])
  useEffect(() => {
    const controller = new AbortController(); const version = ++epoch.current
    action.current?.abort(); setBusy(false); clear(); setPage(null); setSelected(''); setError('')
    void request<Page>(base, token, undefined, controller.signal).then(value => {
      if (!controller.signal.aborted && version === epoch.current) {
        if (!Array.isArray(value.threads) || typeof value.execution_available !== 'boolean') throw new Error('Invalid conversation list')
        setPage(value); setSelected(value.threads[0]?.id || '')
      }
    }).catch(cause => { if (!controller.signal.aborted && version === epoch.current) failure(cause) })
    return () => { controller.abort(); ++epoch.current; clear() }
  }, [base, token, reload])
  useEffect(() => {
    clear()
    if (!selected) return
    let controller: AbortController | null = null
    const version = ++epoch.current
    let live = true
    let loading = false
    async function load() {
      if (loading) return
      loading = true
      controller?.abort(); controller = new AbortController()
      const current = controller
      const started = performance.now()
      try {
        const value = await request<View>(`${base}/${selected}`, token, undefined, current.signal)
        if (live && !current.signal.aborted && version === epoch.current) install(value, started)
      } catch (cause) { if (live && !current.signal.aborted && version === epoch.current) failure(cause) }
      finally { loading = false }
    }
    const focus = () => { clear(); void load() }
    void load()
    const interval = setInterval(() => void load(), 5000)
    window.addEventListener('focus', focus)
    return () => { live = false; controller?.abort(); clearInterval(interval); window.removeEventListener('focus', focus); clear() }
  }, [base, token, selected])

  async function create() {
    const controller = new AbortController(); action.current?.abort(); action.current = controller
    const version = epoch.current
    setBusy(true)
    const started = performance.now()
    try {
      const value = await request<View>(base, token, { idempotency_key: crypto.randomUUID() }, controller.signal)
      if (mounted.current && !controller.signal.aborted && version === epoch.current) {
        setPage(previous => ({ threads: [value, ...(previous?.threads || [])], execution_available: value.execution_available }))
        setSelected(value.id); install(value, started)
      }
    } catch (cause) { if (!controller.signal.aborted && version === epoch.current) failure(cause) }
    finally { if (!controller.signal.aborted && version === epoch.current) setBusy(false) }
  }
  async function submit(event: React.FormEvent) {
    event.preventDefault()
    if (!view || busy || !draft.trim()) return
    const controller = new AbortController(); action.current?.abort(); action.current = controller
    const version = epoch.current
    const previous = pending.current
    const item = previous && previous.expression === draft && previous.mode === mode && previous.historical === historical ? previous :
      { key: crypto.randomUUID(), expression: draft, mode, revision: view.revision, historical }
    pending.current = item; setBusy(true)
    const started = performance.now()
    try {
      const value = await request<View>(`${base}/${view.id}/turns`, token, {
        idempotency_key: item.key, expected_revision: item.revision, expression: item.expression,
        mode: item.mode, historical_authorized: item.historical,
      }, controller.signal)
      if (mounted.current && !controller.signal.aborted && version === epoch.current) {
        setDraft(''); pending.current = null; install(value, started)
      }
    } catch (cause) { if (!controller.signal.aborted && version === epoch.current) failure(cause) }
    finally { if (!controller.signal.aborted && version === epoch.current) setBusy(false) }
  }
  async function control(kind: 'close' | 'cancel' | 'remove', turn?: string) {
    if (!view || busy) return
    const controller = new AbortController(); action.current?.abort(); action.current = controller
    const version = epoch.current
    setBusy(true)
    const started = performance.now()
    try {
      const value = await request<View>(`${base}/${view.id}/${kind}`, token,
        kind !== 'cancel' ? { expected_revision: view.revision } : { turn_id: turn }, controller.signal)
      if (!controller.signal.aborted && version === epoch.current) {
        if (kind === 'remove') { clear(); setSelected(''); setReload(n => n + 1) }
        else install(value, started)
      }
    } catch (cause) { if (!controller.signal.aborted && version === epoch.current) failure(cause) }
    finally { if (!controller.signal.aborted && version === epoch.current) setBusy(false) }
  }
  const active = view?.turns.some(turn => ['ADMITTED', 'RUNNING'].includes(turn.state) || (turn.investigation && ['PENDING', 'CREATED', 'RUNNING'].includes(turn.investigation.state)))
  return <section aria-label="Conversation about this brief" className="brief-conversation">
    <h3>Discuss this brief</h3>
    <p className="note">Questions use this briefing's evidence. Earlier answers are conversation history. Feedback and learning follow your existing controls.</p>
    {error && <p role="alert">{error}</p>}
    <button className="quiet" onClick={() => setReload(n => n + 1)}>Refresh conversation</button>
    {page && <>
      <button className="quiet" disabled={busy} onClick={() => void create()}>New conversation</button>
      {!!page.threads.length && <label>Conversation <select aria-label="Choose conversation" value={selected}
        onChange={e => { clear(); setSelected(e.target.value) }}>
        {page.threads.map(thread => <option key={thread.id} value={thread.id}>{new Date(thread.created_at).toLocaleString()}</option>)}
      </select></label>}
    </>}
    {view && <>
      {view.historical && <p className="note">This conversation concerns an earlier version of this need. Its evidence may describe the past.</p>}
      <ol aria-label="Conversation messages">{view.turns.map(turn => <li key={turn.id}>
        <p className="utterance"><strong>You:</strong> {turn.expression}</p>
        {turn.responses.map((response, index) => <div key={index}>
          <p className="utterance"><strong>PIB:</strong> {response.text}</p>
          {response.claims.map((claim, n) => <small key={n} className="utterance">{claim.qualifications.join(' ')} Evidence: {claim.evidence_refs.map(ref => { const source = view.sources.find(item => item.id === ref); return source ? <a key={ref} href={source.url} target="_blank" rel="noopener noreferrer">{source.title || 'Inspected source'} </a> : <span key={ref}>Source unavailable </span> })} {claim.counterevidence_refs?.map(ref => { const source = view.sources.find(item => item.id === ref); return source ? <a key={ref} href={source.url} target="_blank" rel="noopener noreferrer">Opposing source </a> : null })}</small>)}
        </div>)}
        {turn.message && <p role="status">{turn.message}</p>}
        {(['ADMITTED', 'RUNNING'].includes(turn.state) || (turn.investigation && ['PENDING', 'CREATED', 'RUNNING'].includes(turn.investigation.state))) && <p role="status">Working on this message… <button className="quiet" disabled={busy} onClick={() => void control('cancel', turn.id)}>Cancel remaining work</button></p>}
        {turn.investigation && <section aria-label="Focused investigation result">
          <h4>Focused investigation: {turn.investigation.state.toLowerCase().replaceAll('_', ' ')}</h4>
          {turn.investigation.question && <p>{turn.investigation.question}</p>}
          {turn.investigation.time_scope && <p className="note">{turn.investigation.time_scope === 'HISTORICAL' ? `Historical scope as of ${turn.investigation.as_of}` : 'Current question; source dates limit what is known.'}</p>}
          {turn.investigation.summary && <p>{turn.investigation.summary}</p>}
          <ul>{turn.investigation.findings.map(finding => <li key={finding.finding_ref}>{finding.text}</li>)}</ul>
          {turn.investigation.limitations.map((text, n) => <p className="note" key={n}>{text}</p>)}
          <ul>{turn.investigation.sources.map(source => <li key={source.id}><a href={source.url} target="_blank" rel="noopener noreferrer">Source</a> ? observed {new Date(source.observed_at).toLocaleString()}{source.attribution_notice && <small>{source.attribution_notice}</small>}{source.license_url && <a href={source.license_url} target="_blank" rel="noopener noreferrer">Source licence</a>}</li>)}</ul>
        </section>}
        {turn.feedback && <p role="status">Feedback: {turn.feedback.state.toLowerCase()}. {turn.feedback.message} {turn.feedback.effects.map(effect => `${effect.owner}: ${effect.status.toLowerCase()}`).join('; ')}</p>}
        {turn.effects.map((effect, index) => <p key={index} role="status">{effect.capability === 'FOCUSED_INVESTIGATION' ? 'Focused investigation' : effect.capability === 'FEEDBACK' ? 'Feedback' : 'Requested change'}: {(effect.capability === 'FOCUSED_INVESTIGATION' && turn.investigation ? turn.investigation.state : effect.status).toLowerCase().replaceAll('_', ' ')}.</p>)}
      </li>)}</ol>
      {!view.execution_available && <p role="status">Answers and investigations are unavailable in this environment.</p>}
      <button type="button" className="quiet" disabled={busy} onClick={() => void control('remove')}>Remove conversation</button>
      {view.state === 'ACTIVE' ? <form onSubmit={e => void submit(e)}>
        <label>Message <textarea value={draft} maxLength={mode === 'FEEDBACK' ? 2000 : 8000} onChange={e => setDraft(e.target.value)} disabled={busy || active || !view.execution_available} /></label>
        <label>Request <select aria-label="Request" value={mode} onChange={e => setMode(e.target.value as typeof mode)}>
          <option value="QUESTION">Ask about the brief</option><option value="INVESTIGATE">Investigate a focused question</option><option value="FEEDBACK">Give feedback</option>
        </select></label>
        {mode === 'INVESTIGATE' && view.historical && <label><input type="checkbox" checked={historical} onChange={e => setHistorical(e.target.checked)} />Investigate this question in relation to this earlier briefing.</label>}
        <button disabled={busy || active || !draft.trim() || !view.execution_available || (mode === 'INVESTIGATE' && view.historical && !historical)}>Send</button>
        <button type="button" className="quiet" disabled={busy} onClick={() => void control('close')}>Close conversation</button>
      </form> : <p role="status">This conversation is closed. Its available history remains readable.</p>}
    </>}
  </section>
}
