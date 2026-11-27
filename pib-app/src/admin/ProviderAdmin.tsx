import { useEffect, useRef, useState } from 'react'
import { ApiError, request } from '../components/product-api'
import { ProviderCredential } from './ProviderCredential'
import type { CredentialDraft, CredentialStatus } from './ProviderCredential'

type Provider = { provider: string; enabled: boolean; budget_usd: string; model_id: string | null; version: number }
type Selection = { provider: string; version: number }
type Listing = { items: Provider[]; supported_models: Record<string, string[]>; active_llm: Selection }
export type ProviderNavigationState = 'clean' | 'dirty' | 'saving'
type Patch = { provider: string; expected_version: number; enabled?: boolean; budget_usd?: string; model_id?: string | null }

function edits(saved: Provider[], draft: Provider[]): Patch[] {
  return draft.flatMap(item => {
    const before = saved.find(value => value.provider === item.provider)!
    const patch: Patch = { provider: item.provider, expected_version: before.version }
    if (item.enabled !== before.enabled) patch.enabled = item.enabled
    if (item.budget_usd !== before.budget_usd) patch.budget_usd = item.budget_usd
    if (item.model_id !== before.model_id) patch.model_id = item.model_id
    return Object.keys(patch).length > 2 ? [patch] : []
  })
}
const wholeBudget = (value: string) => /^\d+$/.test(value) && Number(value) <= 1000000
const safeCredential = (value: string) => /^[\x21-\x7e]{1,4096}$/.test(value.trim())
const unavailable: CredentialStatus = { status: 'unavailable' }
const providerLabel = (name: string) =>
  name === 'openai' ? 'OpenAI' :
  name === 'anthropic' ? 'Anthropic' :
  name === 'gemini' ? 'Gemini' :
  name === 'groq' ? 'Groq Cloud' :
  name === 'cerebras' ? 'Cerebras' :
  name === 'openrouter' ? 'OpenRouter' :
  name

export function ProviderAdmin({ token, onBack, onExpired, onNavigationState, onSaved }: {
  token: string; onBack: () => void; onExpired: () => void
  onSaved?: () => void
  onNavigationState?: (state: ProviderNavigationState) => void
}) {
  const [saved, setSaved] = useState<Provider[]>([])
  const [draft, setDraft] = useState<Provider[]>([])
  const [models, setModels] = useState<Record<string, string[]>>({})
  const [selection, setSelection] = useState<Selection>({ provider: 'openai', version: 0 })
  const [active, setActive] = useState('openai')
  const [credentials, setCredentials] = useState<Record<string, CredentialStatus>>({})
  const [secrets, setSecrets] = useState<Record<string, CredentialDraft>>({})
  const [quickKeys, setQuickKeys] = useState<Record<string, string>>({})
  const [issues, setIssues] = useState<Record<string, string>>({})
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [needsRefresh, setNeedsRefresh] = useState(false)
  const [denied, setDenied] = useState(false)
  const mounted = useRef(true)
  const epoch = useRef(0)
  const pending = edits(saved, draft)
  const selectionDirty = active !== selection.provider
  const activeSecrets = Object.entries(secrets).filter(
    ([, value]) => value.action === 'delete' || value.value.trim().length > 0
  )
  const activeQuickKeys = Object.entries(quickKeys).filter(([, value]) => value.trim().length > 0)
  const hasEmptySecretDraft = Object.values(secrets).some(
    value => value.action === 'put' && value.value.trim().length === 0
  )
  const dirty =
    selectionDirty ||
    pending.length > 0 ||
    activeSecrets.length > 0 ||
    activeQuickKeys.length > 0
  const valid =
    pending.every(item => item.budget_usd === undefined || wholeBudget(item.budget_usd)) &&
    activeSecrets.every(([, value]) => value.action === 'delete' || safeCredential(value.value)) &&
    activeQuickKeys.every(([, value]) => safeCredential(value))

  function authFailure(cause: unknown) {
    if (!mounted.current) return false
    if (cause instanceof ApiError && [401, 403, 404].includes(cause.status)) {
      setSecrets({}); setQuickKeys({}); setDraft([]); setSaved([]); setDenied(true)
      if (cause.status === 401) onExpired()
      else setError('Provider administration is unavailable or not authorized.')
      return true
    }
    return false
  }
  async function readCredentials(items: Provider[], signal?: AbortSignal, lifetime = epoch.current) {
    const result: Record<string, CredentialStatus> = {}
    for (const item of items) {
      if (!mounted.current || lifetime !== epoch.current) throw new Error('Session ended')
      try {
        const value = await request<CredentialStatus>(`/api/v1/admin/providers/${item.provider}/credential`, token, undefined, signal)
        if (!mounted.current || lifetime !== epoch.current) throw new Error('Session ended')
        result[item.provider] = ['configured', 'not_configured'].includes(value.status) ? value : unavailable
      } catch (cause) {
        if (signal?.aborted || !mounted.current || lifetime !== epoch.current) throw cause
        if (cause instanceof ApiError && [401, 403, 404].includes(cause.status)) throw cause
        result[item.provider] = unavailable
      }
    }
    return result
  }
  useEffect(() => {
    const controller = new AbortController()
    epoch.current++
    const lifetime = epoch.current
    mounted.current = true
    setSecrets({}); setQuickKeys({}); setIssues({}); setSaved([]); setDraft([]); setCredentials({})
    setLoading(true); setBusy(false); setDenied(false); setNeedsRefresh(false); setError(''); setMessage('')
    void (async () => {
      try {
        const data = await request<Listing>('/api/v1/admin/providers', token, undefined, controller.signal)
        const statuses = await readCredentials(data.items, controller.signal, lifetime)
        if (!controller.signal.aborted) {
          setSaved(data.items); setDraft(data.items); setModels(data.supported_models); setCredentials(statuses)
          setSelection(data.active_llm); setActive(data.active_llm.provider)
        }
      } catch (cause) {
        if (!controller.signal.aborted && !authFailure(cause)) setError('Provider administration is unavailable.')
      } finally { if (!controller.signal.aborted) setLoading(false) }
    })()
    return () => { mounted.current = false; controller.abort() }
    // Token owns this draft's lifecycle; callbacks do not reload or discard edits.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token])
  useEffect(() => {
    onNavigationState?.(busy ? 'saving' : dirty ? 'dirty' : 'clean')
    return () => onNavigationState?.('clean')
  }, [busy, dirty, onNavigationState])
  useEffect(() => {
    const warn = (event: BeforeUnloadEvent) => { if (dirty || busy) { event.preventDefault(); event.returnValue = '' } }
    addEventListener('beforeunload', warn)
    return () => removeEventListener('beforeunload', warn)
  }, [dirty, busy])

  function update(provider: string, value: Partial<Provider>) {
    setDraft(current => current.map(item => item.provider === provider ? { ...item, ...value } : item))
    setMessage('')
  }
  function secretEdit(provider: string, value?: CredentialDraft) {
    setSecrets(current => { const next = { ...current }; if (value) next[provider] = value; else delete next[provider]; return next })
    setMessage('')
  }
  async function refresh() {
    const current = epoch.current
    setBusy(true); setError(''); setMessage('')
    try {
      const data = await request<Listing>('/api/v1/admin/providers', token)
      if (!mounted.current || current !== epoch.current) return
      const statuses = await readCredentials(data.items, undefined, current)
      if (!mounted.current || current !== epoch.current) return
      const patches = edits(saved, draft)
      setDraft(data.items.map(item => {
        const patch = patches.find(value => value.provider === item.provider)
        if (!patch) return item
        const { provider: _provider, expected_version: _version, ...fields } = patch
        return { ...item, ...fields }
      }))
      setSaved(data.items); setModels(data.supported_models); setCredentials(statuses); setNeedsRefresh(false)
      setSelection(data.active_llm)
      if (!selectionDirty) setActive(data.active_llm.provider)
      setMessage(dirty ? 'Saved values refreshed. Review your retained draft before saving again.' : 'Saved values refreshed.')
    } catch (cause) { if (mounted.current && current === epoch.current && !authFailure(cause)) setError('Unable to refresh. Your draft is retained.') }
    finally { if (mounted.current && current === epoch.current) setBusy(false) }
  }

  async function save() {
    if (!dirty || !valid || busy || needsRefresh || Object.keys(issues).length) return
    setBusy(true); setError(''); setMessage('')
    const current = epoch.current
    const live = () => mounted.current && current === epoch.current
    let configurationSaved = false
    const completed: string[] = []
    try {
      if (pending.length || selectionDirty) {
        const result = await request<{ items: Provider[]; active_llm?: Selection }>('/api/v1/admin/providers', token,
          { updates: pending, ...(selectionDirty ? { active_llm: { provider: active, expected_version: selection.version,
            expected_provider_version: saved.find(item => item.provider === active)!.version } } : {}) }, undefined, { method: 'PUT' })
        if (!live()) return
        const merged = saved.map(item => result.items.find(value => value.provider === item.provider) || item)
        setSaved(merged); setDraft(merged); configurationSaved = true
        if (result.active_llm) { setSelection(result.active_llm); setActive(result.active_llm.provider) }
      }
    } catch (cause) {
      if (!live()) return
      if (!authFailure(cause)) {
        setNeedsRefresh(true)
        setError(cause instanceof ApiError && cause.status === 409
          ? 'Configuration conflict. Refresh saved values and review your retained draft. No credentials were submitted.'
          : 'Configuration save unconfirmed. Refresh saved values before retrying. Your draft is retained; no credentials were submitted.')
      }
      setBusy(false); return
    }
    const mergedSecrets: Record<string, CredentialDraft> = {}
    for (const [provider, value] of activeSecrets) {
      mergedSecrets[provider] = { ...value, value: value.value.trim() }
    }
    for (const [provider, raw] of activeQuickKeys) {
      const trimmed = raw.trim()
      if (trimmed && !mergedSecrets[provider]) {
        mergedSecrets[provider] = {
          action: 'put',
          value: trimmed,
          revision: credentials[provider]?.revision || '0',
        }
      }
    }
    // Clear any unused empty credential boxes before submitting.
    for (const [provider, value] of Object.entries(secrets)) {
      if (value.action === 'put' && !value.value.trim()) secretEdit(provider)
    }
    for (const [provider, value] of Object.entries(mergedSecrets)) {
      if (!live()) return
      secretEdit(provider)
      setQuickKeys(current => { const next = { ...current }; delete next[provider]; return next })
      try {
        const status = await request<CredentialStatus>(`/api/v1/admin/providers/${provider}/credential`, token,
          value.action === 'put' ? { expected_revision: value.revision, credential: value.value.trim() }
            : { expected_revision: value.revision }, undefined,
          { method: value.action === 'put' ? 'PUT' : 'DELETE' })
        if (!live()) return
        setCredentials(current => ({ ...current, [provider]: status })); completed.push(provider)
      } catch (cause) {
        if (!live()) return
        if (!authFailure(cause)) {
          let currentStatus = unavailable
          try { currentStatus = await request<CredentialStatus>(`/api/v1/admin/providers/${provider}/credential`, token) }
          catch (statusError) { if (live() && authFailure(statusError)) { setBusy(false); return } }
          if (!live()) return
          setCredentials(current => ({ ...current, [provider]: currentStatus }))
          setIssues(current => ({ ...current, [provider]: cause instanceof ApiError && cause.status === 409
            ? 'Credential conflict. Submitted entry cleared; review the current status before entering a new value.'
            : 'Credential change unconfirmed. Submitted entry cleared. Review current status and audit before another change.' }))
          setError(`${configurationSaved || completed.length ? 'Partially saved' : 'Save incomplete'}: ${configurationSaved ? 'configuration confirmed; ' : ''}${completed.length ? `${completed.join(', ')} credentials confirmed; ` : ''}${provider} credential not confirmed. Remaining credential drafts were not submitted.`)
        }
        setBusy(false); return
      } finally { value.value = '' }
    }
    try {
      const data = await request<Listing>('/api/v1/admin/providers', token)
      if (!live()) return
      setSaved(data.items); setDraft(data.items); setModels(data.supported_models)
      onSaved?.()
      setSelection(data.active_llm); setActive(data.active_llm.provider)
      setMessage('All changes saved.')
    } catch (cause) {
      if (!live()) return
      if (!authFailure(cause)) setError('Submitted changes confirmed; final refresh unavailable. Refresh saved values before further edits.')
      setNeedsRefresh(true)
    } finally { if (live()) setBusy(false) }
  }

  function discard() { setDraft(saved); setActive(selection.provider); setSecrets({}); setQuickKeys({}); setMessage('Pending changes discarded.'); setError('') }
  function quickKeyChange(provider: string, raw: string) {
    const cleaned = raw.replace(/\s+/g, '')
    setQuickKeys(current => ({ ...current, [provider]: cleaned }))
    if (cleaned) {
      const row = draft.find(item => item.provider === provider)
      const defaultModel = (models[provider] || [])[0] || null
      if (row) {
        update(provider, {
          enabled: true,
          ...(provider in models && !row.model_id && defaultModel ? { model_id: defaultModel } : {}),
        })
      }
    }
    setMessage('')
  }
  return <section>
    <button className="quiet" disabled={busy} onClick={() => {
      if (onNavigationState || !dirty || window.confirm('Discard unsaved administration changes and leave?')) onBack()
    }}>‹ Back</button>
    <h1 tabIndex={-1}>LLM Providers</h1>
    <p>Budget — not yet enforced. Provider budgets are informational. Existing financial safeguards continue to apply.
      Brave Web and News share one provider setting. Zero means unset.</p>
    <button className="quiet" disabled={busy || loading || denied} onClick={() => void refresh()}>Refresh saved values</button>
    {error && <p role="alert" className="error">{error}</p>}
    {message && <p role="status">{message}</p>}
    {loading && <p role="status">Loading providers…</p>}
    {!loading && !denied && saved.length > 0 && <>
      <h2>LLM Configuration</h2>
      <label>Active LLM provider <select aria-label="Active LLM provider" value={active} disabled={busy}
        onChange={event => { setActive(event.target.value); setMessage('') }}>
        <option value="openai">OpenAI</option>
        <option value="anthropic">Anthropic</option>
        <option value="gemini">Gemini</option>
        <option value="groq">Groq Cloud</option>
        <option value="cerebras">Cerebras</option>
        <option value="openrouter">OpenRouter</option>
      </select></label>
      <p>Saved active provider: {selection.provider}. Selection and enablement are separate.
        Disabled providers, missing credentials, unsupported models and incompatible funded work block execution.</p>
      {draft.filter(item => item.provider === active).map(item => <label key={item.provider}>
        {providerLabel(item.provider)} model <select aria-label={`${providerLabel(item.provider)} model`} value={item.model_id || ''} disabled={busy}
          onChange={event => update(item.provider, { model_id: event.target.value || null })}>
          <option value="">Unselected</option>
          {(models[item.provider] || []).map(model => <option key={model} value={model}>{model}</option>)}
        </select>
        {pending.some(value => value.provider === item.provider && 'model_id' in value)
          && <small> Saved model: {saved.find(value => value.provider === item.provider)?.model_id || 'unselected'}</small>}
      </label>)}
      {draft.filter(item => item.provider === active).map(item => <label key={`${item.provider}-quick-key`}>
        {providerLabel(item.provider)} API key ({credentials[item.provider]?.status === 'configured' ? 'configured — paste to replace' : 'not configured — paste key here'})
        <input
          type="password"
          aria-label={`Quick ${providerLabel(item.provider)} API key`}
          autoComplete="off"
          spellCheck={false}
          maxLength={4096}
          placeholder={`Paste your ${providerLabel(item.provider)} API key here (auto-enables ${providerLabel(item.provider)})…`}
          value={quickKeys[item.provider] || ''}
          disabled={busy || !!issues[item.provider]}
          onChange={event => quickKeyChange(item.provider, event.target.value)}
        />
      </label>)}
      {draft.filter(item => item.provider === 'exa').map(() => <label key="exa-quick-key">
        Exa Web Search API key — optional ({credentials.exa?.status === 'configured' ? 'configured — paste to replace' : 'not configured — paste key for Live Internet search'})
        <input
          type="password"
          aria-label="Quick Exa API key"
          autoComplete="off"
          spellCheck={false}
          maxLength={4096}
          placeholder="Paste your Exa API key here (optional; Snapshot Library works without it)…"
          value={quickKeys.exa || ''}
          disabled={busy || !!issues.exa}
          onChange={event => quickKeyChange('exa', event.target.value)}
        />
      </label>)}
      {draft.filter(item => item.provider === active).map(item => <p key={item.provider} role="status">
        {item.provider}: {item.enabled ? 'enabled' : 'disabled'}, model {item.model_id || 'unselected'},
        {' '}credential {credentials[item.provider]?.status || 'unavailable'}.
        {!item.enabled && ' Enable this provider before execution.'}
      </p>)}
      <h2>Provider Configuration</h2>
      <div className="provider-table"><table>
        <thead><tr>{['Provider', 'Enabled', 'Budget — not yet enforced (USD)', 'Credential']
          .map(title => <th key={title} scope="col">{title}</th>)}</tr></thead>
        <tbody>{draft.map(item => <tr key={item.provider}>
          <th scope="row">{item.provider}{pending.some(value => value.provider === item.provider) && <small> Settings pending</small>}</th>
          <td><input aria-label={`${item.provider} enabled`} type="checkbox" checked={item.enabled}
            disabled={busy} onChange={event => update(item.provider, { enabled: event.target.checked })} />
            {pending.some(value => value.provider === item.provider && 'enabled' in value)
              && <small> Saved: {saved.find(value => value.provider === item.provider)?.enabled ? 'enabled' : 'disabled'}</small>}</td>
          <td><input aria-label={`${item.provider} budget USD`} type="number" min="0" max="1000000" step="1"
            required disabled={busy} value={item.budget_usd}
            aria-invalid={pending.some(value => value.provider === item.provider && value.budget_usd !== undefined && !wholeBudget(value.budget_usd))}
            onChange={event => update(item.provider, { budget_usd: event.target.value })} />
            {pending.some(value => value.provider === item.provider && 'budget_usd' in value)
              && <small> Saved: {saved.find(value => value.provider === item.provider)?.budget_usd} USD</small>}
            {!wholeBudget(item.budget_usd) && <p>Enter whole dollars to change this budget. An unchanged legacy value is retained.</p>}</td>
          <td><ProviderCredential provider={item.provider} status={credentials[item.provider] || unavailable}
            draft={secrets[item.provider]} disabled={busy || !!issues[item.provider]}
            onChange={value => secretEdit(item.provider, value)} />
            {issues[item.provider] && <div role="alert"><p>{issues[item.provider]}</p>
              <button className="quiet" disabled={busy || !credentials[item.provider]?.revision}
                onClick={() => setIssues(current => { const next = { ...current }; delete next[item.provider]; return next })}>
                Accept current credential status</button></div>}</td>
        </tr>)}</tbody>
      </table></div>
      {dirty && <p role="status">Pending changes are not saved.</p>}
      {!dirty && hasEmptySecretDraft && <p role="status">Paste or type your API key into the credential field above to enable Save Changes.</p>}
      {needsRefresh && <div><p>Refresh saved values to reconcile versions. Your pending choices are retained.</p>
        {saved.map(item => <p key={item.provider}>Last confirmed {item.provider}: {item.enabled ? 'enabled' : 'disabled'},
          {' '}budget {item.budget_usd}, model {item.model_id || 'unselected'}.</p>)}</div>}
      {!valid && dirty && <p role="alert">Check whole-dollar budgets and nonempty credential entries before saving.</p>}
      <button disabled={busy || !dirty || !valid || needsRefresh || !!Object.keys(issues).length}
        onClick={() => void save()}>{busy ? 'Saving…' : 'Save Changes'}</button>
      <button className="quiet" disabled={busy || !dirty} onClick={discard}>Discard Changes</button>
    </>}
  </section>
}
