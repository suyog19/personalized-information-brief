import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { ApiError, request } from './api'

type Provider = {
  provider: string
  enabled: boolean
  budget_usd: string
  model_id: string | null
  version: number
}

function ProviderRow({ item, models, token, onSaved, onExpired, onDenied }: {
  item: Provider; models: string[]; token: string
  onSaved: (value: Provider) => void; onExpired: () => void
  onDenied: () => void
}) {
  const [form, setForm] = useState(item)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  useEffect(() => { setForm(item) }, [item])
  async function save(event: FormEvent) {
    event.preventDefault()
    setError(''); setBusy(true)
    try {
      const saved = await request<Provider>(`/api/v1/admin/providers/${item.provider}`, token, {
        expected_version: item.version, enabled: form.enabled,
        budget_usd: form.budget_usd, model_id: form.model_id,
      }, undefined, { method: 'PUT' })
      onSaved(saved)
    } catch (cause) {
      if (cause instanceof ApiError && cause.status === 401) onExpired()
      else if (cause instanceof ApiError && [403, 404].includes(cause.status)) onDenied()
      else setError(cause instanceof ApiError && cause.status === 409
        ? 'Configuration changed. Refresh before editing.'
        : 'Unable to save. Check the budget and your administrator access.')
    } finally { setBusy(false) }
  }
  const id = `provider-${item.provider}`
  return <tr>
    <th scope="row">{item.provider}</th>
    <td><input aria-label={`${item.provider} enabled`} type="checkbox" form={id}
      checked={form.enabled} disabled={busy}
      onChange={event => setForm({ ...form, enabled: event.target.checked })} /></td>
    <td>{item.provider === 'openai' ? <select aria-label="OpenAI model" form={id}
      value={form.model_id || ''} disabled={busy}
      onChange={event => setForm({ ...form, model_id: event.target.value || null })}>
      <option value="">Unselected</option>
      {models.map(model => <option key={model} value={model}>{model}</option>)}
    </select> : '—'}</td>
    <td><input aria-label={`${item.provider} budget USD`} form={id} type="number"
      min="0" max="1000000" step="0.000000000001" required disabled={busy}
      value={form.budget_usd}
      onChange={event => setForm({ ...form, budget_usd: event.target.value })} /></td>
    <td><form id={id} aria-label={`${item.provider} settings`} onSubmit={event => void save(event)}>
      <button disabled={busy}>{busy ? 'Saving…' : 'Save'}</button>
      {error && <p role="alert" className="error">{error}</p>}
    </form></td>
  </tr>
}

export function ProviderAdmin({ token, onBack, onExpired }: {
  token: string; onBack: () => void; onExpired: () => void
}) {
  const [items, setItems] = useState<Provider[] | null>(null)
  const [models, setModels] = useState<string[]>([])
  const [error, setError] = useState('')
  const [reload, setReload] = useState(0)
  useEffect(() => {
    const controller = new AbortController()
    setError('')
    request<{ items: Provider[]; supported_models: string[] }>(
      '/api/v1/admin/providers', token, undefined, controller.signal,
    ).then(data => {
      if (!controller.signal.aborted) { setItems(data.items); setModels(data.supported_models) }
    }).catch(cause => {
      if (controller.signal.aborted) return
      setItems(null)
      if (cause instanceof ApiError && cause.status === 401) onExpired()
      else setError('Provider administration is unavailable or not authorized.')
    })
    return () => controller.abort()
  }, [token, reload, onExpired])
  return <section>
    <button className="quiet" onClick={onBack}>‹ Back</button>
    <h1>Provider Administration</h1>
    <p>Budget — not yet enforced. Provider budgets are stored for future implementation.
      Existing financial safeguards continue to apply. Brave Web and News share one provider setting.</p>
    <button className="quiet" onClick={() => setReload(value => value + 1)}>Refresh</button>
    {error && <p role="alert" className="error">{error}</p>}
    {!items && !error && <p role="status">Loading providers…</p>}
    {items && <div className="provider-table"><table>
      <thead><tr>{['Provider', 'Enabled', 'Model', 'Budget — not yet enforced (USD)', '']
        .map((title, index) => <th key={index} scope="col">{title}</th>)}</tr></thead>
      <tbody>{items.map(item => <ProviderRow key={`${item.provider}-${reload}`}
        item={item} models={models} token={token} onExpired={onExpired}
        onDenied={() => { setItems(null); setError('Provider administration is unavailable or not authorized.') }}
        onSaved={saved => setItems(current => current?.map(value =>
          value.provider === saved.provider ? saved : value) || [])} />)}</tbody>
    </table></div>}
  </section>
}
