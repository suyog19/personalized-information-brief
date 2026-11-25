import { useEffect, useRef, useState } from 'react'
import {
  flagText, library, LibraryError, failureText, verdictText,
  type Assumption, type BriefChecks as BriefChecksValue, type DocumentAssumptions, type SearchWords, type WatchList,
} from './library-api'

// Assumption Watch (Ask My Knowledge 2c). Statements come from the owner's document;
// a check is PIB's own automatic comparison with a brief, never part of the reviewed brief.

const kindText = { ASSUMPTION: 'Assumption', CLAIM: 'Claim', NUMBER: 'Number' } as const
const extractionText: Record<string, string> = {
  ...failureText,
  LIBRARY_DOCUMENT_NOT_READY: 'This document is still being processed.',
}

function useFailure(onExpired: () => void, fallback: string) {
  const [error, setError] = useState('')
  const expired = useRef(onExpired); expired.current = onExpired
  const failed = (cause: unknown) => {
    if (cause instanceof LibraryError && cause.status === 401) expired.current()
    else setError(cause instanceof LibraryError ? cause.message : fallback)
  }
  return [error, setError, failed] as const
}

function CheckNote({ check }: { check: NonNullable<Assumption['latest_check']> }) {
  return <div className={`assumption-check${check.challenged ? ' challenged' : ''}`}>
    <strong>{verdictText[check.verdict]}</strong>
    {check.explanation && <p>{check.explanation}</p>}
    {check.finding_quote && <blockquote className="utterance">“{check.finding_quote}”</blockquote>}
  </div>
}

export function DocumentAssumptions({ token, documentId, onExpired, onChanged }: {
  token: string; documentId: string; onExpired: () => void; onChanged?: () => void
}) {
  const [value, setValue] = useState<DocumentAssumptions | null>(null)
  const [busy, setBusy] = useState(false)
  const [notice, setNotice] = useState('')
  const [error, setError, failed] = useFailure(onExpired, 'Statements could not be loaded.')
  useEffect(() => {
    const controller = new AbortController()
    void library.assumptions(token, documentId, controller.signal).then(setValue)
      .catch(cause => { if (!controller.signal.aborted) failed(cause) })
    return () => controller.abort()
  }, [token, documentId])
  async function extract() {
    setBusy(true); setError(''); setNotice('')
    try { setValue(await library.extractAssumptions(token, documentId)); onChanged?.() }
    catch (cause) { failed(cause) } finally { setBusy(false) }
  }
  async function change(work: () => Promise<unknown>, done: string) {
    setError(''); setNotice('')
    try {
      await work()
      setValue(await library.assumptions(token, documentId))
      setNotice(done); onChanged?.()
    } catch (cause) { failed(cause) }
  }
  if (!value) return error ? <p role="alert">{error}</p> : <p role="status">Loading statements…</p>
  const extraction = value.extraction
  const shown = value.assumptions.filter(a => a.status !== 'DISMISSED')
  const dismissed = value.assumptions.filter(a => a.status === 'DISMISSED')
  return <section className="assumptions" aria-label="Assumption Watch">
    <h3>Assumption Watch</h3>
    <p className="note">Find the statements in this document that depend on the outside world, then choose which to watch.
      PIB follows each watched statement with search words you approve, and checks every new brief against it.</p>
    {error && <p role="alert">{error}</p>}
    {notice && <p role="status">{notice}</p>}
    {extraction?.outcome === 'FAILED' && <p role="alert">{extractionText[extraction.failure_code ?? ''] ?? 'Statements could not be found.'}</p>}
    {extraction?.outcome === 'NONE_FOUND' && <p>No statements that depend on the outside world were found.</p>}
    {extraction && extraction.passages_read < extraction.passages_total &&
      <p className="note">Only the first {extraction.passages_read} of {extraction.passages_total} passages were read.</p>}
    {extraction && value.current_version !== null && extraction.version !== value.current_version &&
      <p className="note">These statements come from an earlier version of the document.</p>}
    <button className={value.assumptions.length ? 'quiet' : ''} disabled={busy || !value.ready} onClick={() => void extract()}>
      {busy ? 'Reading the document…' : value.assumptions.length ? 'Find statements again' : 'Find statements to watch'}</button>
    <p className="note">{value.note}</p>
    {!!shown.length && <ul className="assumption-list">{shown.map(a =>
      <AssumptionItem key={a.id} token={token} assumption={a} full={value.watched_total >= value.watch_limit}
        onFailed={failed} change={change} />)}</ul>}
    {!!dismissed.length && <details><summary>Dismissed ({dismissed.length})</summary><ul className="assumption-list">{dismissed.map(a =>
      <li key={a.id}><p>{a.statement}</p>
        <button className="link" onClick={() => void change(() => library.setAssumptionStatus(token, a.id, 'PROPOSED'), 'Statement restored.')}>Restore</button>
      </li>)}</ul></details>}
  </section>
}

function AssumptionItem({ token, assumption: a, full, onFailed, change }: {
  token: string; assumption: Assumption; full: boolean; onFailed: (cause: unknown) => void
  change: (work: () => Promise<unknown>, done: string) => Promise<void>
}) {
  const [editing, setEditing] = useState(false)
  const [words, setWords] = useState<SearchWords[]>(a.proposed_queries)
  const [checking, setChecking] = useState(false)
  const flagged = words.some(w => w.flags.length)
  const blank = words.some(w => w.text.trim().length < 3)
  async function screen() {
    setChecking(true)
    try { setWords((await library.screenWords(token, a.id, words.map(w => w.text))).queries) }
    catch (cause) { onFailed(cause) } finally { setChecking(false) }
  }
  return <li className={`assumption${a.latest_check?.challenged ? ' challenged' : ''}`}>
    <p><span className="library-badge">{kindText[a.kind]}</span> {a.statement}</p>
    <blockquote className="utterance">“{a.quote}”{a.location && <small className="note"> {a.location}</small>}</blockquote>
    {a.status === 'WATCHED' && <>
      <p className="note">Watched with: {a.approved_queries?.join('; ')} · {a.checks === 1 ? '1 brief checked' : `${a.checks} briefs checked`}</p>
      {a.latest_check && <CheckNote check={a.latest_check} />}
      <button className="link" onClick={() => void change(() => library.unwatch(token, a.id),
        'Stopped watching. The followed item stays until you remove it.')}>Stop watching</button>
    </>}
    {a.status === 'PROPOSED' && !editing && <div className="assumption-actions">
      <button disabled={full} onClick={() => { setWords(a.proposed_queries); setEditing(true) }}>Watch…</button>
      <button className="quiet" onClick={() => void change(() => library.setAssumptionStatus(token, a.id, 'DISMISSED'), 'Statement dismissed.')}>Dismiss</button>
      {full && <small className="note">You are watching the most statements allowed. Stop watching one first.</small>}
    </div>}
    {a.status === 'PROPOSED' && editing && <form className="assumption-words" onSubmit={event => {
      event.preventDefault()
      void change(() => library.watch(token, a.id, words.map(w => w.text.trim())),
        'Watching. A new followed item was created from your search words; complete it under Things I follow if PIB asks a question.')
    }}>
      <p>These search words, and nothing else from your document, become a new followed item. Edit them into general topics if needed.</p>
      {words.map((w, i) => <div key={i} className="assumption-word">
        <input aria-label={`Search words ${i + 1}`} maxLength={100} value={w.text}
          onChange={event => setWords(words.map((v, j) => j === i ? { text: event.target.value, flags: [] } : v))} />
        {words.length > 1 && <button type="button" className="link" onClick={() => setWords(words.filter((_, j) => j !== i))}>Remove</button>}
        {!!w.flags.length && <small role="alert" className="error">May reveal private details: {w.flags.map(f => flagText[f] ?? f).join(', ')}.</small>}
      </div>)}
      {words.length < 3 && <button type="button" className="link" onClick={() => setWords([...words, { text: '', flags: [] }])}>Add search words</button>}
      <div className="assumption-actions">
        <button type="button" className="quiet" disabled={checking || blank} onClick={() => void screen()}>{checking ? 'Checking…' : 'Check words'}</button>
        <button disabled={flagged || blank || !words.length}>Approve and watch</button>
        <button type="button" className="quiet" onClick={() => setEditing(false)}>Cancel</button>
      </div>
    </form>}
  </li>
}

export function WatchSummary({ token, onExpired, reload }: { token: string; onExpired: () => void; reload?: number }) {
  const [value, setValue] = useState<WatchList | null>(null)
  const [, , failed] = useFailure(onExpired, '')
  useEffect(() => {
    const controller = new AbortController()
    void library.watchList(token, controller.signal).then(setValue)
      .catch(cause => { if (!controller.signal.aborted) failed(cause) })
    return () => controller.abort()
  }, [token, reload])
  if (!value?.watched) return null
  return <details className="assumption-watch" open={value.challenged > 0}>
    <summary>Assumption Watch: {value.challenged
      ? `${value.challenged} of ${value.watched} watched statements challenged`
      : `${value.watched} statement${value.watched === 1 ? '' : 's'} watched, none challenged`}</summary>
    <p className="note">{value.label}</p>
    <ul className="assumption-list">{value.assumptions.map(a => <li key={a.id} className={a.latest_check?.challenged ? 'challenged' : ''}>
      <p>{a.statement} <small className="note">({a.document_title})</small></p>
      {a.latest_check ? <CheckNote check={a.latest_check} /> : <small className="note">{a.checks ? 'No brief related to it yet.' : 'Waiting for the first brief.'}</small>}
    </li>)}</ul>
  </details>
}

export function BriefChecks({ token, trackingId, briefId, onExpired }: {
  token: string; trackingId: string; briefId: string; onExpired: () => void
}) {
  const [value, setValue] = useState<BriefChecksValue | null>(null)
  const [, , failed] = useFailure(onExpired, '')
  useEffect(() => {
    const controller = new AbortController()
    void library.briefChecks(token, trackingId, briefId, controller.signal).then(setValue)
      .catch(cause => { if (!controller.signal.aborted && cause instanceof LibraryError && cause.status === 401) failed(cause) })
    return () => controller.abort()
  }, [token, trackingId, briefId])
  if (!value?.checks.length) return null
  const challenged = value.checks.filter(c => c.challenged).length
  return <aside className="brief-assumption-checks" aria-label="Checks of your documents">
    <h3>{challenged ? `This brief may challenge ${challenged === 1 ? 'a statement' : `${challenged} statements`} in your documents`
      : 'This brief relates to statements in your documents'}</h3>
    <p className="note">{value.label}</p>
    <ul>{value.checks.map(c => <li key={c.assumption_id} className={c.challenged ? 'challenged' : ''}>
      <p><strong>{verdictText[c.verdict]}:</strong> {c.statement} <small className="note">({c.document_title}{c.location ? `, ${c.location}` : ''})</small></p>
      {c.explanation && <p>{c.explanation}</p>}
      {c.finding_quote && <blockquote className="utterance">Brief: “{c.finding_quote}”</blockquote>}
    </li>)}</ul>
  </aside>
}
