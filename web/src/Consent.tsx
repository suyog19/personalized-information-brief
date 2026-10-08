import { useEffect, useRef, useState } from 'react'
import { ApiError, request } from './api'
import type { KnowledgeView } from './api'

export function Consent({ token, reload, onExpired, onChanged }: {
  token: string; reload: number; onExpired: () => void; onChanged?: () => void
}) {
  const [view, setView] = useState<KnowledgeView | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [unavailable, setUnavailable] = useState(false)
  const [refresh, setRefresh] = useState(0)
  const mounted = useRef(true)
  const retry = useRef<{ generation: number; enabled: boolean; key: string } | null>(null)
  useEffect(() => { mounted.current = true; return () => { mounted.current = false } }, [])
  useEffect(() => {
    const controller = new AbortController()
    setLoading(true); setUnavailable(false); setView(null); setError('')
    void request<KnowledgeView>('/api/v1/knowledge', token, undefined, controller.signal)
      .then(value => {
        if (!controller.signal.aborted) {
          setView(value)
          setUnavailable(value.status === 'UNAVAILABLE' || !value.controls || value.generation === undefined)
        }
      })
      .catch(cause => {
        if (controller.signal.aborted) return
        if (cause instanceof ApiError && cause.status === 401) onExpired()
        else setUnavailable(true)
      })
      .finally(() => { if (!controller.signal.aborted) setLoading(false) })
    return () => controller.abort()
  }, [token, reload, refresh])

  async function choose(enabled: boolean) {
    if (view?.generation === undefined || busy) return
    const generation = view.generation
    if (retry.current?.generation !== generation || retry.current.enabled !== enabled) {
      retry.current = { generation, enabled, key: crypto.randomUUID() }
    }
    setBusy(true); setError('')
    try {
      const result = await request<KnowledgeView>('/api/v1/knowledge/controls', token, {
        learning_enabled: enabled, personalization_enabled: enabled,
        expected_generation: generation, idempotency_key: retry.current.key,
      })
      if (mounted.current) { setView(result); retry.current = null; onChanged?.() }
    } catch (cause) {
      if (!mounted.current) return
      if (cause instanceof ApiError && cause.status === 401) onExpired()
      else if (cause instanceof ApiError && cause.status === 409) {
        setError('Your choices changed elsewhere. Refreshing your current settings.')
        setView(null); retry.current = null; setRefresh(value => value + 1)
      } else setError('Your choice could not be saved. Please try again.')
    } finally { if (mounted.current) setBusy(false) }
  }

  // Revision also records a persisted decline. Never replace existing choices.
  if (loading) return <p role="status">Checking personalization availability…</p>
  if (unavailable) return <section className="consent" aria-labelledby="consent-unavailable">
    <h2 id="consent-unavailable">Personalization unavailable</h2>
    <p role="alert">Your personalization choices could not be loaded. You can continue with your task.
      Please retry; if this persists, the environment needs attention before you can set your choices.</p>
    <button className="quiet" onClick={() => setRefresh(value => value + 1)}>Retry personalization</button>
  </section>
  if (!view?.controls || view.controls.revision !== 0 ||
      view.controls.learning_enabled || view.controls.personalization_enabled) return null
  return <section className="consent" aria-labelledby="consent-heading" aria-busy={busy}>
    <h2 id="consent-heading">Make future conversations more personal?</h2>
    <p>With your permission, eligible conversations can contribute useful context about you,
      and that knowledge can help with future tasks. Your current request always takes priority.</p>
    <p>You can independently turn learning or use off, review, correct, or remove knowledge
      in What I know about you. Both permissions are off until you choose to enable them.</p>
    {error && <p role="alert">{error}</p>}
    <button disabled={busy} onClick={() => void choose(true)}>Enable personalization</button>
    <button className="quiet" disabled={busy} onClick={() => void choose(false)}>Not now</button>
  </section>
}
