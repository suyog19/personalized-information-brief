import { FormationDraft, canRecover, retainedText } from './FormationDraft'
import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { ApiError, request } from './api'
import type { Answer, Question, Session, Tracking } from './api'
import { Research } from './Research'
import { Brief, Briefs } from './Briefs'

const logoutKey = 'pib-consumer-logout-pending-v1'
function logoutPending() {
  try { return localStorage.getItem(logoutKey) === '1' } catch { return false }
}
function hasSessionStorage() {
  try {
    const key = 'pib-consumer-session-storage-probe'
    localStorage.setItem(key, '1')
    const available = localStorage.getItem(key) === '1'
    localStorage.removeItem(key)
    return available
  } catch { return false }
}
const pendingKey = 'pib-consumer-create-unacknowledged-v1'
const resourcePath = (id: string) => `/following/${id}`
const idAt = (path: string) =>
  /^\/following\/(trk_[a-f0-9]{32})(?:\/briefs\/brf_[a-f0-9]{32})?$/.exec(
    path
  )?.[1]
function pending() {
  try {
    return sessionStorage.getItem(pendingKey) === '1'
  } catch {
    return false
  }
}
function markPending(value: boolean) {
  try {
    if (value) sessionStorage.setItem(pendingKey, '1')
    else sessionStorage.removeItem(pendingKey)
  } catch {
    /* Memory still guards this mounted app. */
  }
}
function Clarification({
  question: q,
  busy,
  answer
}: {
  question: Question
  busy: boolean
  answer: (value: Answer) => void
}) {
  const [text, setText] = useState('')
  const [selected, setSelected] = useState<string[]>([])
  return (
    <section>
      <h1 tabIndex={-1}>{q.text}</h1>
      <fieldset disabled={busy}>
        <legend>Choose your answer</legend>
        {q.options.map((option) =>
          q.multiple ? (
            <label className="choice" key={option.id}>
              <input
                type="checkbox"
                checked={selected.includes(option.id)}
                onChange={(e) =>
                  setSelected(
                    e.target.checked
                      ? [...selected, option.id]
                      : selected.filter((id) => id !== option.id)
                  )
                }
              />
              {option.label}
            </label>
          ) : (
            <button
              key={option.id}
              onClick={() =>
                answer({ question_id: q.id, option_id: option.id })
              }
            >
              {option.label}
            </button>
          )
        )}
        {q.multiple && (
          <button
            disabled={!selected.length}
            onClick={() => answer({ question_id: q.id, option_ids: selected })}
          >
            Continue with selected
          </button>
        )}
        {q.allow_text && (
          <form
            onSubmit={(e) => {
              e.preventDefault()
              if (text.trim()) answer({ question_id: q.id, message: text })
            }}
          >
            <label htmlFor="answer">Your answer in your own words</label>
            <textarea
              id="answer"
              required
              maxLength={8000}
              value={text}
              onChange={(e) => setText(e.target.value)}
            />
            <button disabled={!text.trim()}>Send answer</button>
          </form>
        )}
        {q.allow_skip && (
          <button onClick={() => answer({ question_id: q.id, skip: true })}>
            Skip for now
          </button>
        )}
      </fieldset>
    </section>
  )
}
const ideas = [
  ['Everyday life', 'Vegetables for a sunny balcony', 'Explore once'],
  ['Money', 'Changes in home loan rates', 'Follow over time'],
  ['Learning & career', 'Skills for my next career move', 'Explore once'],
  ['Culture', 'Marathi theatre in Pune', 'Follow over time'],
  ['Science', 'What is new in space research?', 'Follow over time'],
  ['Technology', 'Choosing an electric car', 'Explore once'],
  ['Travel', 'Ideas for a slower holiday', 'Explore once'],
  ['Wellbeing', 'Understanding public exercise guidance', 'Explore once']
]

type EditBinding = { id: string; etag: string; runId: string; revision: number }
function editBindingFor(value: Tracking): EditBinding | null {
  if (!value.etag || !canRecover(value, 'edit_request') || !value.recovery) return null
  return { id: value.id, etag: value.etag, runId: value.recovery.run_id, revision: value.recovery.revision }
}
function matchesEdit(binding: EditBinding, value: Tracking) {
  const current = editBindingFor(value)
  return current?.id === binding.id && current.etag === binding.etag &&
    current.runId === binding.runId && current.revision === binding.revision
}

export function App() {
  const [session, setSession] = useState<Session | null>(null)
  const [path, setPath] = useState(location.pathname)
  const [login, setLogin] = useState(location.pathname !== '/')
  const anonymousLogin = useRef(false)
  anonymousLogin.current = !session && login
  const [email, setEmail] = useState(''),
    [otp, setOtp] = useState('')
  const [requested, setRequested] = useState(false)
  const otpVerified = useRef(false)
  const [restoring, setRestoring] = useState(true)
  const [logoutRetry, setLogoutRetry] = useState(logoutPending)
  const logoutBlocked = useRef(logoutPending())
  const channel = useRef<BroadcastChannel | null>(null)
  const [draft, setDraft] = useState('')
  const [editing, setEditing] = useState(false)
  const [change, setChange] = useState('')
  const editBinding = useRef<EditBinding | null>(null)
  const [items, setItems] = useState<Tracking[] | null>(null)
  const [view, setView] = useState<Tracking | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [uncertain, setUncertain] = useState(pending)
  const [reload, setReload] = useState(0)
  const generation = useRef(0),
    locked = useRef(false)
  const main = useRef<HTMLElement>(null)
  const id = idAt(path)
  const briefId =
    /^\/following\/trk_[a-f0-9]{32}\/briefs\/(brf_[a-f0-9]{32})$/.exec(
      path
    )?.[1]
  function clearEdit() {
    editBinding.current = null
    setChange(''); setEditing(false)
  }
  function openEdit() {
    if (!view || !id || view.id !== id) return
    const binding = editBindingFor(view)
    if (!binding) return
    if (!editBinding.current || !matchesEdit(editBinding.current, view)) setChange(retainedText(view))
    editBinding.current = binding
    setEditing(true)
  }
  function clearProtected() {
    generation.current++
    locked.current = false
    otpVerified.current = false
    setSession(null)
    setView(null)
    setItems(null)
    setDraft('')
    clearEdit()
    setOtp('')
    setEmail('')
    setRequested(false)
    setBusy(false)
    setLogin(true)
  }
  function handleError(cause: unknown) {
    if (
      cause instanceof ApiError &&
      (cause.status === 401 || cause.status === 403)
    ) {
      clearProtected()
      setError(
        cause.status === 403
          ? 'Access is unavailable for this account. Sign in with an authorized account.'
          : 'Please sign in again to continue.'
      )
    } else {
      if (cause instanceof ApiError && cause.status === 404) clearEdit()
      setView(null)
      setItems(null)
      setError(
        cause instanceof ApiError && cause.status === 404
          ? 'This request is unavailable or no longer accessible.'
          : cause instanceof ApiError && cause.status === 409
            ? 'This request has changed. Refresh to see the latest question.'
            : cause instanceof ApiError && cause.status === 429
              ? 'Please wait before trying again.'
              : 'PIB is unavailable right now. Refresh to check the saved state.'
      )
    }
  }
  function navigate(next: string) {
    if (locked.current) return
    generation.current++
    history.pushState(null, '', next)
    setPath(next)
    setView(null)
    setItems(null)
    clearEdit()
    setError('')
    setReload((n) => n + 1)
  }
  useEffect(() => {
    function back() {
      generation.current++
      locked.current = false
      setBusy(false)
      clearEdit()
      setPath(location.pathname)
      setView(null)
      setItems(null)
      setError('')
      setReload((n) => n + 1)
    }
    addEventListener('popstate', back)
    return () => {
      removeEventListener('popstate', back)
    }
  }, [])
  useEffect(() => {
    let alive = true
    const controller = new AbortController()
    async function restore() {
      if (!navigator.locks) {
        setRestoring(false)
        setError('This browser cannot securely coordinate sign-in. Use a browser with Web Locks support over HTTPS.')
        return
      }
      if (!hasSessionStorage()) {
        setRestoring(false)
        setError('This browser must allow site storage to safely coordinate sign-out. Enable site storage and try again.')
        return
      }
      if (logoutBlocked.current || logoutPending()) {
        setRestoring(false)
        return
      }
      if (locked.current) {
        if (anonymousLogin.current) return
        // A missed cross-tab notification must also invalidate pending mutation
        // responses. Reconcile their existing command through normal reads.
        clearProtected()
      }
      const current = ++generation.current
      const retained = editBinding.current
      setDraft('') // Unsubmitted input has no server-confirmed ownership binding.
      if (!retained) clearEdit()
      setSession(null); setView(null); setItems(null); setRestoring(true)
      try {
        const next = await request<Session>('/me', undefined, controller.signal)
        if (!alive || current !== generation.current || logoutBlocked.current) return
        if (next.user.status !== 'ACTIVE' || !next.user.roles.includes('USER')) throw new ApiError(403)
        if (retained) {
          let owned: Tracking
          try {
            owned = await request<Tracking>(`/api/v1/tracking/${retained.id}`, undefined, controller.signal)
          } catch (cause) {
            if (!alive || current !== generation.current) return
            if (!(cause instanceof ApiError && cause.status === 404)) throw cause
            clearEdit()
            setSession(next); setLogin(false)
            setError('This request is unavailable or no longer accessible.')
            return
          }
          if (!alive || current !== generation.current || editBinding.current !== retained) return
          if (matchesEdit(retained, owned)) setView(owned)
          else { clearEdit(); setView(owned) }
        }
        setSession(next); setLogin(false); setError('')
      } catch (cause) {
        if (!alive || current !== generation.current) return
        clearProtected()
        if (!(cause instanceof ApiError && cause.status === 401))
          setError('Your sign-in could not be confirmed. Please try again.')
        else setLogin(location.pathname !== '/')
      } finally {
        if (alive) setRestoring(false)
      }
    }
    function revalidate() {
      // Returning from email must not reset an anonymous OTP form. Authenticated
      // tabs still revalidate; mount and cross-tab sign-in restore independently.
      if (document.visibilityState === 'visible' && !anonymousLogin.current) void restore()
    }
    function invalidate(pending: boolean) {
      logoutBlocked.current = pending
      setLogoutRetry(pending)
      clearProtected(); setLogin(false); setRestoring(false)
    }
    function storage(event: StorageEvent) {
      if (event.key === logoutKey) invalidate(event.newValue === '1')
    }
    if (typeof BroadcastChannel !== 'undefined') {
      channel.current = new BroadcastChannel('pib-consumer-session-v1')
      channel.current.onmessage = (event: MessageEvent) => {
        if (event.data === 'logout-pending') invalidate(true)
        else if (event.data === 'signed-out') invalidate(false)
        else if (event.data === 'signed-in') void restore()
      }
    }
    addEventListener('focus', revalidate)
    addEventListener('pageshow', revalidate)
    addEventListener('storage', storage)
    document.addEventListener('visibilitychange', revalidate)
    void restore()
    return () => {
      alive = false; controller.abort(); channel.current?.close(); channel.current = null
      removeEventListener('focus', revalidate)
      removeEventListener('pageshow', revalidate)
      removeEventListener('storage', storage)
      document.removeEventListener('visibilitychange', revalidate)
    }
  }, [])
  useEffect(() => {
    if (!session) return
    let timer: ReturnType<typeof setTimeout>
    function checkExpiry() {
      const remaining = Date.parse(session!.session.expiresAt) - Date.now()
      if (!Number.isFinite(remaining) || remaining <= 0) {
        clearProtected()
        setError('Your sign-in has expired. Please sign in again.')
      } else timer = setTimeout(checkExpiry, Math.min(remaining, 2147483647))
    }
    checkExpiry()
    return () => clearTimeout(timer)
  }, [session])
  useEffect(() => {
    if (path === '/' && !session && !login) return
    main.current?.querySelector<HTMLElement>('h1')?.focus()
  }, [path, session, login, requested, view?.state, view?.question?.id, editing])
  useEffect(() => {
    if (!session || editing || (path !== '/' && !id)) return
    const controller = new AbortController(),
      current = generation.current
    let timer: ReturnType<typeof setTimeout>
    async function read() {
      try {
        if (id) {
          const next = await request<Tracking>(
            `/api/v1/tracking/${id}`,
            undefined,
            controller.signal
          )
          if (controller.signal.aborted || current !== generation.current)
            return
          if (editBinding.current && !matchesEdit(editBinding.current, next)) clearEdit()
          setView(next)
          if (next.state === 'working') timer = setTimeout(read, 1500)
        } else {
          const next = await request<{ items: Tracking[] }>(
            '/api/v1/tracking',
            undefined,
            controller.signal
          )
          if (controller.signal.aborted || current !== generation.current)
            return
          setItems(next.items)
          timer = setTimeout(read, 15000)
        }
      } catch (cause) {
        if (!controller.signal.aborted && current === generation.current)
          handleError(cause)
      }
    }
    void read()
    return () => {
      controller.abort()
      clearTimeout(timer)
    }
  }, [session, id, path, reload, editing])
  async function signIn(event: FormEvent) {
    event.preventDefault()
    if (locked.current || logoutBlocked.current) return
    if (!navigator.locks) {
      setError('This browser cannot securely coordinate sign-in. Use a browser with Web Locks support over HTTPS.')
      return
    }
    if (!hasSessionStorage()) {
      setError('This browser must allow site storage to safely coordinate sign-out. Enable site storage and try again.')
      return
    }
    locked.current = true
    setBusy(true)
    setError('')
    const current = generation.current
    try {
      if (!requested) {
        await request('/auth/otp/request', { emailId: email })
        if (current === generation.current) setRequested(true)
      } else {
        if (!navigator.locks) throw new Error('Browser session locking unavailable')
        await navigator.locks.request('pib-consumer-session-mutation-v1', async () => {
          if (current !== generation.current || logoutBlocked.current || logoutPending()) return
          if (!otpVerified.current) {
            await request<Session>('/auth/otp/verify', { emailId: email, otp })
            otpVerified.current = true
          }
          if (current !== generation.current || logoutBlocked.current || logoutPending()) return
          const next = await request<Session>('/me')
          if (current !== generation.current || logoutBlocked.current || logoutPending()) return
          if (next.user.status !== 'ACTIVE' || !next.user.roles.includes('USER')) throw new ApiError(403)
          setSession(next)
          otpVerified.current = false
          channel.current?.postMessage('signed-in')
          setLogin(false)
        })
        setOtp('')
        setEmail('')
        setLogin(false)
      }
    } catch (cause) {
      if (current === generation.current) {
        if (cause instanceof ApiError && [401, 403].includes(cause.status)) {
          otpVerified.current = false
          setRequested(false)
          setOtp('')
        }
        setError(
          cause instanceof ApiError && cause.status === 429
            ? 'Please wait before requesting another code.'
            : !navigator.locks ? 'This browser cannot securely coordinate sign-in. Use a browser with Web Locks support over HTTPS.'
            : 'Sign-in could not be completed. Check your account or code and try again.'
        )
      }
    } finally {
      if (current === generation.current) {
        locked.current = false
        setBusy(false)
      }
    }
  }
  async function create(event: FormEvent) {
    event.preventDefault()
    if (!session || locked.current || uncertain || !draft.trim()) return
    locked.current = true
    setBusy(true)
    setError('')
    markPending(true)
    setUncertain(true)
    const current = ++generation.current
    try {
      const next = await request<Tracking>(
        '/api/v1/tracking',
        { message: draft }
      )
      if (!/^trk_[a-f0-9]{32}$/.test(next.id))
        throw new Error('Missing acknowledgement')
      if (current !== generation.current) return
      // Put the acknowledged resource in the URL before permitting another action.
      history.pushState(null, '', resourcePath(next.id))
      setPath(resourcePath(next.id))
      setView(next)
      setDraft('')
      markPending(false)
      setUncertain(false)
      setReload((n) => n + 1)
    } catch (cause) {
      if (current !== generation.current) return
      if (
        cause instanceof ApiError &&
        cause.status >= 400 &&
        cause.status < 500
      ) {
        markPending(false)
        setUncertain(false)
      }
      handleError(cause)
    } finally {
      if (current === generation.current) {
        locked.current = false
        setBusy(false)
      }
    }
  }
  async function answer(value: Answer) {
    if (!session || !id || locked.current) return
    locked.current = true
    setBusy(true)
    setError('')
    const current = ++generation.current
    try {
      await request(
        `/api/v1/tracking/${id}/responses`,
        value
      )
      if (current === generation.current) {
        setView(null)
        setReload((n) => n + 1)
      }
    } catch (cause) {
      if (current === generation.current) handleError(cause)
    } finally {
      if (current === generation.current) {
        locked.current = false
        setBusy(false)
      }
    }
  }
  async function saveChange(event: FormEvent) {
    event.preventDefault()
    if (!session || !id || locked.current || !change.trim() || !view?.etag) return
    locked.current = true; setBusy(true); setError('')
    const current = ++generation.current
    try {
      await request(`/api/v1/tracking/${id}/changes`, { message: change }, undefined, { etag: view.etag })
      if (current === generation.current) {
        clearEdit(); setView(null); setReload(n => n + 1)
      }
    } catch (cause) {
      if (current === generation.current) handleError(cause)
    } finally {
      if (current === generation.current) { locked.current = false; setBusy(false) }
    }
  }
  async function signOut() {
    if (locked.current) return
    logoutBlocked.current = true
    try { localStorage.setItem(logoutKey, '1') } catch { /* This tab still remains locked. */ }
    setLogoutRetry(true)
    clearProtected(); setRestoring(false); setLogin(false); setError('')
    channel.current?.postMessage('logout-pending')
    locked.current = true; setBusy(true)
    try {
      if (!navigator.locks) throw new Error('Browser session locking unavailable')
      await navigator.locks.request('pib-consumer-session-mutation-v1', async () => {
        await request('/auth/logout', {})
      })
      logoutBlocked.current = false
      try { localStorage.removeItem(logoutKey) } catch { /* Retry remains safe after reload. */ }
      setLogoutRetry(false)
      channel.current?.postMessage('signed-out')
    } catch {
      setError('Platform sign-out could not be confirmed. Retry sign-out to revoke this browser session.')
    } finally {
      locked.current = false; setBusy(false)
    }
  }
  function link(event: React.MouseEvent<HTMLAnchorElement>, next: string) {
    if (
      !event.metaKey &&
      !event.ctrlKey &&
      !event.shiftKey &&
      event.button === 0
    ) {
      event.preventDefault()
      navigate(next)
    }
  }
  return (
    <div className="shell">
      <a className="skip" href="#main">
        Skip to content
      </a>
      <header>
        <a className="brand" href="/" onClick={(e) => link(e, '/')}>
          Your brief <span>PIB · DEV</span>
        </a>
        <nav aria-label="Account">
          {session ? (
            <>
              <a href="/" onClick={(e) => link(e, '/')}>
                Home
              </a>
              <a href="/new" onClick={(e) => link(e, '/new')}>
                New request
              </a>
              <button disabled={busy} onClick={() => void signOut()}>
                Sign out
              </button>
            </>
          ) : (
            <button disabled={busy || restoring || logoutRetry} onClick={() => setLogin(true)}>
              Sign in
            </button>
          )}
        </nav>
      </header>
      <main id="main" ref={main} tabIndex={-1} aria-busy={busy}>
        {restoring && <p role="status">Checking your sign-in.</p>}
        {logoutRetry && <section><h1>Finish signing out</h1><p>Protected content is hidden. Platform revocation is still required.</p><button disabled={busy} onClick={() => void signOut()}>Retry sign-out</button></section>}
        {error && (
          <div role="alert">
            <p>{error}</p>
            {session && (
              <button
                disabled={busy}
                onClick={() => {
                  generation.current++
                  setError('')
                  setView(null)
                  setItems(null)
                  setEditing(false)
                  setReload((n) => n + 1)
                }}
              >
                Refresh
              </button>
            )}
          </div>
        )}
        {!session && !login && !restoring && !logoutRetry && (
          <section>
            <p className="eyebrow">A little clarity for your world</p>
            <h1 tabIndex={-1}>
              Understand a question.
              <br />
              Follow what matters.
            </h1>
            <p>Start with what you want to know, in your own words.</p>
            <div className="actions">
              <button
                disabled={busy}
                onClick={() => {
                  navigate('/new')
                  setLogin(true)
                }}
              >
                Ask my own question
              </button>
              <a href="#how">See how PIB works</a>
            </div>
            <div className="collage">
              {ideas.map(([topic, title, mode]) => (
                <article key={topic}>
                  <small>{topic}</small>
                  <h2>{title}</h2>
                  <p>{mode}</p>
                </article>
              ))}
            </div>
            <aside id="how">
              <h2>From a question to a saved request</h2>
              <p>
                Sign in, describe your need, and answer any questions PIB asks.
                Review what PIB understood before deciding what comes next.
              </p>
              <p>
                These cards are ideas, not prepared answers. Saving does not
                start research or monitoring. Research can be requested after
                saving when authorized; publication depends on evidence and
                review.
              </p>
            </aside>
          </section>
        )}
        {!session && login && !restoring && !logoutRetry && (
          <section>
            <h1 tabIndex={-1}>{requested ? 'Check your email' : 'Sign in'}</h1>
            <p>Use your authorized Platform DEV IAM account.</p>
            <p className="note">
              This browser stays signed in for up to 30 days from sign-in, unless
              you sign out or access is revoked. Saved links reopen with current permissions.
            </p>
            <form onSubmit={(e) => void signIn(e)}>
              <label htmlFor="email">Email</label>
              <input
                id="email"
                type="email"
                autoComplete="email"
                required
                disabled={busy || requested}
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
              {requested && (
                <>
                  <p>If your account can sign in, a code will be sent.</p>
                  <label htmlFor="otp">Email code</label>
                  <input
                    id="otp"
                    inputMode="numeric"
                    autoComplete="one-time-code"
                    pattern="[0-9]{6}"
                    maxLength={6}
                    required
                    disabled={busy}
                    value={otp}
                    onChange={(e) => setOtp(e.target.value)}
                  />
                </>
              )}
              <button disabled={busy}>
                {busy
                  ? 'Please wait…'
                  : requested
                    ? 'Verify code'
                    : 'Send code'}
              </button>
            </form>
            {requested && (
              <button
                disabled={busy}
                onClick={() => {
                  otpVerified.current = false
                  setRequested(false)
                  setOtp('')
                  setError('')
                }}
              >
                Use another email or request a new code
              </button>
            )}
            <button
              disabled={busy}
              onClick={() => {
                otpVerified.current = false
                setLogin(false)
                setRequested(false)
                setOtp('')
                setError('')
              }}
            >
              Back
            </button>
          </section>
        )}
        {session && path === '/' && (
          <section>
            <p className="eyebrow">Your questions, kept together</p>
            <h1 tabIndex={-1}>Home</h1>
            <p>What would you like to understand?</p>
            <a className="primary" href="/new" onClick={(e) => link(e, '/new')}>
              Ask a question
            </a>
            <h2>Saved requests</h2>
            {!items ? (
              !error && <p role="status">Loading your requests…</p>
            ) : !items.length ? (
              <p>No saved requests yet. Start with a question of your own.</p>
            ) : (
              <ul>
                {items.map((item) => (
                  <li key={item.id}>
                    <a
                      href={resourcePath(item.id)}
                      onClick={(e) => link(e, resourcePath(item.id))}
                    >
                      <strong>
                        {item.title ||
                          (item.state === 'working'
                            ? 'Working on your request'
                            : item.state === 'needs_input'
                              ? 'Needs your input'
                              : item.state === 'error'
                                ? 'Request could not be saved'
                                : 'Saved request')}
                      </strong>
                      {item.summary && <p>{item.summary}</p>}
                      {item.message && <p>{item.message}</p>}
                      <small>
                        {item.state === 'saved'
                          ? 'Saved request'
                          : item.state.replace('_', ' ')}
                      </small>
                    </a>
                  </li>
                ))}
              </ul>
            )}
          </section>
        )}
        {session && uncertain && (
          <aside role="status">
            <h2>Check your saved requests before creating another</h2>
            <p>
              The last creation may have reached PIB. It will not be sent again
              automatically. Open Home and resume the exact request if it
              appears. The original wording stays in this tab until sign-out or
              refresh.
            </p>
            <a href="/" onClick={(e) => link(e, '/')}>
              Check saved requests
            </a>
            <button
              disabled={busy || items === null || path !== '/'}
              onClick={() => {
                markPending(false)
                setUncertain(false)
                navigate('/new')
              }}
            >
              I checked my requests; create a separate request
            </button>
          </aside>
        )}
        {session && path === '/new' && (
          <section>
            <h1 tabIndex={-1}>What would you like to know?</h1>
            <form onSubmit={(e) => void create(e)}>
              <label htmlFor="draft">Your information need</label>
              <textarea
                id="draft"
                maxLength={8000}
                required
                disabled={busy || uncertain}
                value={draft}
                onChange={(e) => setDraft(e.target.value)}
              />
              <button disabled={busy || uncertain || !draft.trim()}>
                {busy ? 'Saving request…' : 'Save my request'}
              </button>
            </form>
            <p className="note">
              PIB may ask a clarifying question. Saving captures your need; it
              does not start research or monitoring.
            </p>
          </section>
        )}
        {session && id && !view && !error && (
          <p role="status">Loading your request…</p>
        )}
        {session && id && !briefId && view?.state === 'working' && (
          <section role="status">
            <h1 tabIndex={-1}>Working on your request</h1>
            <p>
              You can return Home and reopen this same request. It will update
              when ready.
            </p>
          </section>
        )}
        {session &&
          id &&
          !briefId &&
          view?.state === 'needs_input' &&
          view.question && (
            <Clarification
              key={view.question.id}
              question={view.question}
              busy={busy}
              answer={(value) => void answer(value)}
            />
          )}
        {session && id && !briefId && view?.state === 'saved' && (
          <section>
            <p className="eyebrow">Saved request</p>
            <h1 tabIndex={-1}>What PIB understood</h1>
            <article className="review">
              <h2>{view.title}</h2>
              <p>{view.description}</p>
              <dl>
                {view.details?.map((detail) => (
                  <div key={detail.key}>
                    <dt>{detail.label}</dt>
                    <dd>{detail.value}</dd>
                  </div>
                ))}
              </dl>
              {view.frequency_label &&
                !view.details?.some((d) => d.key === 'cadence') && (
                  <p>How often: {view.frequency_label}</p>
                )}
              {!!view.unresolved_information?.length && (
                <>
                  <h2>Still unspecified</h2>
                  <ul>
                    {view.unresolved_information.map((text, i) => (
                      <li key={i}>{text}</li>
                    ))}
                  </ul>
                </>
              )}
            </article>
            <p>
              Your need is captured. This does not mean research or monitoring
              is active. Start research deliberately when it is available below.
            </p>
            <a href="/" onClick={(e) => link(e, '/')}>
              Back to Home
            </a>
            <Research
              key={`${id}-${view.etag}`}
              id={id}
              etag={view.etag}
              onDenied={handleError}
              refreshItem={() => {
                setView(null)
                setReload((n) => n + 1)
              }}
            />
            <Briefs
              id={id}
              onDenied={handleError}
              navigate={navigate}
            />
          </section>
        )}
        {session && id && !briefId && !editing && view && view.state !== 'saved' && <FormationDraft value={view} />}
        {session && id && editing && <section><h1 tabIndex={-1}>Edit retained request</h1>
          <form onSubmit={event => void saveChange(event)}>
            <label htmlFor="retained-change">Describe your request in your own words</label>
            <textarea id="retained-change" rows={5} maxLength={8000} required disabled={busy} value={change} onChange={event => setChange(event.target.value)} />
            <p>Saving admits a new attempt linked to the retained request.</p>
            {!view?.etag && <p role="status">Refresh to check the latest request before saving again.</p>}
            <button disabled={busy || !change.trim() || !view?.etag}>{busy ? 'Saving...' : 'Save changes'}</button>
          </form><button disabled={busy} onClick={clearEdit}>Cancel edit</button>
        </section>}
        {session && id && !briefId && !editing && view?.state === 'error' && (
          <section>
            <h1 tabIndex={-1}>This request could not be saved</h1>
            <p>Research cannot start until this request is saved.</p>
            <button disabled={busy} onClick={() => { generation.current++; setView(null); setReload(n => n + 1) }}>Refresh request</button>
            {canRecover(view, 'edit_request') && <button disabled={busy || !view.etag} onClick={openEdit}>Edit retained request</button>}
            {canRecover(view, 'reauthenticate') && <button disabled={busy} onClick={() => void signOut()}>Sign in again</button>}
          </section>
        )}
        {session && id && briefId && !error && (
          <Brief
            key={`${id}-${briefId}`}
            id={id}
            briefId={briefId}
            onDenied={handleError}
            navigate={navigate}
          />
        )}
        {session && path !== '/' && path !== '/new' && !id && (
          <section>
            <h1 tabIndex={-1}>Page unavailable</h1>
            <a href="/" onClick={(e) => link(e, '/')}>
              Return Home
            </a>
          </section>
        )}
      </main>
      <footer>PIB · Local DEV preview</footer>
    </div>
  )
}
