import { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react'
import type { Api } from './api'
import { ApiError } from './api'
import type { Session } from './types'

export type Auth = { api: Api; session: Session; expire: () => void; refreshCapabilities?: () => void; capabilities: { workbench: boolean; admin: boolean; trace: boolean; library: boolean; judge?: boolean; issue: string } }
export const AuthContext = createContext<Auth | null>(null)
export function useAuth(): Auth {
  const value = useContext(AuthContext)
  if (!value) throw new Error('Signed-in view rendered without a session')
  return value
}

// Router: path + query only, in the History API. No content is ever placed in a URL.
export type Route = { path: string; query: URLSearchParams }
const base = import.meta.env.BASE_URL.replace(/\/$/, '')
export const routeHref = (path: string) => base + path
const read = (): Route => ({
  path: location.pathname.slice(base.length) || '/',
  query: new URLSearchParams(location.search),
})
export function useRoute(canLeave: () => boolean) {
  const [route, setRoute] = useState<Route>(read)
  const index = useRef(0)
  const prior = useRef(location.pathname + location.search)
  const restoring = useRef(false)

  useEffect(() => {
    const params = new URLSearchParams(location.search)
    if (read().path === '/admin/providers' &&
        (params.has('trace_run') || params.has('trace_tracking') || location.hash === '#llm-traces')) {
      const query = new URLSearchParams()
      const need = params.get('trace_tracking')
      const run = params.get('trace_run')
      if (need) query.set('need', need)
      if (run) query.set('run', run)
      prior.current = routeHref('/admin/executions' + (query.size ? '?' + query : ''))
    }
    index.current = typeof history.state?.pibIndex === 'number' ? history.state.pibIndex : 0
    history.replaceState({ pibIndex: index.current }, '', prior.current)
    setRoute(read())
    function onBack() {
      if (restoring.current) { restoring.current = false; return }
      const next = history.state?.pibIndex
      if (!canLeave()) {
        if (typeof next === 'number' && next !== index.current) {
          restoring.current = true
          history.go(index.current - next)
        } else history.pushState({ pibIndex: index.current }, '', prior.current)
        return
      }
      if (typeof next === 'number') index.current = next
      prior.current = location.pathname + location.search
      setRoute(read())
    }
    addEventListener('popstate', onBack)
    return () => removeEventListener('popstate', onBack)
  }, [canLeave])

  const go = useCallback((url: string, replace = false) => {
    if (!canLeave()) return
    const href = routeHref(url)
    if (replace) history.replaceState({ pibIndex: index.current }, '', href)
    else history.pushState({ pibIndex: ++index.current }, '', href)
    prior.current = href
    setRoute(read())
  }, [canLeave])
  return { route, go }
}

export function useReducedMotion() {
  const [reduced, setReduced] = useState(() => typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches)
  useEffect(() => {
    if (typeof matchMedia !== 'function') return
    const query = matchMedia('(prefers-reduced-motion: reduce)')
    const on = () => setReduced(query.matches)
    query.addEventListener?.('change', on)
    return () => query.removeEventListener?.('change', on)
  }, [])
  return reduced
}
export function useNarrow() {
  const [narrow, setNarrow] = useState(() => typeof matchMedia === 'function' && matchMedia('(max-width: 767px)').matches)
  useEffect(() => {
    if (typeof matchMedia !== 'function') return
    const query = matchMedia('(max-width: 767px)'); const on = () => setNarrow(query.matches)
    query.addEventListener?.('change', on); return () => query.removeEventListener?.('change', on)
  }, [])
  return narrow
}

export function describeError(cause: unknown): string {
  if (cause instanceof ApiError) {
    if (cause.status === 403) return 'You are not authorized to see this.'
    if (cause.status === 404) return 'This is no longer available.'
    if (cause.status === 409) return 'This changed since you opened it. Refresh and try again.'
  }
  return 'This could not be loaded. Refresh to try again.'
}

// Loads protected data. On ANY failure the previous data is cleared (never left stale), and a 401 ends the session.
export function useLoad<T>(load: ((signal: AbortSignal) => Promise<T>) | null, deps: unknown[], pollWhen?: (value: T) => number | false) {
  const { expire } = useAuth()
  const [state, setState] = useState<{ data: T | null; error: string; loading: boolean }>({ data: null, error: '', loading: !!load })
  const [tick, setTick] = useState(0)
  const poll = useRef(pollWhen); poll.current = pollWhen
  const fn = useRef(load); fn.current = load
  useEffect(() => {
    const run = fn.current
    if (!run) { setState({ data: null, error: '', loading: false }); return }
    const controller = new AbortController(); let timer: ReturnType<typeof setTimeout> | undefined
    // Never show data from a previous scope (owner, run, etag) while the next one loads.
    setState({ data: null, error: '', loading: true })
    const once = () => run(controller.signal).then(value => {
      if (controller.signal.aborted) return
      setState({ data: value, error: '', loading: false })
      const delay = poll.current?.(value)
      if (delay) timer = setTimeout(once, delay)
    }).catch(cause => {
      if (controller.signal.aborted) return
      if (cause instanceof ApiError && cause.status === 401) { expire(); return }
      setState({ data: null, error: describeError(cause), loading: false })
    })
    void once()
    return () => { controller.abort(); if (timer) clearTimeout(timer) }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, tick])
  return { ...state, reload: () => {
    setState({ data: null, error: '', loading: !!fn.current })
    setTick(n => n + 1)
  } }
}
