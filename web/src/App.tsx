import { FormationDraft, canRecover, retainedText } from './FormationDraft'
import { Admin } from './Admin'
import { Monitoring } from './Monitoring'
import { Consent } from './Consent'
import { Knowledge } from './Knowledge'
import { Library } from './Library'
import { TopicDocuments } from './TopicDocuments'
import { ResearchWorkbench } from './ResearchWorkbench'
import { ResearchResult } from './ResearchResult'
import { useEffect, useMemo, useRef, useState } from 'react'
import type { FormEvent, MouseEvent } from 'react'
import { ApiError, request } from './api'
import type { Answer, Question, Session, Tracking, User } from './api'

const friendlyError = 'Something went wrong. Please try again.'
const localLogin = import.meta.env.VITE_PIB_LOCAL_AUTH === '1'
const academicDemo = localLogin && import.meta.env.VITE_PIB_ACADEMIC_DEMO === '1'
const simulatedProviders = import.meta.env.VITE_PIB_SIMULATED === '1'
const pathId = () => /^\/following\/(trk_[a-f0-9]{32})(?:\/research)?$/.exec(location.pathname)?.[1]

function Clarification({ question, busy, onAnswer }: {
  question: Question; busy: boolean; onAnswer: (answer: Answer) => void
}) {
  const [text, setText] = useState('')
  const [selected, setSelected] = useState<string[]>([])
  function submit(event: FormEvent) {
    event.preventDefault()
    if (text.trim()) onAnswer({ question_id: question.id, message: text })
  }
  return <section aria-labelledby="question-heading">
    <p className="eyebrow">One more detail</p>
    <h1 id="question-heading" tabIndex={-1}>{question.text}</h1>
    <div className="options">
      {question.options.map(option => question.multiple ?
        <label className="choice" key={option.id}>
          <input type="checkbox" disabled={busy} checked={selected.includes(option.id)}
            onChange={event => setSelected(event.target.checked ? [...selected, option.id] : selected.filter(id => id !== option.id))} />
          {option.label}
        </label> :
        <button className="choice" key={option.id} disabled={busy}
          onClick={() => onAnswer({ question_id: question.id, option_id: option.id })}>{option.label}</button>)}
    </div>
    {question.multiple && <button disabled={busy || !selected.length}
      onClick={() => onAnswer({ question_id: question.id, option_ids: selected })}>Continue with selected</button>}
    {question.allow_text && <form onSubmit={submit}>
      <label htmlFor="answer">{question.options.length ? 'Or answer in your own words' : 'Your answer'}</label>
      <textarea id="answer" rows={3} value={text} maxLength={8000} disabled={busy}
        onChange={event => setText(event.target.value)} required />
      <button disabled={busy || !text.trim()}>{busy ? 'Sending…' : 'Continue'}</button>
    </form>}
    {question.allow_skip && <button className="quiet" disabled={busy}
      onClick={() => onAnswer({ question_id: question.id, skip: true })}>Skip for now</button>}
  </section>
}

export function App() {
  // Local-only: credentials live only in memory, never browser storage or URLs.
  // Refresh asks for sign-in again and then restores the opaque resource URL.
  const [session, setSession] = useState<Session | null>(null)
  const [executionIssue, setExecutionIssue] = useState('')
  // Remount protected views per session without exposing credentials in React keys.
  const sessionViewKey = useMemo(() => crypto.randomUUID(), [session])
  const [workbenchOpen, setWorkbenchOpen] = useState(location.pathname.endsWith('/research'))
  const [workbenchAllowed, setWorkbenchAllowed] = useState(false)
  const [adminAllowed, setAdminAllowed] = useState(false)
  const [traceAllowed, setTraceAllowed] = useState(false)
  const [adminOpen, setAdminOpen] = useState(location.pathname.startsWith('/admin/'))
  const [adminPath, setAdminPath] = useState(location.pathname + location.search)
  const currentUrl = useRef(location.pathname + location.search)
  const historyIndex = useRef(typeof history.state?.pibIndex === 'number' ? history.state.pibIndex : 0)
  const restoringHistory = useRef(false)
  const [knowledgeOpen, setKnowledgeOpen] = useState(location.pathname === '/knowledge')
  const [libraryOpen, setLibraryOpen] = useState(location.pathname === '/documents')
  const [libraryAllowed, setLibraryAllowed] = useState(false)
  const sideOpen = knowledgeOpen || libraryOpen
  const [consentReload, setConsentReload] = useState(0)
  const [login, setLogin] = useState(false)
  const [email, setEmail] = useState('')
  const [otp, setOtp] = useState('')
  const [requested, setRequested] = useState(false)
  const [message, setMessage] = useState('')
  const [tracking, setTracking] = useState<Tracking | null>(null)
  const [briefsAvailableFor, setBriefsAvailableFor] = useState<string | null>(null)
  const researchViewKey = `${sessionViewKey}-${tracking?.id}-${tracking?.etag}`
  const [resource, setResource] = useState(pathId)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [reload, setReload] = useState(0)
  const [items, setItems] = useState<Tracking[] | null>(null)
  const [editing, setEditing] = useState(false)
  const [change, setChange] = useState('')
  const [removing, setRemoving] = useState(false)
  const [missing, setMissing] = useState(false)
  const generation = useRef(0)
  const changePending = useRef(false)
  const verifiedSession = useRef<Session | null>(null)
  const heading = useRef<HTMLDivElement>(null)
  const adminNavigation = useRef<'clean' | 'dirty' | 'saving'>('clean')

  function canLeaveAdmin() {
    if (adminNavigation.current === 'saving') { window.alert('Administration changes are still saving. Please wait.'); return false }
    return adminNavigation.current !== 'dirty' || window.confirm('Discard unsaved administration changes and leave?')
  }

  function pushUrl(url: string) {
    historyIndex.current++
    history.pushState({ pibIndex: historyIndex.current }, '', url)
    currentUrl.current = url
  }
  function navigateAdmin(url: string, replace = false) {
    if (!canLeaveAdmin()) return
    if (replace) { history.replaceState({ pibIndex: historyIndex.current }, '', url); currentUrl.current = url }
    else pushUrl(url)
    setAdminPath(url); setAdminOpen(true); setKnowledgeOpen(false); setLibraryOpen(false); setResource(undefined)
  }
  function navigate(id?: string) {
    if (!canLeaveAdmin()) return
    setChange(''); changePending.current = false
    setBriefsAvailableFor(null)
    setWorkbenchOpen(false)
    setKnowledgeOpen(false)
    setLibraryOpen(false)
    setAdminOpen(false)
    setEditing(false); setRemoving(false); setMissing(false)
    pushUrl(id ? `/following/${id}` : '/')
    setResource(id)
  }
  function readBrief(event: MouseEvent<HTMLAnchorElement>) {
    if (event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return
    const inbox = document.getElementById('brief-inbox')
    if (!inbox) return
    event.preventDefault()
    // A same-page jump must not restart the saved-request route or change its selected brief.
    history.replaceState(history.state, '', `${location.pathname}${location.search}#brief-inbox`)
    inbox.focus()
    inbox.scrollIntoView({ block: 'start' })
  }
  useEffect(() => {
    const legacy = new URLSearchParams(location.search)
    if (location.pathname === '/admin/providers' && (legacy.has('trace_run') || legacy.has('trace_tracking') || location.hash === '#llm-traces')) {
      const params = new URLSearchParams()
      if (legacy.get('trace_tracking')) params.set('need', legacy.get('trace_tracking')!)
      if (legacy.get('trace_run')) params.set('run', legacy.get('trace_run')!)
      const url = `/admin/executions${params.size ? `?${params}` : ''}`
      history.replaceState(null, '', url); currentUrl.current = url; setAdminPath(url)
    }
    history.replaceState({ ...history.state, pibIndex: historyIndex.current }, '', location.href)
    const back = () => {
      if (restoringHistory.current) { restoringHistory.current = false; return }
      const nextIndex = history.state?.pibIndex
      if (!canLeaveAdmin()) {
        if (typeof nextIndex === 'number' && nextIndex !== historyIndex.current) { restoringHistory.current = true; history.go(historyIndex.current - nextIndex) }
        else history.pushState({ pibIndex: historyIndex.current }, '', currentUrl.current)
        return
      }
      if (typeof nextIndex === 'number') historyIndex.current = nextIndex
      currentUrl.current = location.pathname + location.search
      setAdminPath(currentUrl.current)
      generation.current++; setBusy(false); setTracking(null); setError(''); setChange(''); changePending.current = false; setEditing(false); setRemoving(false); setMissing(false); setResource(pathId()); setWorkbenchOpen(location.pathname.endsWith('/research')); setKnowledgeOpen(location.pathname === '/knowledge'); setLibraryOpen(location.pathname === '/documents'); setAdminOpen(location.pathname.startsWith('/admin/'))
    }
    addEventListener('popstate', back)
    return () => removeEventListener('popstate', back)
  }, [])
  useEffect(() => {
    setWorkbenchAllowed(false)
    setAdminAllowed(false)
    setTraceAllowed(false)
    setLibraryAllowed(false)
    if (!session) return
    const controller = new AbortController()
    void request<{ research_workbench: boolean; provider_administration?: boolean; llm_execution_trace?: boolean; library?: boolean }>('/api/v1/capabilities', session.accessToken, undefined, controller.signal)
      .then(value => { if (!controller.signal.aborted) { setWorkbenchAllowed(value.research_workbench === true); setAdminAllowed(value.provider_administration === true); setTraceAllowed(value.llm_execution_trace === true); setLibraryAllowed(value.library === true) } })
      .catch(() => { /* Optional diagnostics stays hidden if policy is unavailable. */ })
    return () => controller.abort()
  }, [session])
  useEffect(() => {
    if (!academicDemo || simulatedProviders || !session || adminOpen) return
    const controller = new AbortController()
    void request<{ execution_issue?: string | null }>('/api/v1/capabilities', session.accessToken, undefined, controller.signal)
      .then(value => { if (!controller.signal.aborted) setExecutionIssue(value.execution_issue || '') })
      .catch(() => { if (!controller.signal.aborted) setExecutionIssue('Provider readiness unavailable. Check Administration and try again.') })
    return () => controller.abort()
  }, [session, adminOpen])
  useEffect(() => {
    heading.current?.querySelector<HTMLElement>('h1')?.focus()
  }, [login, requested, session, resource, editing, removing, missing, tracking?.state, tracking?.question?.id])

  function clearOwnerDrafts() {
    setBriefsAvailableFor(null)
    setMessage(''); setChange(''); setItems(null); changePending.current = false
    setEditing(false); setRemoving(false)
  }
  function handleError(cause: unknown) {
    if (cause instanceof ApiError && [401, 403].includes(cause.status)) {
      generation.current++; setSession(null); setTracking(null); setLogin(true); setBusy(false)
      clearOwnerDrafts()
      setRequested(false); setOtp(''); setError('Please sign in to continue.')
    } else if (cause instanceof ApiError && cause.status === 409) {
      setError('This has changed since you opened it. Please refresh and try again.')
    } else if (cause instanceof ApiError && cause.status === 404) {
      generation.current++; setTracking(null); clearOwnerDrafts(); setMissing(true); setBusy(false)
      setError("We couldn't find that item.")
    } else setError(friendlyError)
  }
  useEffect(() => {
    if (!session || resource || sideOpen || adminOpen) return
    const controller = new AbortController()
    setItems(null)
    void request<{ items: Tracking[] }>('/api/v1/tracking', session.accessToken, undefined, controller.signal)
      .then(value => { if (!controller.signal.aborted) setItems(value.items) })
      .catch(cause => { if (!controller.signal.aborted) handleError(cause) })
    return () => controller.abort()
  }, [session, resource, reload, sideOpen, adminOpen])
  useEffect(() => {
    if (!session || sideOpen || adminOpen || !resource || tracking?.state === 'needs_input' || tracking?.state === 'saved' || tracking?.state === 'error') return
    const controller = new AbortController()
    let timer: ReturnType<typeof setTimeout>
    let stopped = false
    async function poll() {
      try {
        const view = await request<Tracking>(`/api/v1/tracking/${resource}`, session!.accessToken, undefined, controller.signal)
        if (stopped) return
        setTracking(view)
        if (view.state === 'working') timer = setTimeout(poll, 1500)
      } catch (cause) { if (!stopped) handleError(cause) }
    }
    void poll()
    return () => { stopped = true; controller.abort(); clearTimeout(timer) }
  }, [session, resource, tracking?.state, reload, sideOpen, adminOpen])

  async function signIn(event: FormEvent) {
    event.preventDefault(); setBusy(true); setError('')
    try {
      if (!requested) {
        await request('/auth/otp/request', undefined, { emailId: email })
        setRequested(true)
      } else {
        const verified = verifiedSession.current || await request<Session>('/auth/otp/verify', undefined, { emailId: email, otp })
        verifiedSession.current = verified
        const me = await request<{ user: User }>('/me', verified.accessToken)
        if (me.user.status !== 'ACTIVE' || !me.user.roles.includes('USER')) throw new Error('Unavailable')
        setSession({ accessToken: verified.accessToken, user: me.user }); verifiedSession.current = null; setLogin(false); setOtp('')
      }
    } catch (cause) {
      if (verifiedSession.current && cause instanceof ApiError && [401, 403].includes(cause.status)) {
        verifiedSession.current = null; setRequested(false); setOtp('')
        setError('Please request a new sign-in code.')
      } else setError(cause instanceof ApiError && cause.status === 429 ? 'Please wait a moment before trying again.' :
        verifiedSession.current ? friendlyError :
        requested ? 'We couldn’t verify that code. Check it and try again.' : friendlyError)
    } finally { setBusy(false) }
  }

  async function selectLocalPersona(persona: string) {
    setBusy(true); setError('')
    try {
      const verified = await request<{ accessToken: string }>('/auth/local/login', undefined, academicDemo ? { emailId: persona } : { persona })
      const me = await request<{ user: User }>('/me', verified.accessToken)
      if (me.user.status !== 'ACTIVE' || !me.user.roles.includes('USER')) throw new Error('Unavailable')
      setSession({ accessToken: verified.accessToken, user: me.user }); setLogin(false)
    } catch { setError('Local login unavailable. Check the selected development mode and service logs.') }
    finally { setBusy(false) }
  }

  async function create(event: FormEvent) {
    event.preventDefault()
    if (executionIssue) return
    setBusy(true); setError('')
    const current = ++generation.current
    try {
      const view = await request<Tracking>('/api/v1/tracking', session!.accessToken, { message })
      if (current !== generation.current) return
      setTracking(view); navigate(view.id)
    } catch (cause) { if (current === generation.current) handleError(cause) }
    finally { if (current === generation.current) setBusy(false) }
  }
  async function answer(value: Answer) {
    setBusy(true); setError('')
    const current = generation.current
    try {
      const view = await request<Tracking>(`/api/v1/tracking/${resource}/responses`, session!.accessToken, value)
      if (current === generation.current) setTracking(view)
    } catch (cause) { if (current === generation.current) handleError(cause) }
    finally { if (current === generation.current) setBusy(false) }
  }
  async function signOut(keepRequest = false) {
    if (!canLeaveAdmin()) return
    const token = session!.accessToken
    generation.current++; clearOwnerDrafts(); setTracking(null); setSession(null); setLogin(true)
    setBusy(true); setError('')
    try {
      await request('/auth/logout', token, {})
      adminNavigation.current = 'clean'
      clearOwnerDrafts()
      generation.current++; setSession(null); setTracking(null); setRequested(false)
      setLogin(keepRequest); if (!keepRequest) navigate(); setBusy(false)
    } catch (cause) { handleError(cause); setBusy(false) }
  }
  async function saveChange(event: FormEvent) {
    event.preventDefault(); if (busy || changePending.current) return
    changePending.current = true
    setBusy(true); setError('')
    const current = generation.current
    try {
      await request<Tracking>(`/api/v1/tracking/${resource}/changes`, session!.accessToken,
        { message: change }, undefined, { etag: tracking?.etag })
      if (current === generation.current) { setEditing(false); setTracking(null); setChange('') }
    } catch (cause) { if (current === generation.current) handleError(cause) }
    finally { if (current === generation.current) { changePending.current = false; setBusy(false) } }
  }
  async function remove() {
    setBusy(true); setError('')
    const current = generation.current
    try {
      await request(`/api/v1/tracking/${resource}`, session!.accessToken, undefined, undefined, { method: 'DELETE' })
      if (current === generation.current) another()
    } catch (cause) {
      if (current === generation.current) {
        if (cause instanceof ApiError && cause.status === 404) another()
        else handleError(cause)
      }
    } finally { if (current === generation.current) setBusy(false) }
  }
  function refresh() { generation.current++; setTracking(null); setEditing(false); setRemoving(false); setMissing(false); setError(''); setReload(value => value + 1) }
  function another() { generation.current++; setBusy(false); setTracking(null); setMessage(''); setError(''); navigate() }

  return <div className={`shell${session && adminOpen ? ' admin-shell' : session && libraryOpen ? ' library-shell' : ''}`}>
    <header><a href="/" onClick={event => { event.preventDefault(); another() }} className="brand">Things I follow<span aria-hidden="true"> ·</span></a>
      {session && <nav aria-label="Account">{libraryAllowed && <button className="quiet" disabled={busy} aria-current={libraryOpen && !adminOpen ? 'page' : undefined} onClick={() => {
        if (!canLeaveAdmin()) return
        generation.current++; setTracking(null); setResource(undefined); setError(''); setLibraryOpen(true); setKnowledgeOpen(false); setAdminOpen(false)
        pushUrl('/documents')
      }}>My documents</button>}<button className="quiet" disabled={busy} onClick={() => {
        if (!canLeaveAdmin()) return
        generation.current++; setTracking(null); setResource(undefined); setError(''); setKnowledgeOpen(true); setLibraryOpen(false); setAdminOpen(false)
        pushUrl('/knowledge')
      }}>What I know about you</button>{adminAllowed && <button className="quiet" disabled={busy} onClick={() => {
        navigateAdmin('/admin/providers')
      }}>Administration</button>}<button className="quiet" disabled={busy} onClick={() => void signOut()}>Sign out</button></nav>}</header>
    <main ref={heading} aria-busy={busy}>
      {academicDemo ? <p role="status">{import.meta.env.VITE_PIB_ACADEMIC_CLOUD === '1' ? 'Academic cloud demo' : 'Academic localhost demo'}: email ownership is not verified. Every user is an Admin; use throwaway data.</p> : localLogin && <p role="status">Local development only: simulated Admin/User identity.</p>}
      {academicDemo && !simulatedProviders && <p role="status">Real providers selected. Add your own API key in Administration. Internal demo allowances do not fund your provider account.</p>}
      {localLogin && !academicDemo && !simulatedProviders && <p role="status">Live providers selected. Real execution requires Platform DEV IAM and separate financial authorization.</p>}
      {session && !adminOpen && executionIssue && <p role="status">{executionIssue}</p>}
      {simulatedProviders && <p role="status">Simulated providers: no external requests. Intent formation, research and model-based knowledge are unavailable. Provider settings and credentials can be developed without spending.</p>}
      {error && <div className="error" role="alert"><p>{error}</p>
        {session && !adminOpen && <button className="quiet" onClick={refresh} disabled={busy}>Refresh</button>}</div>}
      {!session && !login && <section className="landing">
        <p className="eyebrow">Your interests, in your words</p>
        <h1 tabIndex={-1}>Stay informed about what matters to you.</h1>
        <p className="intro">Tell me what you’d like to follow. I’ll help capture exactly what you want to know.</p>
        <button onClick={() => setLogin(true)}>Sign in</button>
        <div className="examples"><p className="eyebrow">A few ideas</p>
          <ul><li>Important developments in deep learning</li><li>Marathi plays coming to Pune</li><li>Changes in home loan interest rates</li></ul></div>
      </section>}
      {!session && login && localLogin && <section>
        <h1>{academicDemo ? 'Academic demo sign in' : 'Local development sign in'}</h1>
        {academicDemo ? <form onSubmit={event => { event.preventDefault(); void selectLocalPersona(email) }}>
          <label htmlFor="demo-email">Email</label><input id="demo-email" type="email" autoComplete="email" value={email} required disabled={busy} onChange={event => setEmail(event.target.value)} />
          <button disabled={busy}>{busy ? 'Signing in…' : 'Sign in'}</button>
        </form> : <><p>Select a simulated persona. No email or OTP is used.</p>
        <button disabled={busy} onClick={() => void selectLocalPersona('admin')}>Local Admin</button>
        <button disabled={busy} onClick={() => void selectLocalPersona('user')}>Local User</button></>}
      </section>}
      {!session && login && !localLogin && <section>
        <h1 tabIndex={-1}>{requested ? 'Check your email' : 'Sign in'}</h1>
        <p>{requested ? 'If your account can sign in, a code will be sent. Enter it below.' : 'Use your email to receive a sign-in code.'}</p>
        <form onSubmit={event => void signIn(event)}>
          <label htmlFor="email">Email</label><input id="email" type="email" autoComplete="email"
            value={email} disabled={busy || requested} onChange={event => setEmail(event.target.value)} required />
          {requested && <><label htmlFor="otp">Email code</label><input id="otp" inputMode="numeric" pattern="[0-9]{6}" maxLength={6}
            autoComplete="one-time-code" value={otp} disabled={busy} onChange={event => setOtp(event.target.value)} required /></>}
          <button disabled={busy}>{busy ? 'Please wait…' : requested ? 'Verify code' : 'Send code'}</button>
        </form>
        {requested && <button className="quiet" disabled={busy} onClick={() => { verifiedSession.current = null; setRequested(false); setOtp(''); setError('') }}>Use another email or request a new code</button>}
        <button className="quiet" disabled={busy} onClick={() => { setLogin(false); setError('') }}>Back</button>
      </section>}
      {session && adminOpen && adminAllowed && <Admin
        key={`providers-${sessionViewKey}`}
        token={session.accessToken} onBack={another}
        path={adminPath} navigate={navigateAdmin} traceAllowed={traceAllowed}
        onNavigationState={state => { adminNavigation.current = state }}
        onExpired={() => handleError(new ApiError(401))} />}
      {session && adminOpen && !adminAllowed && <p role="status">Provider administration is unavailable.</p>}
      {session && !adminOpen && <Consent key={`consent-${sessionViewKey}`} token={session.accessToken} reload={consentReload}
        onChanged={() => setConsentReload(value => value + 1)}
        onExpired={() => handleError(new ApiError(401))} />}
      {session && !adminOpen && libraryOpen && <Library key={`library-${sessionViewKey}`} token={session.accessToken} admin={adminAllowed} simulated={simulatedProviders}
        onExpired={() => handleError(new ApiError(401))} />}
      {session && !adminOpen && knowledgeOpen && <Knowledge key={`knowledge-${sessionViewKey}`} token={session.accessToken}
        onExpired={() => handleError(new ApiError(401))} controlsRevision={consentReload} onControlsChanged={() => setConsentReload(value => value + 1)} />}
      {session && !adminOpen && !sideOpen && !resource && <section>
        <p className="eyebrow">Make room for what matters</p>
        <h1 tabIndex={-1}>What would you like to follow?</h1>
        <form onSubmit={event => void create(event)}>
          <label htmlFor="message">Tell me what you’re interested in</label>
          <textarea id="message" rows={6} maxLength={8000} value={message} disabled={busy}
            placeholder="For example, important developments in deep learning…"
            onChange={event => setMessage(event.target.value)} required />
          <button disabled={busy || !message.trim() || simulatedProviders || !!executionIssue}>{busy ? 'Working on it…' : 'Continue'}</button>
        </form>
        <p className="note">We’ll capture what you want to know. Research can be requested after saving when available.</p>
        <section className="following" aria-labelledby="following-heading">
          <h2 id="following-heading">Things I follow</h2>
          {!items ? <p role="status">Loading…</p> : !items.length ? <><p>Nothing here yet.</p><p>Tell me something you'd like to follow above.</p></> :
            <div className="following-list">{items.map(item => <a key={item.id} href={`/following/${item.id}`} onClick={event => {
              event.preventDefault(); generation.current++; setTracking(null); setError(''); navigate(item.id)
            }}><span><strong>{item.title || (item.state === 'needs_input' ? 'Needs your input' : item.state === 'working' ? 'Working on it…' : 'Couldn’t save this')}</strong>
              {item.summary && <small>{item.summary}</small>}
              {item.message && <small>{item.message}</small>}
              {item.frequency_label && <small>{item.frequency_label}</small>}</span><span aria-hidden="true">›</span></a>)}</div>}
        </section>
      </section>}
      {session && !adminOpen && !sideOpen && resource && !workbenchOpen && <button className="quiet" disabled={busy} onClick={another}>‹ Back</button>}
      {session && !adminOpen && !sideOpen && resource && missing && <section><h1 tabIndex={-1}>Item unavailable</h1><p>Return to the things you follow to choose another item.</p></section>}
      {session && !adminOpen && !sideOpen && resource && !missing && !removing && (!tracking || tracking.state === 'working') && <section role="status">
        <div className="pulse" aria-hidden="true" /><h1 tabIndex={-1}>Working on it…</h1><p>You can leave this page open. It will update when ready.</p>
      </section>}
      {session && !adminOpen && !sideOpen && !missing && !removing && !editing && tracking && tracking.state !== 'saved' && <FormationDraft value={tracking} />}
      {session && !adminOpen && !sideOpen && !missing && !removing && tracking?.state === 'needs_input' && tracking.question && <Clarification key={tracking.question.id}
        question={tracking.question} busy={busy} onAnswer={value => void answer(value)} />}
      {session && !adminOpen && !sideOpen && !missing && tracking?.state === 'saved' && !editing && !removing && workbenchOpen && <ResearchWorkbench
        key={`${sessionViewKey}-${tracking.id}-${tracking.etag}`} token={session.accessToken} id={tracking.id} etag={tracking.etag}
        traceAdmin={traceAllowed}
        onExpired={() => handleError(new ApiError(401))} onBack={() => navigate(tracking.id)} />}
      {session && !adminOpen && !sideOpen && !missing && tracking?.state === 'saved' && !editing && !removing && !workbenchOpen && <section>
        <p className="eyebrow">Captured for you</p><h1 tabIndex={-1}>Saved.</h1><p>I’ve captured what you’d like to follow.</p>
        {tracking.id === resource && briefsAvailableFor === researchViewKey &&
          <p><a className="read-brief" href="#brief-inbox" onClick={readBrief}>Read published brief</a></p>}
        <div className="saved"><h2>{tracking.title}</h2><p>{tracking.description}</p></div>
        {!!tracking.details?.length && <dl className="saved-details">{tracking.details.map(detail =>
          <div key={detail.key}><dt>{detail.label}</dt><dd>{detail.value}</dd></div>)}</dl>}
        {tracking.frequency_label && !tracking.details?.some(detail => detail.key === 'cadence') &&
          <p><strong>How often</strong><br />{tracking.frequency_label}</p>}
        {!!tracking.unresolved_information?.length && <section aria-labelledby="unspecified-heading">
          <h2 id="unspecified-heading">Still unspecified</h2><ul>{tracking.unresolved_information.map((item, index) =>
            <li key={index}>{item}</li>)}</ul></section>}
        <Monitoring key={`monitoring-${sessionViewKey}-${tracking.id}-${tracking.etag}`} token={session.accessToken} id={tracking.id} etag={tracking.etag}
          onExpired={() => handleError(new ApiError(401))} />
        <ResearchResult key={researchViewKey} token={session.accessToken} id={tracking.id} etag={tracking.etag}
          onBriefsAvailable={available => setBriefsAvailableFor(available ? researchViewKey : null)}
          library={libraryAllowed} onExpired={() => handleError(new ApiError(401))} />
        {libraryAllowed && <TopicDocuments key={`documents-${sessionViewKey}-${tracking.id}`} token={session.accessToken}
          trackingId={tracking.id} onExpired={() => handleError(new ApiError(401))} />}
        <div className="saved-actions"><button disabled={busy} onClick={() => { setEditing(true); setChange(''); setError('') }}>Edit</button>
        <button className="quiet" onClick={another}>Follow something else</button></div>
        {workbenchAllowed && <button className="quiet" onClick={() => {
          setWorkbenchOpen(true); pushUrl(`/following/${tracking.id}/research`)
        }}>View research details</button>}
      </section>}
      {session && !adminOpen && !sideOpen && !missing && editing && <section>
        <h1 tabIndex={-1}>What would you like to change?</h1>
        <p className="current-description">{tracking?.description}</p>
        <form onSubmit={event => void saveChange(event)}>
          <label htmlFor="change">Describe the change in your own words</label>
          <textarea id="change" rows={5} maxLength={8000} value={change} disabled={busy} required onChange={event => setChange(event.target.value)} />
          <button disabled={busy || !change.trim()}>{busy ? 'Working on it…' : 'Save changes'}</button>
        </form><button className="quiet" disabled={busy} onClick={() => setEditing(false)}>Cancel</button>
      </section>}
      {session && !adminOpen && !sideOpen && !missing && removing && <section>
        <h1 tabIndex={-1}>Remove this?</h1>{tracking?.title && <h2>{tracking.title}</h2>}<p>It will no longer appear in your list.</p>
        <div className="confirmation"><button className="quiet" disabled={busy} onClick={() => setRemoving(false)}>Keep it</button>
          <button disabled={busy} onClick={() => void remove()}>{busy ? 'Removing…' : 'Remove'}</button></div>
      </section>}
      {session && !adminOpen && !sideOpen && !missing && !removing && tracking?.state === 'error' && !editing && <section>
        <h1 tabIndex={-1}>We couldn’t save this.</h1><p>This request has not been saved. Research cannot start yet.</p>
        <button disabled={busy} onClick={refresh}>Refresh request</button>
        {canRecover(tracking, 'edit_request') && <button disabled={busy} onClick={() => { setChange(value => value || retainedText(tracking)); setEditing(true); setError('') }}>Edit retained request</button>}
        {canRecover(tracking, 'reauthenticate') && <button disabled={busy} onClick={() => void signOut(true)}>Sign in again</button>}
      </section>}
      {session && !adminOpen && !sideOpen && resource && !missing && tracking && !editing && !removing && !workbenchOpen && <div className="remove-action">
        <button className="quiet" disabled={busy} onClick={() => setRemoving(true)}>Remove</button>
      </div>}
    </main><footer>A little clarity about what you want to know.</footer>
  </div>
}
