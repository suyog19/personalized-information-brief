import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { ApiError, request } from './api'

type Control = {
  provider: string
  operation: string
  enabled: boolean
  automatic_paid_execution: boolean
  max_operation_usd: string
  aggregate_budget_usd: string
  spent_usd: string
  reserved_usd: string
  version: number
  credential_reference: string | null
}

function ControlEditor({ item, token, onSaved, onExpired }: {
  item: Control
  token: string
  onSaved: (value: Control) => void
  onExpired: () => void
}) {
  const [form, setForm] = useState(item)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function save(event: FormEvent) {
    event.preventDefault()
    setError('')
    setBusy(true)
    try {
      const result = await request<Control>(
        `/api/v1/admin/providers/${item.provider}/${item.operation}`,
        token, {
          expected_version: item.version,
          enabled: form.enabled,
          automatic_paid_execution: form.automatic_paid_execution,
          max_operation_usd: form.max_operation_usd,
          aggregate_budget_usd: form.aggregate_budget_usd,
          credential_reference: form.credential_reference || null,
        }, undefined, { method: 'PUT' },
      )
      onSaved(result)
      setForm(result)
    } catch (cause) {
      if (cause instanceof ApiError && cause.status === 401) onExpired()
      else setError(cause instanceof ApiError && cause.status === 409
        ? 'Configuration changed. Refresh before editing.'
        : 'Change could not be saved. Check permission, amount, and secret reference.')
    } finally { setBusy(false) }
  }
  const id = `${item.provider}-${item.operation}`
  return <form onSubmit={event => void save(event)} className="saved" aria-label={id}>
    <h3>{item.provider} / {item.operation}</h3>
    <p className="note">Revision {item.version} · Spent ${item.spent_usd} · Reserved ${item.reserved_usd}</p>
    <label htmlFor={`${id}-enabled`}>
      <input id={`${id}-enabled`} type="checkbox" checked={form.enabled} disabled={busy}
        onChange={event => setForm({ ...form, enabled: event.target.checked })} /> Enabled
    </label>
    <label htmlFor={`${id}-auto`}>
      <input id={`${id}-auto`} type="checkbox" checked={form.automatic_paid_execution} disabled={busy}
        onChange={event => setForm({ ...form, automatic_paid_execution: event.target.checked })} /> Allow automatic paid execution
    </label>
    <label htmlFor={`${id}-call`}>Maximum cost per operation (USD)</label>
    <input id={`${id}-call`} type="number" min="0" step="0.000001" required disabled={busy}
      value={form.max_operation_usd}
      onChange={event => setForm({ ...form, max_operation_usd: event.target.value })} />
    <label htmlFor={`${id}-total`}>Aggregate budget (USD)</label>
    <input id={`${id}-total`} type="number" min="0" step="0.000001" required disabled={busy}
      value={form.aggregate_budget_usd}
      onChange={event => setForm({ ...form, aggregate_budget_usd: event.target.value })} />
    <label htmlFor={`${id}-secret`}>Secret reference (never a raw API key)</label>
    <input id={`${id}-secret`} maxLength={512} disabled={busy}
      placeholder="aws-secretsmanager://… or vault://…"
      value={form.credential_reference || ''}
      onChange={event => setForm({ ...form, credential_reference: event.target.value })} />
    {error && <p className="error" role="alert">{error}</p>}
    <button disabled={busy} type="submit">{busy ? 'Saving…' : 'Save controls'}</button>
  </form>
}

export function ProviderAdmin({ token, onBack, onExpired }: {
  token: string
  onBack: () => void
  onExpired: () => void
}) {
  const [items, setItems] = useState<Control[] | null>(null)
  const [error, setError] = useState('')
  const [reload, setReload] = useState(0)
  useEffect(() => {
    const controller = new AbortController()
    setError('')
    request<{ items: Control[] }>('/api/v1/admin/providers', token, undefined, controller.signal)
      .then(data => { if (!controller.signal.aborted) setItems(data.items) })
      .catch(cause => {
        if (controller.signal.aborted) return
        if (cause instanceof ApiError && cause.status === 401) onExpired()
        else setError('Provider administration is unavailable or not authorized.')
      })
    return () => controller.abort()
  }, [token, reload, onExpired])
  return <section>
    <button className="quiet" onClick={onBack}>‹ Back</button>
    <h1>Provider administration</h1>
    <p className="note">All operations default to disabled and zero budget. Changes require operator authorization and take effect only when enforced by the execution runtime. Existing safety and source-rights rules remain binding.</p>
    <button className="quiet" onClick={() => setReload(value => value + 1)}>Refresh</button>
    {error && <p role="alert" className="error">{error}</p>}
    {!items && !error && <p role="status">Loading controls…</p>}
    {items?.map(item => <ControlEditor
      key={`${item.provider}-${item.operation}`} item={item} token={token}
      onSaved={saved => setItems(current => current?.map(value =>
        value.provider === saved.provider && value.operation === saved.operation ? saved : value) || [])}
      onExpired={onExpired}
    />)}
  </section>
}
