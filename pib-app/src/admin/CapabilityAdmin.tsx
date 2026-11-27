import { useEffect, useRef, useState } from 'react'
import { ApiError, request } from '../components/product-api'

const groups = [
  ['Public Source Permissions', [
    ['allow_fetch_all_public', 'Fetch all public sources', 'Fetch eligible public websites without individual positive source grants. Source safety and explicit restrictions still apply.'],
    ['allow_inspect_all_public', 'Inspect all public sources', 'Inspect eligible public websites without individual positive source grants.'],
    ['allow_store_all_public', 'Store all public sources', 'Retain bounded evidence from eligible public websites. This does not grant unrestricted quotation or redistribution.'],
  ]],
  ['Research & Briefing', [
    ['enable_brief_composition', 'Enable final brief composition', 'Allow new eligible research executions to compose a final brief within existing funding and independent review controls.'],
    ['continue_after_review_rejection', 'Continue after review rejection', 'Use permitted corrections and show a review report for new research runs. Publication still requires the applicable checks.'],
    ['enable_recurring_monitoring', 'Enable recurring monitoring', 'Allow new schedules and future occurrences of valid active schedules. User pauses and history are preserved.'],
  ]],
  ['Knowledge & Adaptation', [
    ['enable_world_knowledge', 'Enable World Knowledge', 'Allow eligible research to maintain and use World Knowledge. Disabling preserves stored knowledge and history.'],
    ['enable_attention_intelligence', 'Enable Attention Intelligence', 'Use supported relevance and selection pathways under independent review. Disabling preserves standard research and brief composition.'],
    ['enable_personalized_research', 'Enable personalized research', 'Allow eligible personal context only with the user’s consent and existing privacy and funding controls. User choices remain unchanged.'],
    ['enable_feedback_adaptation', 'Enable feedback adaptation', 'Allow new eligible feedback to drive reviewed learning. Feedback submission stays available when disabled; enabling does not process an old backlog.'],
  ]],
] as const
type Flag = typeof groups[number][1][number][0]
type Settings = Partial<Record<Flag, boolean>> & { version: number }

export function CapabilityAdmin({ token, onExpired, onNavigationState, onSaved }: {
  token: string; onExpired: () => void
  onSaved?: () => void
  onNavigationState: (state: 'clean' | 'dirty' | 'saving') => void
}) {
  const [saved, setSaved] = useState<Settings | null>(null)
  const [draft, setDraft] = useState<Settings | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [conflict, setConflict] = useState(false)
  const [denied, setDenied] = useState(false)
  const dirty = saved !== null && draft !== null && groups.some(([, flags]) => flags.some(([key]) => saved[key] !== draft[key]))

  useEffect(() => {
    const controller = new AbortController()
    setSaved(null); setDraft(null); setDenied(false); setError(''); setMessage(''); setConflict(false); setBusy(false)
    void request<Settings>('/api/v1/admin/capabilities', token, undefined, controller.signal)
      .then(value => { if (!controller.signal.aborted) { setSaved(value); setDraft(value) } })
      .catch(cause => { if (!controller.signal.aborted) failure(cause) })
    return () => controller.abort()
    // The authenticated session owns the draft and outstanding responses.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token])
  useEffect(() => {
    onNavigationState(busy ? 'saving' : dirty ? 'dirty' : 'clean')
    const warn = (event: BeforeUnloadEvent) => { if (dirty || busy) { event.preventDefault(); event.returnValue = '' } }
    addEventListener('beforeunload', warn)
    return () => { removeEventListener('beforeunload', warn); onNavigationState('clean') }
  }, [busy, dirty, onNavigationState])

  function failure(cause: unknown) {
    if (cause instanceof ApiError && [401, 403, 404].includes(cause.status)) {
      setSaved(null); setDraft(null); setDenied(true)
      if (cause.status === 401) onExpired()
      setError('Capability administration is unavailable or not authorized.')
    } else if (cause instanceof ApiError && cause.status === 409) {
      setConflict(true); setError('Settings changed. Refresh saved capabilities and review before saving again.')
    } else setError('Capability settings unavailable. Refresh to confirm saved state.')
  }

  // Unmount/session changes abort reads and mutations; ignore late replies.
  const mutationController = useRef<AbortController | null>(null)
  useEffect(() => {
    // Each effect setup owns a live controller, including Strict Mode's replay.
    const controller = new AbortController()
    mutationController.current = controller
    return () => {
      controller.abort()
      if (mutationController.current === controller) mutationController.current = null
    }
  }, [token])
  async function act(save: boolean) {
    const controller = mutationController.current
    if (!saved || !draft || busy || !controller || controller.signal.aborted) return
    setBusy(true); setError(''); setMessage('')
    try {
      const patch: Record<string, number | boolean> = { expected_version: saved.version }
      for (const [, flags] of groups) for (const [key] of flags) {
        const value = draft[key]
        if (value !== undefined && saved[key] !== value) patch[key] = value
      }
      const value = await request<Settings>('/api/v1/admin/capabilities', token,
        save ? patch : undefined, controller.signal, save ? { method: 'PATCH' } : undefined)
      if (controller.signal.aborted) return
      setSaved(value); setDraft(value); setConflict(false)
      onSaved?.()
      setMessage(save ? 'Capabilities saved.' : 'Saved capabilities refreshed. Review before editing.')
    } catch (cause) { if (!controller.signal.aborted) failure(cause) }
    finally { if (!controller.signal.aborted) setBusy(false) }
  }
  return <section className="capability-settings" aria-label="Capability settings">
    <h2>Capability settings</h2>
    {error && <p role="alert">{error}</p>}
    {message && <p role="status">{message}</p>}
    {!saved && !error && <p role="status">Loading capabilities…</p>}
    {saved && draft && !denied && <>
      {groups.map(([title, flags]) => <fieldset key={title} disabled={busy || conflict}>
        <legend>{title}</legend>
        {flags.filter(([key]) => saved[key] !== undefined).map(([key, label, description]) => <label className="capability-toggle" key={key}>
          <input type="checkbox" checked={draft[key]} onChange={event => {
            setDraft({ ...draft, [key]: event.target.checked }); setMessage('')
          }} /><span><strong>{label}</strong>
            <small>Saved: {saved[key] ? 'ON' : 'OFF'}. {description}</small></span>
        </label>)}
      </fieldset>)}
      <button disabled={busy || !dirty || conflict} onClick={() => void act(true)}>Save capabilities</button>
      <button className="quiet" disabled={busy} onClick={() => {
        if (!dirty || window.confirm('Discard capability changes and refresh?')) void act(false)
      }}>Refresh saved capabilities</button>
    </>}
  </section>
}
