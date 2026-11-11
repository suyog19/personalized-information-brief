import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { Admin } from './Admin'
import { ApiError, request } from './api'
import type { Session, User } from './api'

// Independent admin entry: no consumer screens, router or consumer stylesheet.
export function AdminApp() {
  const [session, setSession] = useState<Session | null>(null)
  const [login, setLogin] = useState(false),
    [email, setEmail] = useState(''),
    [otp, setOtp] = useState('')
  const [requested, setRequested] = useState(false),
    [busy, setBusy] = useState(false),
    [error, setError] = useState('')
  const [allowed, setAllowed] = useState(false),
    [traceAllowed, setTraceAllowed] = useState(false)
  const [path, setPath] = useState(location.pathname + location.search)
  const verified = useRef<Session | null>(null)
  const navigation = useRef<'clean' | 'dirty' | 'saving'>('clean')
  const currentUrl = useRef(path),
    index = useRef(
      typeof history.state?.pibIndex === 'number' ? history.state.pibIndex : 0
    )
  const restoring = useRef(false),
    locked = useRef(false)
  const localLogin = import.meta.env.VITE_PIB_LOCAL_AUTH === '1'
  function canLeave() {
    if (navigation.current === 'saving') {
      window.alert('Administration changes are still saving. Please wait.')
      return false
    }
    return (
      navigation.current !== 'dirty' ||
      window.confirm('Discard unsaved administration changes and leave?')
    )
  }
  function navigate(url: string, replace = false) {
    if (!canLeave()) return
    if (replace) history.replaceState({ pibIndex: index.current }, '', url)
    else {
      index.current++
      history.pushState({ pibIndex: index.current }, '', url)
    }
    currentUrl.current = url
    setPath(url)
  }
  function expired() {
    verified.current = null
    setSession(null)
    setAllowed(false)
    setTraceAllowed(false)
    setRequested(false)
    setOtp('')
    setLogin(true)
    navigation.current = 'clean'
    setError('Please sign in to continue.')
  }
  useEffect(() => {
    const legacy = new URLSearchParams(location.search)
    let url = location.pathname + location.search
    if (
      location.pathname === '/admin/providers' &&
      (legacy.has('trace_run') ||
        legacy.has('trace_tracking') ||
        location.hash === '#llm-traces')
    ) {
      const params = new URLSearchParams()
      if (legacy.get('trace_tracking'))
        params.set('need', legacy.get('trace_tracking')!)
      if (legacy.get('trace_run')) params.set('run', legacy.get('trace_run')!)
      url = `/admin/executions${params.size ? `?${params}` : ''}`
    } else if (location.pathname === '/') url = '/admin/providers'
    history.replaceState({ pibIndex: index.current }, '', url)
    currentUrl.current = url
    setPath(url)
    function back() {
      if (restoring.current) {
        restoring.current = false
        return
      }
      const nextIndex = history.state?.pibIndex
      if (!canLeave()) {
        if (typeof nextIndex === 'number' && nextIndex !== index.current) {
          restoring.current = true
          history.go(index.current - nextIndex)
        } else
          history.pushState({ pibIndex: index.current }, '', currentUrl.current)
        return
      }
      if (typeof nextIndex === 'number') index.current = nextIndex
      currentUrl.current = location.pathname + location.search
      setPath(currentUrl.current)
    }
    addEventListener('popstate', back)
    return () => removeEventListener('popstate', back)
  }, [])
  useEffect(() => {
    setAllowed(false)
    setTraceAllowed(false)
    if (!session) return
    const controller = new AbortController()
    void request<{
      provider_administration?: boolean
      llm_execution_trace?: boolean
    }>(
      '/api/v1/capabilities',
      session.accessToken,
      undefined,
      controller.signal
    )
      .then((value) => {
        if (!controller.signal.aborted) {
          setAllowed(value.provider_administration === true)
          setTraceAllowed(value.llm_execution_trace === true)
        }
      })
      .catch((cause) => {
        if (!controller.signal.aborted) {
          if (cause instanceof ApiError && [401, 403].includes(cause.status))
            expired()
          else
            setError('Administration is unavailable. Sign in again to retry.')
        }
      })
    return () => controller.abort()
  }, [session])
  async function signIn(event: FormEvent) {
    event.preventDefault()
    if (locked.current) return
    locked.current = true
    setBusy(true)
    setError('')
    try {
      if (!requested) {
        await request('/auth/otp/request', undefined, { emailId: email })
        setRequested(true)
      } else {
        const next =
          verified.current ||
          (await request<Session>('/auth/otp/verify', undefined, {
            emailId: email,
            otp
          }))
        verified.current = next
        const me = await request<{ user: User }>('/me', next.accessToken)
        if (me.user.status !== 'ACTIVE' || !me.user.roles.includes('USER'))
          throw new ApiError(403)
        setSession({ accessToken: next.accessToken, user: me.user })
        verified.current = null
        setOtp('')
        setLogin(false)
      }
    } catch (cause) {
      if (cause instanceof ApiError && [401, 403].includes(cause.status)) {
        verified.current = null
        setRequested(false)
        setOtp('')
      }
      setError(
        cause instanceof ApiError && cause.status === 429
          ? 'Please wait a moment before trying again.'
          : 'Sign-in could not be completed. Check your account or code and try again.'
      )
    } finally {
      locked.current = false
      setBusy(false)
    }
  }
  async function selectLocalPersona() {
    if (locked.current) return
    locked.current = true
    setBusy(true)
    setError('')
    try {
      const next = await request<{ accessToken: string }>(
        '/auth/local/login',
        undefined,
        { persona: 'admin' }
      )
      const me = await request<{ user: User }>('/me', next.accessToken)
      if (me.user.status !== 'ACTIVE' || !me.user.roles.includes('USER'))
        throw new ApiError(403)
      setSession({ accessToken: next.accessToken, user: me.user })
    } catch {
      setError('Local login unavailable. Check the selected development mode.')
    } finally {
      locked.current = false
      setBusy(false)
    }
  }
  async function signOut() {
    if (!session || locked.current || !canLeave()) return
    locked.current = true
    setBusy(true)
    setError('')
    try {
      await request('/auth/logout', session.accessToken, {})
      navigation.current = 'clean'
      setSession(null)
      setAllowed(false)
      setTraceAllowed(false)
      verified.current = null
      setRequested(false)
      setEmail('')
      setOtp('')
      setLogin(false)
    } catch (cause) {
      if (cause instanceof ApiError && [401, 403].includes(cause.status))
        expired()
      else setError('Sign-out could not be confirmed. Please try again.')
    } finally {
      locked.current = false
      setBusy(false)
    }
  }
  return (
    <div className="shell admin-shell">
      <header>
        <a
          className="brand"
          href="/admin/providers"
          onClick={(e) => {
            e.preventDefault()
            navigate('/admin/providers')
          }}
        >
          PIB Administration
        </a>
        {session && (
          <button
            className="quiet"
            disabled={busy}
            onClick={() => void signOut()}
          >
            Sign out
          </button>
        )}
      </header>
      <main>
        {error && <p role="alert">{error}</p>}
        {!session && !login && (
          <section>
            <h1>PIB Administration</h1>
            <button disabled={busy} onClick={() => setLogin(true)}>
              Sign in
            </button>
          </section>
        )}
        {!session && login && localLogin && (
          <section>
            <h1>Local development sign in</h1>
            <p>Simulated identity for isolated development only.</p>
            <button disabled={busy} onClick={() => void selectLocalPersona()}>
              Local Admin
            </button>
          </section>
        )}
        {!session && login && !localLogin && (
          <section>
            <h1>{requested ? 'Check your email' : 'Sign in'}</h1>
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
            <button
              disabled={busy}
              onClick={() => {
                verified.current = null
                setRequested(false)
                setOtp('')
                setError('')
              }}
            >
              Use another email or request a new code
            </button>
          </section>
        )}
        {session && !allowed && (
          <p role="status">Provider administration is unavailable.</p>
        )}
        {session && allowed && (
          <Admin
            token={session.accessToken}
            traceAllowed={traceAllowed}
            path={path}
            navigate={navigate}
            onBack={() => navigate('/admin/providers')}
            backLabel="Back to administration"
            onExpired={expired}
            onNavigationState={(state) => {
              navigation.current = state
            }}
          />
        )}
      </main>
    </div>
  )
}
