import { lazy, Suspense, useEffect, useRef } from 'react'
import { useAuth, routeHref } from '../hooks'
import { Callout, Loading } from '../components/ui'
import { ProviderAdmin } from './ProviderAdmin'
import type { ProviderNavigationState } from './ProviderAdmin'
import { CapabilityAdmin } from './CapabilityAdmin'
import { TraceSettingsAdmin } from './TraceSettingsAdmin'
import { ExecutionTraceAdmin } from './ExecutionTraceAdmin'
import { OverallAnalysisAdmin } from './OverallAnalysisAdmin'

const DemoAnalysis = lazy(async () => ({ default: (await import('../pages/Admin')).Admin }))

export default function Administration({ path, search, go, onNavigationState }: {
  path: string; search: string; go: (path: string, replace?: boolean) => void
  onNavigationState: (state: ProviderNavigationState) => void
}) {
  const { session, capabilities, expire, refreshCapabilities } = useAuth()
  const content = useRef<HTMLDivElement>(null)
  useEffect(() => {
    const heading = content.current?.querySelector('h1')
    if (heading) {
      heading.tabIndex = -1
      heading.focus()
    }
  }, [path])
  if (!capabilities.admin) return <Callout tone="caution">Administration is unavailable for this account.</Callout>

  const pages = [
    { path: '/admin/providers', label: 'LLM Providers' },
    { path: '/admin/capabilities', label: 'Capabilities' },
    ...(capabilities.trace ? [
      { path: '/admin/executions', label: 'LLM Execution Explorer' },
      { path: '/admin/analysis', label: 'Overall Analysis & Benchmarks' },
      { path: '/admin/trace-settings', label: 'Trace Settings' },
    ] : []),
  ]
  const token = session.accessToken
  const active = path === '/admin' && !capabilities.trace ? '/admin/providers' : path
  const onBack = () => go('/')
  const allowed = (active === '/admin' && capabilities.trace) || pages.some(page => page.path === active)
  // Saving provider/capability settings can change server-derived readiness for the current session.
  const onExpired = () => expire()

  return <section className="pib-administration">
    <nav className="crumbs" aria-label="Breadcrumb">
      <a href={routeHref('/')} onClick={event => { event.preventDefault(); onBack() }}>My requests</a> / <span>Administration</span>
    </nav>
    <nav className="tabs admin-tabs" aria-label="Administration">
      {[...(capabilities.trace ? [{ path: '/admin', label: 'Overall analysis' }] : []), ...pages].map(page =>
        <a key={page.path} href={routeHref(page.path)} aria-current={active === page.path ? 'page' : undefined}
          onClick={event => {
            if (event.button || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return
            event.preventDefault()
            if (active !== page.path || search) go(page.path)
          }}>{page.label}</a>)}
    </nav>
    <div key={active} className="admin-screen" ref={content}>
      {!allowed ? <Callout tone="caution">This administration page is unavailable or not authorized.</Callout> :
        active === '/admin' ? <Suspense fallback={<Loading what="overall analysis" />}><DemoAnalysis /></Suspense> :
        active === '/admin/providers' ? <ProviderAdmin token={token} onBack={onBack} onExpired={onExpired}
          onNavigationState={onNavigationState} onSaved={refreshCapabilities} /> :
        active === '/admin/capabilities' ? <><h1>Capabilities</h1><CapabilityAdmin token={token} onExpired={onExpired}
          onNavigationState={onNavigationState} onSaved={refreshCapabilities} /></> :
        active === '/admin/trace-settings' ? <><h1>Trace Settings</h1><TraceSettingsAdmin token={token} onExpired={onExpired}
          onNavigationState={onNavigationState} /></> :
        active === '/admin/analysis' ? <OverallAnalysisAdmin token={token} onExpired={onExpired} navigate={go} /> :
        <ExecutionTraceAdmin token={token} onExpired={onExpired} location={active + search} navigate={go} />}
    </div>
  </section>
}
