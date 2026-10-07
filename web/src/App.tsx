import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { ApiError, request } from './api'
import type { Answer, Question, Session, Tracking, User } from './api'

const friendlyError = 'Something went wrong. Please try again.'
const pathId = () => /^\/following\/(trk_[a-f0-9]{32})$/.exec(location.pathname)?.[1]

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
  const [login, setLogin] = useState(false)
  const [email, setEmail] = useState('')
  const [otp, setOtp] = useState('')
  const [requested, setRequested] = useState(false)
  const [message, setMessage] = useState('')
  const [tracking, setTracking] = useState<Tracking | null>(null)
  const [resource, setResource] = useState(pathId)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [reload, setReload] = useState(0)
  const generation = useRef(0)
  const verifiedSession = useRef<Session | null>(null)
  const heading = useRef<HTMLDivElement>(null)

  function navigate(id?: string) {
    history.pushState(null, '', id ? `/following/${id}` : '/')
    setResource(id)
  }
  useEffect(() => {
    const back = () => { generation.current++; setBusy(false); setTracking(null); setError(''); setResource(pathId()) }
    addEventListener('popstate', back)
    return () => removeEventListener('popstate', back)
  }, [])
  useEffect(() => {
    heading.current?.querySelector<HTMLElement>('h1')?.focus()
  }, [login, requested, session, tracking?.state, tracking?.question?.id])

  function handleError(cause: unknown) {
    if (cause instanceof ApiError && cause.status === 401) {
      generation.current++; setSession(null); setTracking(null); setLogin(true)
      setRequested(false); setOtp(''); setError('Please sign in to continue.')
    } else if (cause instanceof ApiError && cause.status === 409) {
      setError('This question has changed. Please refresh and try again.')
    } else setError(friendlyError)
  }
  useEffect(() => {
    if (!session || !resource || tracking?.state === 'needs_input' || tracking?.state === 'saved' || tracking?.state === 'error') return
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
  }, [session, resource, tracking?.state, reload])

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
      if (verifiedSession.current && cause instanceof ApiError && cause.status === 401) {
        verifiedSession.current = null; setRequested(false); setOtp('')
        setError('Please request a new sign-in code.')
      } else setError(cause instanceof ApiError && cause.status === 429 ? 'Please wait a moment before trying again.' :
        verifiedSession.current ? friendlyError :
        requested ? 'We couldn’t verify that code. Check it and try again.' : friendlyError)
    } finally { setBusy(false) }
  }

  async function create(event: FormEvent) {
    event.preventDefault(); setBusy(true); setError('')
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
  async function signOut() {
    setBusy(true); setError('')
    try {
      await request('/auth/logout', session!.accessToken, {})
      generation.current++; setSession(null); setTracking(null); setRequested(false); navigate(); setBusy(false)
    } catch (cause) { handleError(cause); setBusy(false) }
  }
  function refresh() { setTracking(null); setError(''); setReload(value => value + 1) }
  function another() { generation.current++; setBusy(false); setTracking(null); setMessage(''); setError(''); navigate() }

  return <div className="shell">
    <header><a href="/" onClick={event => { event.preventDefault(); another() }} className="brand">Things I follow<span aria-hidden="true"> ·</span></a>
      {session && <button className="quiet" disabled={busy} onClick={() => void signOut()}>Sign out</button>}</header>
    <main ref={heading} aria-busy={busy}>
      {error && <div className="error" role="alert"><p>{error}</p>
        {session && resource && <button className="quiet" onClick={refresh} disabled={busy}>Refresh</button>}</div>}
      {!session && !login && <section className="landing">
        <p className="eyebrow">Your interests, in your words</p>
        <h1 tabIndex={-1}>Stay informed about what matters to you.</h1>
        <p className="intro">Tell me what you’d like to follow. I’ll help capture exactly what you want to know.</p>
        <button onClick={() => setLogin(true)}>Sign in</button>
        <div className="examples"><p className="eyebrow">A few ideas</p>
          <ul><li>Important developments in deep learning</li><li>Marathi plays coming to Pune</li><li>Changes in home loan interest rates</li></ul></div>
      </section>}
      {!session && login && <section>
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
      {session && !resource && <section>
        <p className="eyebrow">Make room for what matters</p>
        <h1 tabIndex={-1}>What would you like to follow?</h1>
        <form onSubmit={event => void create(event)}>
          <label htmlFor="message">Tell me what you’re interested in</label>
          <textarea id="message" rows={6} maxLength={8000} value={message} disabled={busy}
            placeholder="For example, important developments in deep learning…"
            onChange={event => setMessage(event.target.value)} required />
          <button disabled={busy || !message.trim()}>{busy ? 'Working on it…' : 'Continue'}</button>
        </form>
        <p className="note">We’ll capture what you want to know. Updates aren’t available yet.</p>
      </section>}
      {session && resource && (!tracking || tracking.state === 'working') && <section role="status">
        <div className="pulse" aria-hidden="true" /><h1 tabIndex={-1}>Working on it…</h1><p>You can leave this page open. It will update when ready.</p>
      </section>}
      {session && tracking?.state === 'needs_input' && tracking.question && <Clarification key={tracking.question.id}
        question={tracking.question} busy={busy} onAnswer={value => void answer(value)} />}
      {session && tracking?.state === 'saved' && <section>
        <p className="eyebrow">Captured for you</p><h1 tabIndex={-1}>Saved.</h1><p>I’ve captured what you’d like to follow.</p>
        <div className="saved"><h2>{tracking.title}</h2><p>{tracking.description}</p></div>
        <button onClick={another}>Follow something else</button>
      </section>}
      {session && tracking?.state === 'error' && <section>
        <h1 tabIndex={-1}>We couldn’t save this.</h1><p>{friendlyError}</p><button onClick={another}>Try again</button>
      </section>}
    </main><footer>A little clarity about what you want to know.</footer>
  </div>
}
