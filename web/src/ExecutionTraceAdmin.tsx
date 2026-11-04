import { useEffect, useRef, useState } from 'react'
import { ApiError, request } from './api'

type Settings = { enabled: boolean; version: number }
type Event = { id: number; attempt: number; trace_id: string; runtime_run_ref: string;
  research_run_ref: string | null; tracking_ref: string | null; operation_ref: string;
  prompt_version: string; schema_version: string; request_fingerprint: string | null; versions?: Record<string, unknown>;
  execution_kind?: string; conversation_id?: string;
  event: { event: string; at: string; capture_status?: string; provider?: string; model?: string;
    latency_ms?: number; financial_exposure?: string; settled_accounting_usd?: number | null;
    capture_reason?: string; usage?: Record<string, unknown>; provider_usage?: Record<string, unknown>;
    status?: string; financial_outcome?: string } }
type Listing = { items: Event[]; next: string | null; settings: Settings;
  gaps?: { runtime_run_ref: string; operation_ref: string; status: string }[];
  totals?: Record<string, number | null>; more_gaps?: boolean; completeness?: string; capture_failure_count?: number;
  financial?: { summary: Record<string, number | null>; more_operations: boolean;
    operations: { run_id: string; operation_ref: string; status: string; attempts: number;
      financial_outcome: string | null; currently_reserved_usd: number | null;
      latest_attempt_settled_accounting_usd: number | null; research_settled_accounting_usd: number | null;
      unresolved_reservation_ceiling_usd: number | null }[];
    research_run_ledger_including_tools: Record<string, number | null> } }
type Artifact = { capture_status: string; capture_reason?: string; base64?: string; representation?: string; sha256?: string }
const root = '/api/v1/admin/llm-traces'
const chunkSize = 65536

export function ExecutionTraceAdmin({ token, onExpired, onNavigationState }: { token: string; onExpired: () => void;
  onNavigationState?: (state: 'clean' | 'dirty' | 'saving') => void }) {
  const [settings, setSettings] = useState<Settings | null>(null)
  const [draft, setDraft] = useState(false)
  const [run, setRun] = useState(new URLSearchParams(location.search).get('trace_run') || '')
  const [tracking, setTracking] = useState(new URLSearchParams(location.search).get('trace_tracking') || '')
  const [listing, setListing] = useState<Listing | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [selected, setSelected] = useState<Event | null>(null)
  const [artifact, setArtifact] = useState<Artifact | null>(null)
  const [bytes, setBytes] = useState<Uint8Array | null>(null)
  const [text, setText] = useState('')
  const [copyable, setCopyable] = useState(false)
  const [page, setPage] = useState(0)
  const controller = useRef<AbortController | null>(null)
  const detailController = useRef<AbortController | null>(null)
  const filters = useRef({ run: '', tracking: '' })
  const dirty = settings !== null && draft !== settings.enabled
  useEffect(() => {
    onNavigationState?.(busy ? 'saving' : dirty ? 'dirty' : 'clean')
    const warn = (event: BeforeUnloadEvent) => { if (dirty || busy) { event.preventDefault(); event.returnValue = '' } }
    addEventListener('beforeunload', warn)
    return () => { removeEventListener('beforeunload', warn); onNavigationState?.('clean') }
  }, [dirty, busy, onNavigationState])

  function failure(cause: unknown) {
    if (cause instanceof ApiError && [401, 403, 404].includes(cause.status)) {
      setListing(null); setSelected(null); setArtifact(null); setBytes(null); setText('')
    }
    if (cause instanceof ApiError && cause.status === 401) onExpired()
    setError(cause instanceof ApiError && cause.status === 409
      ? 'Trace settings changed. Refresh and review before saving again.'
      : 'Trace data unavailable. Capture completeness is unknown. Refresh to retry.')
  }
  useEffect(() => {
    const active = new AbortController()
    controller.current = active
    setSettings(null); setListing(null); setArtifact(null); setBytes(null); setText(''); setSelected(null)
    void request<Settings>(`${root}/settings`, token, undefined, active.signal)
      .then(value => { if (!active.signal.aborted) { setSettings(value); setDraft(value.enabled) } })
      .catch(cause => { if (!active.signal.aborted && !(cause instanceof ApiError && cause.status === 404)) failure(cause) })
    return () => { active.abort(); detailController.current?.abort() }
    // Session changes clear sensitive content and cancel stale responses.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token])

  async function load(after = '') {
    const active = controller.current
    if (!active || active.signal.aborted || busy) return
    if (!after) filters.current = { run, tracking }
    setBusy(true); setError('')
    const query = new URLSearchParams({ ...filters.current, after })
    try {
      const value = await request<Listing>(`${root}?${query}`, token, undefined, active.signal)
      if (active.signal.aborted) return
      setListing(previous => after && previous ? { ...value, items: [...previous.items, ...value.items] } : value)
      setSettings(value.settings); setDraft(value.settings.enabled)
    } catch (cause) { if (!active.signal.aborted) failure(cause) }
    finally { if (!active.signal.aborted) setBusy(false) }
  }
  async function save(refresh = false) {
    const active = controller.current
    if (!settings || !active || busy) return
    setBusy(true); setError('')
    try {
      const value = await request<Settings>(`${root}/settings`, token,
        refresh ? undefined : { enabled: draft, expected_version: settings.version }, active.signal,
        refresh ? undefined : { method: 'PATCH' })
      if (active.signal.aborted) return
      setSettings(value); setDraft(value.enabled)
    } catch (cause) { if (!active.signal.aborted) failure(cause) }
    finally { if (!active.signal.aborted) setBusy(false) }
  }
  async function open(item: Event) {
    detailController.current?.abort()
    const active = new AbortController()
    detailController.current = active
    setSelected(item); setArtifact(null); setText(''); setBytes(null); setPage(0); setError(''); setCopyable(false)
    try {
      const value = await request<Artifact>(`${root}/artifacts/${item.id}`, token, undefined, active.signal)
      if (active.signal.aborted) return
      setArtifact(value)
      if (value.base64 !== undefined) {
        const decoded = Uint8Array.from(atob(value.base64), c => c.charCodeAt(0))
        setBytes(decoded)
        try {
          setText(new TextDecoder('utf-8', { fatal: true, ignoreBOM: true }).decode(decoded)); setCopyable(true)
        } catch { setText('Non-UTF-8 body. Download original bytes for the exact artifact.') }
      }
    } catch (cause) { if (!active.signal.aborted) failure(cause) }
  }
  function download() {
    if (!bytes || !selected) return
    const url = URL.createObjectURL(new Blob([new Uint8Array(bytes)], { type: 'application/octet-stream' }))
    const anchor = document.createElement('a')
    anchor.href = url; anchor.download = `llm-trace-${selected.id}.json`; anchor.click()
    URL.revokeObjectURL(url)
  }
  if (!settings && !error) return null
  return <section id="llm-traces" aria-label="LLM Execution Trace">
    <h2>LLM Execution Trace (DEV)</h2>
    <p>Private DEV originals, including content rejected by PIB. Owner ADMIN access and retention still apply. Disabled capture and failures are shown separately.</p>
    {error && <p role="alert">{error}</p>}
    {settings && <>
      <p>Saved capture: <strong>{settings.enabled ? 'ON' : 'OFF'}</strong></p>
      <label><input type="checkbox" checked={draft} disabled={busy} onChange={event => setDraft(event.target.checked)} /> Capture new LLM requests and responses</label>
      <button disabled={busy || draft === settings.enabled} onClick={() => void save()}>Save trace setting</button>
      <button disabled={busy} onClick={() => void save(true)}>Refresh trace setting</button>
    </>}
    <label>Research or Runtime run <input value={run} onChange={event => setRun(event.target.value)} /></label>
    <label>Information need <input value={tracking} onChange={event => setTracking(event.target.value)} /></label>
    <button disabled={busy} onClick={() => void load()}>Search LLM calls</button>
    {listing && <>
      <p>Amounts are labeled by origin. Unknown usage or exposure is never zero. Receipt reuse incurs no new call.</p>
      <p>Rows are lifecycle events. Request and response share an operation and attempt; event rows are not additional model calls.</p>
      <p>Index: {listing.completeness ?? 'Unknown'}. Capture failures observed in this process: {listing.capture_failure_count ?? 'Unknown'}.</p>
      {listing.totals && <dl>{Object.entries(listing.totals).map(([key, value]) => <div key={key}><dt>{key.replaceAll('_', ' ')}</dt><dd>{value ?? 'Unknown'}</dd></div>)}</dl>}
      {listing.gaps?.map(item => <p role="status" key={`${item.runtime_run_ref}:${item.operation_ref}`}>Missing capture: {item.runtime_run_ref} / {item.operation_ref} ({item.status})</p>)}
      {listing.more_gaps && <p>Additional capture gaps exist. Narrow the run or information-need filter.</p>}
      {listing.financial && <details><summary>Current authoritative financial exposure</summary>
        <p>Read-only Runtime and research ledger projection. Reservations are ceilings; settled accounting amounts are not provider invoices. Historical admitted reservations above are cumulative.</p>
        <dl>{Object.entries(listing.financial.summary).map(([key, value]) => <div key={key}><dt>{key.replaceAll('_', ' ')}</dt><dd>{value ?? 'Unknown'}</dd></div>)}</dl>
        <div style={{ overflowX: 'auto' }}><table><thead><tr><th>Logical operation</th><th>Status / attempts</th><th>Currently reserved USD</th><th>Latest Runtime settlement USD</th><th>Research ledger settled USD</th><th>Unresolved reservation ceiling USD</th></tr></thead><tbody>
          {listing.financial.operations.map(item => <tr key={`${item.run_id}:${item.operation_ref}`}><td>{item.run_id}<br />{item.operation_ref}</td><td>{item.status} / {item.attempts}<br />{item.financial_outcome ?? 'Unknown'}</td><td>{item.currently_reserved_usd ?? 'Unknown'}</td><td>{item.latest_attempt_settled_accounting_usd ?? 'Unknown'}</td><td>{item.research_settled_accounting_usd ?? 'Unknown'}</td><td>{item.unresolved_reservation_ceiling_usd ?? 'Unknown'}</td></tr>)}
        </tbody></table></div>
        {listing.financial.more_operations && <p>Showing the first 100 logical operations; narrow filters. Summary includes the full selection.</p>}
        <details><summary>Research-run ledger including source tools</summary><pre>{JSON.stringify(listing.financial.research_run_ledger_including_tools, null, 2)}</pre></details>
      </details>}
      <div style={{ overflowX: 'auto' }}><table><thead><tr><th>Time / operation</th><th>Attempt</th><th>Provider</th><th>Outcome / capture</th><th>Usage / duration</th><th>Inspect</th></tr></thead>
        <tbody>{listing.items.map(item => <tr key={item.id}>
          <td>{item.event.at}<br />{item.operation_ref}<br />{item.prompt_version}</td>
          <td>{item.attempt}</td><td>{item.event.provider ?? '—'} {item.event.model ?? ''}</td>
          <td>{item.event.event} / {item.event.capture_status ?? 'Metadata'}<br />{item.event.financial_exposure ?? item.event.financial_outcome} {item.event.status}
            {item.event.settled_accounting_usd != null && <p>Settled accounting: USD {item.event.settled_accounting_usd}</p>}</td>
          <td>{item.event.provider_usage || item.event.usage ? JSON.stringify(item.event.provider_usage ?? item.event.usage) : 'Unknown'}<br />{item.event.latency_ms ?? 'Unknown'} ms elapsed</td>
          <td><button onClick={() => void open(item)}>Inspect {item.id}</button></td>
        </tr>)}</tbody></table></div>
      {listing.next && <button disabled={busy} onClick={() => void load(listing.next!)}>Load more calls</button>}
    </>}
    {selected && <section aria-label="Trace artifact">
      <h3>{selected.event.event} — {selected.operation_ref}</h3>
      <p>Display/access: <span>{artifact?.capture_status ?? 'Loading…'}</span> {artifact?.representation} {artifact?.capture_reason}</p>
      <p>Schema: {selected.schema_version}. Request fingerprint: {selected.request_fingerprint ?? 'Unavailable'}.</p>
      <p>Execution scope: {selected.execution_kind ?? 'RUNTIME'}. Conversation: {selected.conversation_id || 'Not bound'}.</p>
      <details><summary>Outcome, usage and receipt metadata</summary><pre>{JSON.stringify(selected.event, null, 2)}</pre></details>
      {selected.versions && <details><summary>Runtime and capability versions</summary><pre>{JSON.stringify(selected.versions, null, 2)}</pre></details>}
      {bytes && <>
        <p>Original artifact: {bytes.length} bytes. SHA-256: {artifact?.sha256}. Viewing characters {page * chunkSize + 1}–{Math.min((page + 1) * chunkSize, text.length)} of {text.length}.</p>
        {copyable && <button onClick={() => void navigator.clipboard.writeText(text).catch(() => setError('Clipboard unavailable. Download the original artifact.'))}>Copy complete artifact</button>}
        <button onClick={download}>Download original bytes</button>
        <button disabled={page === 0} onClick={() => setPage(page - 1)}>Previous segment</button>
        <button disabled={(page + 1) * chunkSize >= text.length} onClick={() => setPage(page + 1)}>Next segment</button>
        <pre aria-label="Original artifact segment" style={{ maxHeight: '32rem', overflow: 'auto', whiteSpace: 'pre-wrap' }}>{text.slice(page * chunkSize, (page + 1) * chunkSize)}</pre>
      </>}
    </section>}
  </section>
}
