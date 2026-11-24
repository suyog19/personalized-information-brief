import { useCallback, useEffect, useRef } from 'react'
import { ProviderAdmin } from './ProviderAdmin'
import type { ProviderNavigationState } from './ProviderAdmin'
import { CapabilityAdmin } from './CapabilityAdmin'
import { TraceSettingsAdmin } from './TraceSettingsAdmin'
import { ExecutionTraceAdmin } from './ExecutionTraceAdmin'
import { OverallAnalysisAdmin } from './OverallAnalysisAdmin'

export function Admin({ token, traceAllowed, path, navigate, onBack, onExpired, onNavigationState, backLabel = '‹ Back to following' }: {
  token: string; traceAllowed: boolean; path: string; navigate: (url: string, replace?: boolean) => void;
  onBack: () => void; onExpired: () => void; onNavigationState: (state: ProviderNavigationState) => void;
  backLabel?: string;
}) {
  const pathname = new URL(path, 'http://local').pathname
  const content = useRef<HTMLDivElement>(null)
  const callback = useRef(onNavigationState); callback.current = onNavigationState
  const navigationState = useCallback((state: ProviderNavigationState) => callback.current(state), [])
  const pages = [
    ...(traceAllowed ? [
      { group: 'Monitoring', title: 'LLM Execution Explorer', path: '/admin/executions' },
      { group: 'Monitoring', title: 'Overall Analysis & Benchmarks', path: '/admin/analysis' },
    ] : []),
    { group: 'Configuration', title: 'LLM Providers', path: '/admin/providers' },
    { group: 'Configuration', title: 'Capabilities', path: '/admin/capabilities' },
    ...(traceAllowed ? [{ group: 'Configuration', title: 'Trace Settings', path: '/admin/trace-settings' }] : []),
  ]
  const page = pages.find(p => p.path === pathname)
  useEffect(() => { content.current?.querySelector<HTMLElement>('h1')?.focus() }, [pathname])
  return <div className="admin-layout">
    <a className="skip-admin" href="#admin-content">Skip to administration content</a>
    <aside className="admin-sidebar"><p className="eyebrow">Administration</p><p className="admin-caption">PIB · DEV</p>
      <nav aria-label="Administration">{['Monitoring', 'Configuration'].map(group => <div className="admin-nav-group" key={group}>
        {pages.some(p => p.group === group) && <h2>{group}</h2>}
        {pages.filter(p => p.group === group).map(item => <a href={item.path} key={item.path} aria-current={pathname === item.path ? 'page' : undefined}
          onClick={e => { if (!e.metaKey && !e.ctrlKey && !e.shiftKey && e.button === 0) { e.preventDefault(); if (path !== item.path) navigate(item.path) } }}>{item.title}</a>)}
      </div>)}</nav>
      <button className="quiet" onClick={onBack}>{backLabel}</button>
    </aside>
    <div className="admin-content" id="admin-content" ref={content} tabIndex={-1}>
      {pathname !== '/admin/executions' && pathname !== '/admin/analysis' && <><nav className="breadcrumbs" aria-label="Admin breadcrumbs">Administration / {page?.group ?? 'Unavailable'} / {page?.title ?? 'Page unavailable'}</nav>
        {pathname !== '/admin/providers' && <h1 tabIndex={-1}>{page?.title ?? 'Page unavailable'}</h1>}</>}
      {!page ? <p role="alert">This administration page is unavailable or not authorized. Choose an available screen.</p> :
        pathname === '/admin/providers' ? <ProviderAdmin token={token} onBack={onBack} onExpired={onExpired} onNavigationState={navigationState} /> :
        pathname === '/admin/capabilities' ? <CapabilityAdmin token={token} onExpired={onExpired} onNavigationState={navigationState} /> :
        pathname === '/admin/trace-settings' ? <TraceSettingsAdmin token={token} onExpired={onExpired} onNavigationState={navigationState} /> :
        pathname === '/admin/analysis' ? <OverallAnalysisAdmin token={token} onExpired={onExpired} navigate={navigate} /> :
        <ExecutionTraceAdmin token={token} onExpired={onExpired} location={path} navigate={navigate} />}
    </div>
  </div>
}
