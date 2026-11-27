import { useEffect, useState } from 'react'
import { ApiError, request } from './product-api'
import { routeHref } from '../hooks'

export type MonitoringView = {
  operator_enabled?: boolean; status: string; reason: string; assessment?: string | null; next_cursor?: string | null; next_investigation: string | null
  history: { investigation_id: string; due_at: string; status: string; decision: string; brief_ids: string[] }[]
}
const label = (value: string) => ({ ACTIVE: 'Monitoring', ASSESSING: 'Checking feasibility', PAUSED: 'Paused',
  BLOCKED: 'Monitoring blocked', UNSUPPORTED: 'Not currently supported', EXPIRED: 'Monitoring ended',
  COMPLETED: 'Monitoring completed', SUPERSEDED: 'Need changed', NOT_MONITORED: 'Not monitoring' }[value] || value.toLowerCase().replaceAll('_', ' '))

export function Monitoring({ token, id, etag, onExpired, go }: {
  token: string; id: string; etag?: string; onExpired: () => void; go?: (path: string) => void
}) {
  const [value, setValue] = useState<MonitoringView | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [revision, setRevision] = useState(0)
  useEffect(() => {
    const controller = new AbortController()
    async function load() {
      try {
        const next = await request<MonitoringView>(`/api/v1/tracking/${id}/monitoring`, token, undefined, controller.signal)
        if (typeof next.status !== 'string' || !Array.isArray(next.history)) throw new Error('Invalid monitoring response')
        if (!controller.signal.aborted) {
          setValue(previous => previous ? { ...next,
            history: [...new Map([...next.history, ...previous.history].map(row => [row.investigation_id, row])).values()],
            next_cursor: previous.history.length > next.history.length ? previous.next_cursor : next.next_cursor,
          } : next); setError('')
        }
      } catch (e) {
        if (!controller.signal.aborted) {
          if (e instanceof ApiError && e.status === 401) onExpired()
          else {
            if (e instanceof ApiError && [403, 404].includes(e.status)) setValue(null)
            setError('Monitoring status is unavailable. Please refresh.')
          }
        }
      }
    }
    void load()
    const timer = setInterval(() => void load(), 15000)
    return () => { controller.abort(); clearInterval(timer) }
  }, [token, id, etag, revision])
  async function control(action: string) {
    setBusy(true); setError('')
    try {
      const next = await request<MonitoringView>(`/api/v1/tracking/${id}/monitoring/${action}`, token, {}, undefined, { etag })
      setValue(next); setRevision(v => v + 1)
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) onExpired()
      else setError('We couldn’t update monitoring. Refresh and try again.')
    } finally { setBusy(false) }
  }
  async function older() {
    if (!value?.next_cursor) return
    setBusy(true)
    try {
      const next = await request<MonitoringView>(`/api/v1/tracking/${id}/monitoring?before=${encodeURIComponent(value.next_cursor)}`, token)
      setValue(previous => previous ? { ...previous, history: [...previous.history, ...next.history], next_cursor: next.next_cursor } : next)
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) onExpired()
      else setError('Earlier investigations are unavailable. Please try again.')
    } finally { setBusy(false) }
  }
  return <section className="card monitoring" aria-labelledby="monitoring-title">
    <h2 id="monitoring-title">Monitoring</h2>
    {error && <p role="alert">{error}</p>}
    {value && <>
      <p><strong>{label(value.status)}</strong></p><p>{value.reason}</p>{value.assessment && <p>{value.assessment}</p>}
      {value.operator_enabled === false && <p role="status">Recurring monitoring is disabled by an administrator. Your schedule and history are preserved.</p>}
      {value.operator_enabled !== false && value.next_investigation && <p>Next investigation: <time dateTime={value.next_investigation}>{new Date(value.next_investigation).toLocaleString()}</time></p>}
      {['ACTIVE', 'ASSESSING', 'BLOCKED'].includes(value.status) && <button disabled={busy || !etag} onClick={() => void control('pause')}>Pause monitoring</button>}
      {value.status === 'PAUSED' && <button disabled={busy || !etag || value.operator_enabled === false} onClick={() => void control('resume')}>Resume monitoring</button>}
      {['COMPLETED', 'BLOCKED'].includes(value.status) && <button disabled={busy || !etag || value.operator_enabled === false} onClick={() => void control('reactivate')}>Reassess monitoring</button>}
      {['ACTIVE', 'PAUSED'].includes(value.status) && <button className="quiet" disabled={busy || !etag} onClick={() => void control('complete')}>Finish monitoring</button>}
      {!!value.history.length && <>
        <h3>Scheduled investigations</h3>
        <ol className="monitoring-history">{value.history.map(item => <li key={item.investigation_id}>
          <time dateTime={item.due_at}>{new Date(item.due_at).toLocaleString()}</time>: {label(item.status)}
          <p>{item.decision}</p>
          {item.brief_ids.map(ref => {
            const path = '/r/' + id + '/briefs/' + encodeURIComponent(ref)
            return <a key={ref} href={routeHref(path)} onClick={event => {
              if (!go || event.button || event.ctrlKey || event.shiftKey || event.metaKey || event.altKey) return
              event.preventDefault()
              go(path)
            }}>View resulting brief</a>
          })}
        </li>)}</ol>
      </>}
      {value.next_cursor && <button className="quiet" disabled={busy} onClick={() => void older()}>Earlier investigations</button>}
    </>}
  </section>
}
