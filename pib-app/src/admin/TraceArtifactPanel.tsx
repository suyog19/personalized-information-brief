import { useEffect, useMemo, useState } from 'react'
import { ApiError, request } from '../components/product-api'
import { traceRoot } from './trace-model'
import type { TraceArtifact, TraceEvent } from './trace-model'

const segmentSize = 16384
const structuredLimit = 262144
function format(value: unknown) { return typeof value === 'string' ? value : JSON.stringify(value, null, 2) }
function readableFields(text: string, kind: string) {
  if (text.length > structuredLimit) return null
  try {
    // A UTF-8 BOM is retained in the original/copy, ignored only for this view.
    const value: unknown = JSON.parse(text.replace(/^\uFEFF/, ''))
    if (!value || typeof value !== 'object' || Array.isArray(value)) return [['Structured content', format(value)]]
    const data = value as Record<string, unknown>
    if (kind === 'Response') {
      const blocks = [...(Array.isArray(data.content) ? data.content : []),
        ...(Array.isArray(data.output) ? data.output.slice(0, 32).flatMap(item => item && Array.isArray(item.content) ? item.content.slice(0, 32) : []) : [])]
      const content = blocks.slice(0, 32).flatMap(block => block && typeof block.text === 'string' ? [block.text] : [])
      if (content.length) return [['Response content', content.map(text => {
        try { return format(JSON.parse(text)) } catch { return text }
      }).join('\n\n')], ['Provider response envelope', format(data)]]
      const entries = Object.entries(data)
      return [...entries.slice(0, 24).map(([key, value]) => [key.replaceAll('_', ' '), format(value)]),
        ...(entries.length > 24 ? [['Remaining fields', format(Object.fromEntries(entries.slice(24)))]] : [])]
    }
    const groups = [
      ['Instructions', ['instructions', 'system']], ['Input / context', ['input', 'messages']],
      ['Schema / output format', ['response_format', 'text', 'tools', 'output_config']],
    ] as const
    const used = new Set<string>()
    const result: string[][] = []
    for (const [label, keys] of groups) for (const key of keys) if (key in data) {
      result.push([label, format(data[key])]); used.add(key)
    }
    const remaining = Object.fromEntries(Object.entries(data).filter(([key]) => !used.has(key)))
    if (Object.keys(remaining).length) result.push(['Parameters / other fields', format(remaining)])
    return result
  } catch { return null }
}

export function TraceArtifactPanel({ token, events, kind, mode, onDenied }: {
  token: string; events: TraceEvent[]; kind: 'Request' | 'Response'; mode: 'readable' | 'raw';
  onDenied: (cause: ApiError) => void;
}) {
  const [id, setId] = useState(events.at(-1)?.id)
  const availableIds = events.map(e => e.id).join(',')
  useEffect(() => { if (!events.some(e => e.id === id)) setId(events.at(-1)?.id) }, [availableIds, id])
  const [artifact, setArtifact] = useState<TraceArtifact | null>(null)
  const [bytes, setBytes] = useState<Uint8Array | null>(null)
  const [text, setText] = useState<string | null>(null)
  const [page, setPage] = useState(0)
  const [query, setQuery] = useState('')
  const [match, setMatch] = useState(-1)
  const [searched, setSearched] = useState(false)
  const [error, setError] = useState('')
  const [reload, setReload] = useState(0)
  const [copied, setCopied] = useState(false)
  useEffect(() => {
    const active = new AbortController()
    setArtifact(null); setBytes(null); setText(null); setPage(0); setError(''); setQuery(''); setMatch(-1); setSearched(false); setCopied(false)
    if (id !== undefined) void request<TraceArtifact>(`${traceRoot}/artifacts/${id}`, token, undefined, active.signal)
      .then(value => {
        if (active.signal.aborted) return
        setArtifact(value)
        if (value.capture_status === 'COMPLETE' && value.base64 !== undefined) {
          const decoded = Uint8Array.from(atob(value.base64), c => c.charCodeAt(0))
          setBytes(decoded)
          try { setText(new TextDecoder('utf-8', { fatal: true, ignoreBOM: true }).decode(decoded)) }
          catch { setText(null) }
        }
      }).catch(cause => {
        if (active.signal.aborted) return
        if (cause instanceof ApiError && [401, 403, 404].includes(cause.status)) onDenied(cause)
        else setError('Original unavailable. Retry to check current capture and retention state.')
      })
    return () => active.abort()
    // Session and selected event own the fetch. onDenied is an event callback.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id, token, reload])
  const fields = useMemo(() => mode === 'readable' && text !== null ? readableFields(text, kind) : null, [text, kind, mode])
  function search(next: boolean) {
    if (text === null || !query) { setMatch(-1); return }
    const at = text.indexOf(query, next && match >= 0 ? match + 1 : 0)
    setSearched(true); setMatch(at); if (at >= 0) setPage(Math.floor(at / segmentSize))
  }
  function download() {
    if (!bytes) return
    const url = URL.createObjectURL(new Blob([new Uint8Array(bytes)], { type: 'application/octet-stream' }))
    const anchor = document.createElement('a'); anchor.href = url; anchor.download = `llm-${kind.toLowerCase()}-${id}.bin`; anchor.click()
    setTimeout(() => URL.revokeObjectURL(url), 1000)
  }
  const segment = text?.slice(page * segmentSize, (page + 1) * segmentSize) ?? ''
  const localMatch = match - page * segmentSize
  return <section className="artifact-panel" aria-label={`${kind} original`}>
    <h2>{kind}</h2>
    {events.length > 1 && <label>{kind} capture <select value={id} onChange={e => setId(Number(e.target.value))}>
      {events.map(e => <option value={e.id} key={e.id}>{e.event.at} · event {e.id}</option>)}
    </select></label>}
    {id === undefined ? <p className="empty-state">No {kind.toLowerCase()} event in the loaded index. Load remaining pages or review capture gaps.</p> : <>
      {error && <div role="alert"><p>{error}</p><button className="quiet" onClick={() => setReload(n => n + 1)}>Retry {kind.toLowerCase()}</button></div>}
      {!artifact && !error && <p role="status">Loading {kind.toLowerCase()} original…</p>}
      {artifact && <p className="capture-state">{artifact.capture_status} {artifact.capture_reason && `· ${artifact.capture_reason}`}</p>}
      {bytes && <>
        <div className="artifact-actions"><button className="quiet" onClick={download}>Download {kind.toLowerCase()} original</button>
          {text !== null && <button className="quiet" onClick={() => void navigator.clipboard.writeText(text).then(() => setCopied(true)).catch(() => setError('Clipboard unavailable. Download the original bytes.'))}>Copy {kind.toLowerCase()} original</button>}</div>
        {copied && <p role="status">{kind} original copied.</p>}
        <details className="technical"><summary>Original integrity &amp; metadata</summary>
          <dl><dt>Original byte length</dt><dd>{bytes.length}</dd><dt>Reported byte length</dt><dd>{artifact?.byte_length ?? 'Unavailable'}</dd>
            <dt>SHA-256 (capture metadata)</dt><dd>{artifact?.sha256 ?? 'Unavailable'}</dd><dt>Representation</dt><dd>{artifact?.representation ?? 'Unavailable'}</dd></dl>
        </details>
        {text === null ? <p>Non-UTF-8 body. Download original bytes for the exact artifact. Text copy is unavailable.</p> : <>
          {mode === 'readable' && fields?.some(([label]) => label === 'Response content') && <p className="note">Readable content previews up to 32 provider text blocks. The full envelope, Raw mode and original download retain all content.</p>}
          {mode === 'readable' && fields ? fields.map(([label, content], index) => <details className="readable-field" open={content.length < segmentSize && label !== 'Provider response envelope'} key={index}>
            <summary>{label}</summary><pre>{content.length <= segmentSize ? content : `${content.slice(0, segmentSize)}\n…Preview truncated. Use Raw mode to search or read all segments.`}</pre>
          </details>) : <>
            {mode === 'readable' && <p>{text.length > structuredLimit ? 'Large payload: bounded original preview.' : 'Unstructured or malformed JSON: showing original text.'} Raw mode offers search across all content.</p>}
            {mode === 'raw' && <form className="artifact-search" onSubmit={e => { e.preventDefault(); search(false) }}>
              <label>Search {kind.toLowerCase()} content<input value={query} onChange={e => { setQuery(e.target.value); setMatch(-1); setSearched(false) }} /></label>
              <button disabled={!query}>Find</button><button type="button" className="quiet" disabled={!query || match < 0} onClick={() => search(true)}>Next match</button>
              {query && <span role="status">{match < 0 ? searched ? 'No more matches found. Find searches from the beginning.' : 'Enter a term, then Find.' : `Match at character ${match + 1}`}</span>}
            </form>}
            <div className="segment-navigation"><button className="quiet" disabled={page === 0} onClick={() => setPage(n => n - 1)}>Previous {kind.toLowerCase()} segment</button>
              <span>{Math.min(page * segmentSize + 1, text.length)}–{Math.min((page + 1) * segmentSize, text.length)} / {text.length} characters</span>
              <button className="quiet" disabled={(page + 1) * segmentSize >= text.length} onClick={() => setPage(n => n + 1)}>Next {kind.toLowerCase()} segment</button></div>
            <pre tabIndex={0} aria-label={`${kind} original segment`}>{localMatch >= 0 && localMatch < segment.length && query
              ? <>{segment.slice(0, localMatch)}<mark>{segment.slice(localMatch, localMatch + query.length)}</mark>{segment.slice(localMatch + query.length)}</> : segment}</pre>
          </>}
        </>}
      </>}
    </>}
  </section>
}
