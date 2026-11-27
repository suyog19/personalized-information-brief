import { useEffect, useRef, useState } from 'react'
import { ApiError, request } from '../components/product-api'
import { traceRoot } from './trace-model'
import type { TraceSettings } from './trace-model'
import type { ProviderNavigationState } from './ProviderAdmin'

export function TraceSettingsAdmin({ token, onExpired, onNavigationState }: {
  token: string; onExpired: () => void; onNavigationState: (state: ProviderNavigationState) => void;
}) {
  const [saved, setSaved] = useState<TraceSettings | null>(null)
  const [draft, setDraft] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [conflict, setConflict] = useState(false)
  const controller = useRef<AbortController | null>(null)
  const dirty = saved !== null && saved.enabled !== draft
  function failure(cause: unknown) {
    if (cause instanceof ApiError && [401, 403, 404].includes(cause.status)) {
      setSaved(null); setDraft(false)
      if (cause.status === 401) onExpired()
    }
    setConflict(true)
    setError(cause instanceof ApiError && cause.status === 409 ? 'Trace settings changed. Refresh and review before saving again.' : 'Trace settings unavailable. Refresh to confirm saved state.')
  }
  useEffect(() => {
    const active = new AbortController(); controller.current = active
    setSaved(null); setDraft(false); setBusy(false); setError(''); setConflict(false)
    void request<TraceSettings>(`${traceRoot}/settings`, token, undefined, active.signal)
      .then(value => { if (!active.signal.aborted) { setSaved(value); setDraft(value.enabled) } })
      .catch(cause => { if (!active.signal.aborted) failure(cause) })
    return () => active.abort()
    // Session owns settings and pending operations.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token])
  useEffect(() => {
    onNavigationState(busy ? 'saving' : dirty ? 'dirty' : 'clean')
    const warn = (e: BeforeUnloadEvent) => { if (dirty || busy) { e.preventDefault(); e.returnValue = '' } }
    addEventListener('beforeunload', warn)
    return () => { removeEventListener('beforeunload', warn); onNavigationState('clean') }
  }, [dirty, busy, onNavigationState])
  async function act(save: boolean) {
    const active = controller.current
    if (!active || active.signal.aborted || busy || (save && (!saved || conflict))) return
    setBusy(true); setError('')
    try {
      const value = await request<TraceSettings>(`${traceRoot}/settings`, token,
        save ? { enabled: draft, expected_version: saved!.version } : undefined, active.signal,
        save ? { method: 'PATCH' } : undefined)
      if (!active.signal.aborted) { setSaved(value); setDraft(value.enabled); setConflict(false) }
    } catch (cause) { if (!active.signal.aborted) failure(cause) }
    finally { if (!active.signal.aborted) setBusy(false) }
  }
  return <section aria-label="Trace settings">
    <p>Private DEV originals may include content rejected by PIB. Owner ADMIN access, source rights and retention still apply.</p>
    {error && <p role="alert">{error}</p>}
    {!saved && !error && <p role="status">Loading trace settings…</p>}
    {saved && <><p>Saved capture: <strong>{saved.enabled ? 'ON' : 'OFF'}</strong></p>
      <label className="admin-toggle"><input type="checkbox" checked={draft} disabled={busy} onChange={e => setDraft(e.target.checked)} /> Capture new LLM requests and responses</label>
      <p>Turning capture off stops future original-content writes. Existing retained records remain subject to access checks.</p>
      {dirty && <p role="status">Pending trace setting is not saved.</p>}
      <button disabled={busy || !dirty || conflict} onClick={() => void act(true)}>Save trace setting</button></>}
    <button className="quiet" disabled={busy} onClick={() => { if (!dirty || window.confirm('Discard trace setting changes and refresh?')) void act(false) }}>Refresh trace setting</button>
  </section>
}
