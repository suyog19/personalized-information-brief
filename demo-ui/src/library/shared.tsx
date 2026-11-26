import { useCallback, useEffect, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { routeHref, useAuth } from '../hooks'
import { LibraryError, libraryMessage } from './api'
import type { Assumption, CompareCadence, LibraryAnswer, StatementKind } from './api'
import type { Tone } from '../components/ui'

// Shared pieces of the Ask My Knowledge screens. The bearer stays in React memory (useAuth).

export function useToken(): string { return useAuth().session.accessToken }

/** Runs one user action: clears old messages, ends the session on 401, and keeps the server's safe message. */
export function useAction() {
  const { expire } = useAuth()
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [busy, setBusy] = useState(false)
  const live = useRef(true)
  const run = useCallback(async <T,>(work: () => Promise<T>, done?: string): Promise<T | undefined> => {
    setError(''); setNotice(''); setBusy(true)
    try {
      const value = await work()
      if (done) setNotice(done)
      return value
    } catch (cause) {
      if (cause instanceof LibraryError && cause.status === 401) expire()
      else setError(libraryMessage(cause))
      return undefined
    } finally { if (live.current) setBusy(false) }
  }, [expire])
  return { error, notice, busy, run, setError, setNotice }
}

/**
 * Loads one Library view and keeps showing it while it refreshes (uploads poll every few seconds).
 * A failure clears it, as useLoad does, and a 401 ends the session.
 */
export function useLibraryLoad<T>(load: (signal: AbortSignal) => Promise<T>, deps: unknown[], pollMs?: (value: T) => number | false) {
  const { expire } = useAuth()
  const [data, setData] = useState<T | null>(null)
  const [error, setError] = useState('')
  const [tick, setTick] = useState(0)
  const fn = useRef(load); fn.current = load
  const poll = useRef(pollMs); poll.current = pollMs
  useEffect(() => {
    const controller = new AbortController()
    let timer: ReturnType<typeof setTimeout> | undefined
    fn.current(controller.signal).then(value => {
      if (controller.signal.aborted) return
      setData(value); setError('')
      const delay = poll.current?.(value)
      if (delay) timer = setTimeout(() => setTick(n => n + 1), delay)
    }).catch(cause => {
      if (controller.signal.aborted || (cause instanceof DOMException && cause.name === 'AbortError')) return
      if (cause instanceof LibraryError && cause.status === 401) { expire(); return }
      setData(null); setError(libraryMessage(cause, 'This could not be loaded. Try again.'))
    })
    return () => { controller.abort(); if (timer) clearTimeout(timer) }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, tick])
  return { data, error, loading: !data && !error, reload: useCallback(() => setTick(n => n + 1), []), setData }
}

export function Messages({ error, notice }: { error: string; notice: string }) {
  return <>
    {error && <div className="callout bad" role="alert"><p style={{ margin: 0 }}>{error}</p></div>}
    {notice && <p role="status" className="lib-notice">{notice}</p>}
  </>
}

export const kindText: Record<StatementKind, string> = { ASSUMPTION: 'Assumption', CLAIM: 'Claim', NUMBER: 'Number' }

/** One plain status per watched statement, from its recorded state and latest comparison only. */
export function watchStatus(a: Assumption): { tone: Tone; label: string; detail: string } {
  if (a.ended) return { tone: 'neutral', label: 'Ended', detail: 'No longer compared' }
  if (a.paused) return { tone: 'neutral', label: 'Paused', detail: 'New briefs are not compared' }
  const check = a.latest_check
  if (!check) return { tone: 'neutral', label: 'No news yet', detail: a.checks ? 'No related brief yet' : 'Waiting for the first brief' }
  if (check.challenged) return { tone: 'caution', label: 'Review', detail: check.verdict === 'CONTRADICTS' ? 'A brief contradicts it' : 'A brief may change it' }
  if (check.verdict === 'SUPPORTS') return { tone: 'ok', label: 'Holds', detail: 'The latest related brief supports it' }
  if (check.verdict === 'FAILED') return { tone: 'neutral', label: 'Not checked', detail: 'The last comparison did not finish' }
  if (check.verdict === 'UNCLEAR') return { tone: 'neutral', label: 'Unclear', detail: 'The latest brief was not clear about it' }
  return { tone: 'neutral', label: 'No news yet', detail: 'No related brief yet' }
}

export const compareText: Record<CompareCadence, string> = {
  IMMEDIATE: 'As soon as a new brief arrives', DAILY: 'Once a day, newest brief only', WEEKLY: 'Once a week, newest brief only',
}

export function answerCost(answer: LibraryAnswer): string {
  if (answer.cost.status === 'NONE') return 'no AI cost'
  if (answer.cost.usd === null) return 'cost unknown'
  return answer.cost.status === 'UNKNOWN' ? `at least $${answer.cost.usd.toFixed(3)}` : `about $${answer.cost.usd.toFixed(3)}`
}

export const day = (iso: string) => new Date(iso).toLocaleDateString(undefined, { day: 'numeric', month: 'short' })

const svg = { width: 18, height: 18, viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor', strokeWidth: 2, strokeLinecap: 'round' as const, strokeLinejoin: 'round' as const, 'aria-hidden': true }
export const Icon = {
  upload: () => <svg {...svg}><path d="M12 16V4" /><path d="m6 10 6-6 6 6" /><path d="M4 20h16" /></svg>,
  doc: () => <svg {...svg} width={26} height={26} strokeWidth={1.6}><path d="M14 3H6a1 1 0 0 0-1 1v16a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V8z" /><path d="M14 3v5h5" /></svg>,
  eye: () => <svg {...svg} width={15} height={15}><path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z" /><circle cx="12" cy="12" r="3" /></svg>,
  plus: () => <svg {...svg} width={16} height={16}><path d="M12 5v14M5 12h14" /></svg>,
  close: () => <svg {...svg} width={16} height={16}><path d="M6 6l12 12M18 6 6 18" /></svg>,
  lock: () => <svg {...svg} width={16} height={16}><rect x="4" y="10" width="16" height="11" rx="2" /><path d="M8 10V7a4 4 0 0 1 8 0v3" /></svg>,
}

export function BackLink({ go, to = '/documents', children = '← My documents' }: { go: (url: string) => void; to?: string; children?: ReactNode }) {
  return <a className="lib-back" href={routeHref(to)} onClick={e => { e.preventDefault(); go(to) }}>{children}</a>
}
