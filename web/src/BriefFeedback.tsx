import { useRef, useState } from 'react'
import { ApiError, request } from './api'

export function BriefFeedback({ token, trackingId, briefId, onExpired }: {
  token: string; trackingId: string; briefId: string; onExpired: () => void
}) {
  const [expression, setExpression] = useState('')
  const [kind, setKind] = useState('RELEVANCE')
  const [pending, setPending] = useState(false)
  const [status, setStatus] = useState('')
  const operation = useRef({ payload: '', key: crypto.randomUUID() })
  async function submit() {
    setPending(true); setStatus('')
    const payload = JSON.stringify({ trackingId, briefId, kind, expression, scope: 'BRIEF' })
    if (operation.current.payload !== payload) {
      operation.current = { payload, key: crypto.randomUUID() }
    }
    try {
      await request(`/api/v1/tracking/${encodeURIComponent(trackingId)}/briefs/${encodeURIComponent(briefId)}/feedback`, token, {
        idempotency_key: operation.current.key, kind, expression, scope: 'BRIEF',
      })
      setStatus('Feedback recorded.'); setExpression(''); operation.current.payload = ''
    } catch (cause) {
      if (cause instanceof ApiError && cause.status === 401) onExpired()
      else setStatus('Feedback could not be confirmed. You can retry.')
    } finally { setPending(false) }
  }
  return <section aria-label="Brief feedback">
    <h4>Feedback on this brief</h4>
    <label>Feedback type <select value={kind} disabled={pending} onChange={event => setKind(event.target.value)}>
      <option value="RELEVANCE">Relevance</option><option value="USEFULNESS">Usefulness</option>
      <option value="CORRECTNESS">Correctness</option>
    </select></label>
    <label>Your feedback <textarea value={expression} maxLength={2000} disabled={pending}
      onChange={event => setExpression(event.target.value)} /></label>
    <button disabled={pending || !expression.trim()} onClick={() => void submit()}>
      {pending ? 'Saving feedback…' : 'Send feedback'}</button>
    {status && <p role="status">{status}</p>}
  </section>
}
