import { useEffect, useRef, useState } from 'react'
import { ApiError, request } from './api'
import type { ResearchView } from './api'

const active = (view: ResearchView | null) => view?.state === 'queued' || view?.state === 'researching'
const labels: Record<ResearchView['state'], string> = {
  queued: 'Research queued', researching: 'Inspecting sources and evaluating evidence…',
  completed: 'Evidence-backed briefing', partial: 'Partial briefing', inconclusive: 'Research inconclusive',
  failed: 'Research stopped because of a technical or execution limit failure.', cancelled: 'Research cancelled',
  superseded: 'This research belongs to an earlier version of your Intent.', expired: 'This research has expired.',
}

function publicLink(url: string): string | undefined {
  try {
    const parsed = new URL(url)
    return parsed.protocol === 'https:' && !parsed.username && !parsed.password ? parsed.href : undefined
  } catch { return undefined }
}

export function Research({ trackingId, etag, token, onAuthError }: {
  trackingId: string; etag?: string; token: string; onAuthError: (cause: unknown) => void
}) {
  const [available, setAvailable] = useState(false)
  const [view, setView] = useState<ResearchView | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [reload, setReload] = useState(0)
  const authError = useRef(onAuthError)
  const generation = useRef(0)
  authError.current = onAuthError
  useEffect(() => {
    generation.current++
    const controller = new AbortController()
    let timer: ReturnType<typeof setTimeout>
    setView(null); setAvailable(false); setError('')
    async function poll() {
      try {
        const latest = await request<{ available: boolean; research: ResearchView | null }>(
          `/api/v1/tracking/${trackingId}/research`, token, undefined, controller.signal)
        if (controller.signal.aborted) return
        setAvailable(latest.available); setView(latest.research)
        if (active(latest.research)) timer = setTimeout(poll, 1500)
      } catch (cause) {
        if (controller.signal.aborted) return
        if (cause instanceof ApiError && [401, 404, 409].includes(cause.status)) authError.current(cause)
        else setError('Research is currently unavailable. Refresh to check again.')
      }
    }
    void poll()
    return () => { generation.current++; controller.abort(); clearTimeout(timer) }
  }, [trackingId, etag, token, reload])

  async function start() {
    if (!etag || busy) return
    const current = generation.current
    setBusy(true); setError('')
    try {
      // One immutable launch key per exact saved version survives acknowledgement
      // loss, reload and relogin without storing a credential or research context.
      const editToken = etag.replace(/^"|"$/g, '')
      const result = await request<ResearchView>(`/api/v1/tracking/${trackingId}/research`, token,
        { idempotency_key: `research-v1:${editToken}`, expected_edit_token: editToken })
      if (current !== generation.current) return
      setView(result); setReload(value => value + 1)
    } catch (cause) {
      if (current !== generation.current) return
      authError.current(cause); setError('Research could not start. Refresh to check its status.')
    } finally { if (current === generation.current) setBusy(false) }
  }
  async function cancel() {
    if (!view || busy) return
    const current = generation.current
    setBusy(true)
    try {
      const result = await request<ResearchView>(`/api/v1/tracking/${trackingId}/research/${view.id}/cancel`, token, {})
      if (current !== generation.current) return
      setView(result)
      setReload(value => value + 1)
    } catch (cause) { if (current === generation.current) authError.current(cause) }
    finally { if (current === generation.current) setBusy(false) }
  }
  if (!available && !error) return null
  return <section aria-labelledby="research-heading">
    <h2 id="research-heading">Research</h2>
    <p>One investigation of this saved Intent. Ongoing monitoring is separate.</p>
    {error && <p role="alert">{error}</p>}
    {available && !view && <button disabled={busy || !etag} onClick={() => void start()}>Research now</button>}
    {view && <>
      <p role="status">{labels[view.state]}</p>
      {active(view) && <button className="quiet" disabled={busy} onClick={() => void cancel()}>Cancel research</button>}
      {view.briefing && <article>
        <h3>{view.briefing.title}</h3><p>{view.briefing.summary}</p>
        {view.briefing.findings.map(finding => <section key={finding.finding_ref}>
          <p style={{ whiteSpace: 'pre-line' }}>{finding.text}</p>
          <ul>{finding.citation_observation_refs.map(ref => {
            const source = view.sources.find(item => item.id === ref)
            const link = source && publicLink(source.url)
            return <li key={ref}>{source && link ? <a href={link} target="_blank" rel="noopener noreferrer">
              {source.title || source.url}</a> : 'Citation unavailable'}</li>
          })}</ul>
        </section>)}
        <h3>Limitations and unresolved questions</h3>
        <ul>{view.briefing.limitations.map((text, index) => <li key={index}>{text}</li>)}</ul>
        <p>Observed through {new Date(view.briefing.observed_through).toLocaleString()}</p>
      </article>}
    </>}
  </section>
}
