import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { createApi, demoLogin } from './api'
import type { Session } from './types'
import { AuthContext, routeHref, useRoute } from './hooks'
import type { Auth } from './hooks'
import { Home } from './pages/Home'
import { RequestDetail } from './pages/RequestDetail'
import { Admin } from './pages/Admin'
import { EvidencePage } from './pages/Evidence'
import { KnowledgePage } from './pages/Knowledge'
import { KnowledgeProvider } from './knowledge'
import { LibraryHome } from './library/LibraryHome'
import { LibraryAnswer } from './library/LibraryAnswer'
import { LibraryDocument } from './library/LibraryDocument'
import { Watching } from './library/Watching'
import { ErrorBox, Loading } from './components/ui'

const cloudDemo = import.meta.env.VITE_PIB_ACADEMIC_CLOUD === '1'

function Login({ onSession, notice }: { onSession: (s: Session) => void; notice: string }) {
  const [email, setEmail] = useState(''); const [busy, setBusy] = useState(false); const [error, setError] = useState('')
  async function submit(e: FormEvent) {
    e.preventDefault(); setBusy(true); setError('')
    try { onSession(await demoLogin(email)) } catch { setError(cloudDemo ? 'Sign-in is unavailable. Open the Academic Demo at its HTTPS address and try again.' : 'Sign-in is unavailable. Check that the local Academic Demo is running and that this page is opened on 127.0.0.1.') } finally { setBusy(false) }
  }
  return <section className="narrow">
    <h1 tabIndex={-1}>Academic demo sign in</h1>
    <p>{cloudDemo ? 'Enter an email address. The Academic Demo does not verify email ownership.' : 'Enter any email address. The local Academic Demo does not verify it, and the backend limits this sign-in to localhost.'}</p>
    {notice && <p role="status">{notice}</p>}
    <form onSubmit={e => void submit(e)}><label htmlFor="email">Email</label>
      <input id="email" type="email" autoComplete="email" value={email} required disabled={busy} onChange={e => setEmail(e.target.value)} />
      <p><button disabled={busy}>{busy ? 'Signing in…' : 'Sign in'}</button></p></form>
    {error && <ErrorBox message={error} />}
    <p className="note">Your session lives only in this tab&rsquo;s memory. Refreshing signs you out, and nothing is stored in the browser.</p>
  </section>
}

export function App() {
  const { route, go } = useRoute()
  const [session, setSession] = useState<Session | null>(null)
  const activeSession = useRef<Session | null>(null)
  const [notice, setNotice] = useState('')
  const [caps, setCaps] = useState<Auth['capabilities'] | null>(null)
  // A fresh key per session remounts every protected view, so no data survives a sign-out or owner change.
  const viewKey = useMemo(() => crypto.randomUUID(), [session])
  const api = useMemo(() => (session ? createApi(session.accessToken) : null), [session])
  const expire = useCallback(() => {
    if (activeSession.current !== session) return
    activeSession.current = null
    setSession(null); setCaps(null); setNotice('Please sign in to continue.')
  }, [session])

  useEffect(() => {
    setCaps(null)
    if (!api) return
    const controller = new AbortController()
    api.capabilities(controller.signal).then(c => { if (!controller.signal.aborted) setCaps({ workbench: c.research_workbench === true, admin: c.provider_administration === true, trace: c.llm_execution_trace === true, library: c.library === true, issue: c.execution_issue || '' }) })
      .catch(() => { if (!controller.signal.aborted) setCaps({ workbench: false, admin: false, trace: false, library: false, issue: 'Provider readiness unavailable.' }) })
    return () => controller.abort()
  }, [api])

  // A refresh or tab close discards the in-memory bearer without telling the server. Revoke it on pagehide
  // (keepalive lets the request outlive the page) so an orphaned token cannot linger for its full lifetime.
  useEffect(() => {
    if (!session) return
    const token = session.accessToken
    const revoke = () => { void fetch('/auth/logout', { method: 'POST', keepalive: true, cache: 'no-store', credentials: 'omit',
      headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' }, body: '{}' }).catch(() => undefined) }
    addEventListener('pagehide', revoke)
    return () => removeEventListener('pagehide', revoke)
  }, [session])

  async function signOut() {
    activeSession.current = null
    setSession(null); setCaps(null); setNotice(''); go('/')
    try { await api?.logout() } catch { /* the local session was already cleared */ }
  }

  const detail = /^\/r\/(trk_[a-f0-9]{32})$/.exec(route.path)
  const libraryAnswer = /^\/documents\/answers\/(ans_[a-f0-9]{32})$/.exec(route.path)
  const libraryDocument = /^\/documents\/(doc_[a-f0-9]{32})$/.exec(route.path)
  const inLibrary = route.path === '/documents' || route.path.startsWith('/documents/')
  const auth: Auth | null = session && api && caps ? { api, session, expire, capabilities: caps } : null
  const link = (path: string, label: string) => <a className="btn quiet" href={routeHref(path)} aria-current={route.path === path || (path === '/documents' && inLibrary) ? 'page' : undefined} onClick={e => { e.preventDefault(); go(path) }}>{label}</a>
  const tab = (['brief', 'analysis', 'sources', 'settings'] as const).find(t => t === route.query.get('tab')) ?? 'brief'

  return <div className="shell">
    <div className="banner" role="note">{cloudDemo ? 'Academic cloud demo' : 'Academic localhost demo'} — email ownership is not verified and demo users are administrators. Use throwaway data only.</div>
    <header className="topbar"><a className="brand" href={routeHref('/')} onClick={e => { e.preventDefault(); go('/') }}>PIB Academic Demo</a>
      {session && <nav aria-label="Main">{link('/', 'My requests')}{caps?.library && link('/documents', 'My documents')}{link('/knowledge', 'My knowledge')}{link('/evidence', 'Evaluation evidence')}{caps?.admin && caps.trace && link('/admin', 'Overall analysis')}</nav>}
      {session && <><small>{session.user.emailId}</small><button className="quiet" onClick={() => void signOut()}>Sign out</button></>}</header>
    <main className="main" key={viewKey}>
      {!session && <Login onSession={s => { activeSession.current = s; setNotice(''); setSession(s) }} notice={notice} />}
      {session && !auth && <Loading what="your access" />}
      {auth && <AuthContext.Provider value={auth}>
        <KnowledgeProvider visible={route.path === '/' || route.path === '/knowledge'}>
          {inLibrary && auth.capabilities.library ? (libraryAnswer ? <LibraryAnswer key={libraryAnswer[1]} id={libraryAnswer[1]} go={go} />
            : libraryDocument ? <LibraryDocument key={libraryDocument[1]} id={libraryDocument[1]} go={go} />
            : route.path === '/documents/watching' ? <Watching go={go} /> : <LibraryHome go={go} />) :
          route.path === '/knowledge' ? <KnowledgePage /> : route.path === '/evidence' ? <EvidencePage /> : route.path === '/admin' ? <Admin /> : detail ?
            <RequestDetail key={detail[1]} id={detail[1]} tab={tab} runParam={route.query.get('run') ?? ''} go={go} /> : <Home go={go} />}
        </KnowledgeProvider>
      </AuthContext.Provider>}
    </main>
  </div>
}
