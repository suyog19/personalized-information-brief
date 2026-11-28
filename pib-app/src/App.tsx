import { lazy, Suspense, useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { ApiError, createApi } from './api'
import { Login } from './auth'
import { useBrowserSession } from './browser-session'
import { academicDemo, browserSession, localAuth, simulatedProviders } from './config'
import type { ProviderNavigationState } from './admin/ProviderAdmin'
import type { Session } from './types'
import { AuthContext, routeHref, useRoute } from './hooks'
import type { Auth } from './hooks'
import { Home } from './pages/Home'
import { RequestDetail } from './pages/RequestDetail'
import { EvidencePage } from './pages/Evidence'
import { KnowledgePage } from './pages/Knowledge'
import { KnowledgeProvider } from './knowledge'
import { LibraryHome } from './library/LibraryHome'
import { LibraryAnswer } from './library/LibraryAnswer'
import { LibraryDocument } from './library/LibraryDocument'
import { Watching } from './library/Watching'
import { ErrorBox, Loading } from './components/ui'

const Administration = browserSession ? null : lazy(() => import('./admin/Administration'))

export function App() {
  const navigation = useRef<ProviderNavigationState>('clean')
  const onNavigationState = useCallback((state: ProviderNavigationState) => { navigation.current = state }, [])
  const canLeave = useCallback(() => {
    if (navigation.current === 'saving') {
      window.alert('Administration changes are still saving. Please wait.')
      return false
    }
    return navigation.current !== 'dirty' || window.confirm('Discard unsaved administration changes and leave?')
  }, [])
  const { route, go } = useRoute(canLeave)
  useEffect(() => {
    const confirm = (event: BeforeUnloadEvent) => {
      if (navigation.current === 'clean') return
      event.preventDefault()
      event.returnValue = ''
    }
    addEventListener('beforeunload', confirm)
    return () => removeEventListener('beforeunload', confirm)
  }, [])
  const [sessionRevision, setSessionRevision] = useState(0)
  const [session, setSession] = useState<Session | null>(null)
  const activeSession = useRef<Session | null>(null)
  const [notice, setNotice] = useState('')
  const [capabilityResult, setCapabilityResult] = useState<{ session: Session; value: Auth['capabilities'] } | null>(null)
  const caps = capabilityResult?.session === session ? capabilityResult?.value ?? null : null
  const [capabilityRevision, setCapabilityRevision] = useState(0)
  const refreshCapabilities = useCallback(() => setCapabilityRevision(n => n + 1), [])
  const install = useCallback((next: Session | null) => {
    activeSession.current = next
    navigation.current = 'clean'
    setSession(next)
    setSessionRevision(n => n + 1)
    setCapabilityResult(null)
    setNotice('')
  }, [])
  const browser = useBrowserSession(session, install)
  const api = useMemo(() => (session ? createApi(session.accessToken) : null), [session])
  const expire = useCallback(() => {
    if (activeSession.current !== session) return
    install(null)
    setNotice('Please sign in to continue.')
  }, [session, install])

  useEffect(() => {
    if (!api || !session) return
    const controller = new AbortController()
    const fallback = {
      workbench: false, admin: false, trace: false, library: false, judge: false,
      issue: 'Provider readiness unavailable.',
    }
    api.capabilities(controller.signal).then(result => {
      if (controller.signal.aborted) return
      setCapabilityResult({ session, value: {
        workbench: result.research_workbench === true,
        admin: !browserSession && session.user.roles.includes('ADMIN') && result.provider_administration === true,
        trace: result.llm_execution_trace === true,
        library: result.library === true,
        judge: result.brief_judge === true,
        issue: result.execution_issue || (simulatedProviders ? 'AI execution is unavailable with simulated providers.' : ''),
      } })
    }).catch(cause => {
      if (controller.signal.aborted) return
      if (cause instanceof ApiError && cause.status === 401) expire()
      else setCapabilityResult({ session, value: fallback })
    })
    return () => controller.abort()
  }, [api, session, expire, capabilityRevision])

  // A refresh or tab close discards the in-memory bearer without telling the server. Revoke it on pagehide
  // (keepalive lets the request outlive the page) so an orphaned token cannot linger for its full lifetime.
  useEffect(() => {
    if (browserSession || !session) return
    const token = session.accessToken
    const revoke = () => { void fetch('/auth/logout', { method: 'POST', keepalive: true, cache: 'no-store', credentials: 'omit',
      headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' }, body: '{}' }).catch(() => undefined) }
    addEventListener('pagehide', revoke)
    return () => removeEventListener('pagehide', revoke)
  }, [session])

  async function signOut() {
    if (!canLeave()) return
    install(null)
    go('/')
    if (browserSession) await browser.logout()
    else try { await api?.logout() } catch { /* the local session was already cleared */ }
  }

  const inAdmin = route.path === '/admin' || route.path.startsWith('/admin/')
  const detail = /^\/(?:r|following)\/(trk_[a-f0-9]{32})(?:\/briefs\/(brf_[a-f0-9]{32})|\/research)?$/.exec(route.path)
  const linkedBrief = route.query.get('brief')
  const briefParam = detail?.[2] || (linkedBrief && /^brf_[a-f0-9]{32}$/.test(linkedBrief) ? linkedBrief : '')
  const showLogin = !session && !browser.loading && !browser.blocked
  const hasUserRole = session?.user.roles.includes('USER') === true
  const libraryAnswer = /^\/documents\/answers\/(ans_[a-f0-9]{32})$/.exec(route.path)
  const libraryDocument = /^\/documents\/(doc_[a-f0-9]{32})$/.exec(route.path)
  const inLibrary = route.path === '/documents' || route.path.startsWith('/documents/')
  const auth: Auth | null = session && api && caps ? { api, session, expire, refreshCapabilities, capabilities: caps } : null
  const link = (path: string, label: string) => <a className="btn quiet" href={routeHref(path)} aria-current={route.path === path || (path === '/documents' && inLibrary) ? 'page' : undefined} onClick={e => {
    if (e.button || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return
    e.preventDefault()
    go(path)
  }}>{label}</a>
  const tab = (['brief', 'analysis', 'sources', 'quality', 'settings'] as const).find(t => t === route.query.get('tab')) ?? 'brief'

  return <div className="shell">
    {academicDemo && <div className="banner" role="note">Email ownership is unverified. This sign-in grants administrator access. Use throwaway data only.</div>}
    {localAuth && !academicDemo && <div className="banner" role="note">Local development only: simulated Admin/User identity.</div>}
    <header className="topbar"><a className="brand" href={routeHref('/')} onClick={e => { e.preventDefault(); go('/') }}>{showLogin ? 'Personalized Information Brief' : 'PIB'}</a>
      {session && <nav aria-label="Main">
        {hasUserRole && link('/', 'My requests')}
        {hasUserRole && caps?.library && link('/documents', 'My documents')}
        {hasUserRole && !browserSession && link('/knowledge', 'My knowledge')}
        {hasUserRole && link('/evidence', 'Evaluation evidence')}
        {caps?.admin && link('/admin', 'Administration')}
      </nav>}
      {session && <><small>{session.user.emailId}</small><button className="quiet" onClick={() => void signOut()}>Sign out</button></>}</header>
    <main className="main" key={sessionRevision}>
      {browser.error && <ErrorBox message={browser.error} />}
      {browser.blocked ? <button onClick={() => void browser.logout()}>Retry sign-out</button>
        : browser.loading && <Loading what="your session" />}
      {showLogin && <Login onSession={install} notice={notice} verifyBrowser={browser.verify} />}
      {session && !auth && <Loading what="your access" />}
      {auth && <AuthContext.Provider value={auth}>
        {(inAdmin || !hasUserRole) ? (Administration && caps?.admin ?
          <Suspense fallback={<Loading what="administration" />}>
            <Administration path={inAdmin ? route.path : '/admin/providers'} search={route.query.size ? '?' + route.query : ''}
              go={go} onNavigationState={onNavigationState} />
          </Suspense> : <ErrorBox message="Administration is available only to administrators with access." />)
        : <KnowledgeProvider visible={!browserSession && (route.path === '/' || route.path === '/knowledge')}>
          {inLibrary && auth.capabilities.library ? (libraryAnswer ? <LibraryAnswer key={libraryAnswer[1]} id={libraryAnswer[1]} go={go} />
            : libraryDocument ? <LibraryDocument key={libraryDocument[1]} id={libraryDocument[1]} go={go} />
            : route.path === '/documents/watching' ? <Watching go={go} /> : <LibraryHome go={go} />) :
          route.path === '/knowledge' && !browserSession ? <KnowledgePage /> : route.path === '/evidence' ? <EvidencePage /> : detail ?
            <RequestDetail key={detail[1]} id={detail[1]} tab={briefParam ? 'brief' : route.path.endsWith('/research') ? 'analysis' : tab} briefParam={briefParam}
              runParam={route.query.get('run') ?? route.query.get('run_id') ?? ''} go={go} onSignOut={() => void signOut()} /> : <Home go={go} />}
        </KnowledgeProvider>}
      </AuthContext.Provider>}
    </main>
  </div>
}
