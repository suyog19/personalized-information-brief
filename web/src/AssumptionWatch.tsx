import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import {
  checkOutcomeText, compareCadenceText, flagText, library, LibraryError, failureText, searchCadenceText, usd, verdictText,
  type Assumption, type BriefChecks as BriefChecksValue, type CompareCadence, type DocumentAssumptions,
  type SearchCadence, type SearchWords, type StatementKind, type WatchLimit, type WatchList,
} from './library-api'

// Assumption Watch (Ask My Knowledge 2c). Statements come from the owner's document;
// a check is PIB's own automatic comparison with a brief, never part of the reviewed brief.

const kindText: Record<StatementKind, string> = { ASSUMPTION: 'Assumption', CLAIM: 'Claim', NUMBER: 'Number' }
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
  const [adding, setAdding] = useState(false)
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
    {!adding && <button className="quiet" disabled={!value.ready} onClick={() => { setNotice(''); setAdding(true) }}>Add your own statement</button>}
    <p className="note">{value.note}</p>
    {adding && <OwnStatementForm token={token} documentId={documentId} onFailed={failed} onCancel={() => setAdding(false)}
      onAdded={next => { setValue(next); setAdding(false); setNotice(OWN_ADDED); onChanged?.() }} />}
    {!!shown.length && <ul className="assumption-list">{shown.map(a =>
      <AssumptionItem key={a.id} token={token} assumption={a} full={value.watched_total >= value.watch_limit}
        estimate={value.check_estimate_usd} onFailed={failed} change={change} />)}</ul>}
    {!!dismissed.length && <details><summary>Dismissed ({dismissed.length})</summary><ul className="assumption-list">{dismissed.map(a =>
      <li key={a.id}><p>{a.statement}</p>
        <button className="link" onClick={() => void change(() => library.setAssumptionStatus(token, a.id, 'PROPOSED'), 'Statement restored.')}>Restore</button>
      </li>)}</ul></details>}
  </section>
}

const OWN_ADDED = 'Statement added at no AI cost. Choose Watch… to approve its search words and start watching.'

/** The owner's own statement for one document: no AI call. A quote, if given, must be the document's own words. */
export function OwnStatementForm({ token, documentId, initial, onAdded, onCancel, onFailed }: {
  token: string; documentId: string; initial?: { statement: string; quote: string }
  onAdded: (value: DocumentAssumptions) => void; onCancel: () => void; onFailed: (cause: unknown) => void
}) {
  const [statement, setStatement] = useState(initial?.statement ?? '')
  const [quote, setQuote] = useState(initial?.quote ?? '')
  const [kind, setKind] = useState<StatementKind>('ASSUMPTION')
  const [words, setWords] = useState<string[]>([''])
  const [saving, setSaving] = useState(false)
  const ready = statement.trim().length > 0 && words.length > 0 && words.every(w => w.trim().length >= 3)
  async function submit(event: FormEvent) {
    event.preventDefault()
    setSaving(true)
    try {
      onAdded(await library.addOwnStatement(token, documentId, {
        statement: statement.trim(), kind, queries: words.map(w => w.trim()),
        ...(quote.trim() ? { quote: quote.trim() } : {}),
      }))
    } catch (cause) { onFailed(cause) } finally { setSaving(false) }
  }
  return <form className="assumption-words own-statement" onSubmit={event => void submit(event)}>
    <label>Statement to watch
      <textarea maxLength={400} rows={2} value={statement} onChange={event => setStatement(event.target.value)} /></label>
    <label>Type
      <select value={kind} onChange={event => setKind(event.target.value as StatementKind)}>
        {(Object.keys(kindText) as StatementKind[]).map(k => <option key={k} value={k}>{kindText[k]}</option>)}
      </select></label>
    <label>Words from the document (optional)
      <input maxLength={300} value={quote} onChange={event => setQuote(event.target.value)} /></label>
    <p className="note">If you add words from the document, PIB checks they really are in it and shows where.</p>
    <p>Search words PIB will follow. Write general topics, without names from your document.</p>
    {words.map((w, i) => <div key={i} className="assumption-word">
      <input aria-label={`Own search words ${i + 1}`} maxLength={100} value={w}
        onChange={event => setWords(words.map((v, j) => j === i ? event.target.value : v))} />
      {words.length > 1 && <button type="button" className="link" onClick={() => setWords(words.filter((_, j) => j !== i))}>Remove</button>}
    </div>)}
    {words.length < 3 && <button type="button" className="link" onClick={() => setWords([...words, ''])}>Add search words</button>}
    <p className="note">Adding the statement costs nothing. You approve the search words and timing before anything is watched.</p>
    <div className="assumption-actions">
      <button disabled={saving || !ready}>{saving ? 'Adding…' : 'Add statement'}</button>
      <button type="button" className="quiet" onClick={onCancel}>Cancel</button>
    </div>
  </form>
}

const tomorrow = () => new Date(Date.now() + 86_400_000).toISOString().slice(0, 10)
const day = (iso: string) => new Date(`${iso}T00:00:00`).toLocaleDateString()

function AssumptionItem({ token, assumption: a, full, estimate, onFailed, change }: {
  token: string; assumption: Assumption; full: boolean; estimate: number | null; onFailed: (cause: unknown) => void
  change: (work: () => Promise<unknown>, done: string) => Promise<void>
}) {
  const [editing, setEditing] = useState(false)
  const [words, setWords] = useState<SearchWords[]>(a.proposed_queries)
  const [checking, setChecking] = useState(false)
  const [search, setSearch] = useState<SearchCadence>('WEEKLY')
  const [compare, setCompare] = useState<CompareCadence>('IMMEDIATE')
  const [until, setUntil] = useState('')
  const flagged = words.some(w => w.flags.length)
  const blank = words.some(w => w.text.trim().length < 3)
  async function screen() {
    setChecking(true)
    try { setWords((await library.screenWords(token, a.id, words.map(w => w.text))).queries) }
    catch (cause) { onFailed(cause) } finally { setChecking(false) }
  }
  return <li className={`assumption${a.latest_check?.challenged ? ' challenged' : ''}`}>
    <p><span className="library-badge">{kindText[a.kind]}</span>{a.origin === 'OWNER' && <span className="library-badge">Yours</span>} {a.statement}</p>
    {a.quote ? <blockquote className="utterance">“{a.quote}”{a.location && <small className="note"> {a.location}</small>}</blockquote>
      : <p className="note">Your own statement, not linked to words in the document.</p>}
    {a.status === 'WATCHED' && <WatchedControls token={token} assumption={a} estimate={estimate} change={change} />}
    {a.status === 'PROPOSED' && !editing && <div className="assumption-actions">
      <button disabled={full} onClick={() => { setWords(a.proposed_queries); setEditing(true) }}>Watch…</button>
      <button className="quiet" onClick={() => void change(() => library.setAssumptionStatus(token, a.id, 'DISMISSED'), 'Statement dismissed.')}>Dismiss</button>
      {full && <small className="note">You are watching the most statements allowed. Stop watching one first.</small>}
    </div>}
    {a.status === 'PROPOSED' && editing && <form className="assumption-words" onSubmit={event => {
      event.preventDefault()
      void change(() => library.watch(token, a.id, {
        queries: words.map(w => w.text.trim()), search_cadence: search, compare_cadence: compare,
        ...(until ? { watch_until: until } : {}),
      }),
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
      <div className="assumption-settings">
        <label>How often to search
          <select value={search} onChange={event => setSearch(event.target.value as SearchCadence)}>
            {(Object.keys(searchCadenceText) as SearchCadence[]).map(k => <option key={k} value={k}>{searchCadenceText[k]}</option>)}
          </select></label>
        <label>How often to compare
          <select value={compare} onChange={event => setCompare(event.target.value as CompareCadence)}>
            {(Object.keys(compareCadenceText) as CompareCadence[]).map(k => <option key={k} value={k}>{compareCadenceText[k]}</option>)}
          </select></label>
        <label>Stop watching after (optional)
          <input type="date" min={tomorrow()} value={until} onChange={event => setUntil(event.target.value)} /></label>
      </div>
      <p className="note">Searching less often means fewer briefs. Comparing the newest brief once a day or week uses fewer AI calls than comparing every brief.</p>
      <div className="assumption-actions">
        <button type="button" className="quiet" disabled={checking || blank} onClick={() => void screen()}>{checking ? 'Checking…' : 'Check words'}</button>
        <button disabled={flagged || blank || !words.length}>Approve and watch</button>
        <button type="button" className="quiet" onClick={() => setEditing(false)}>Cancel</button>
      </div>
    </form>}
  </li>
}

function WatchedControls({ token, assumption: a, estimate, change }: {
  token: string; assumption: Assumption; estimate: number | null
  change: (work: () => Promise<unknown>, done: string) => Promise<void>
}) {
  const [confirming, setConfirming] = useState(false)
  const [until, setUntil] = useState(a.watch_until ?? '')
  const state = a.ended ? `Ended on ${day(a.watch_until ?? '')}` : a.paused ? 'Paused' : null
  return <>
    <p className="note">Watched with: {a.approved_queries?.join('; ')}
      {a.search_cadence && ` · searched ${searchCadenceText[a.search_cadence].toLowerCase()}`}
      {' · '}{a.checks === 1 ? '1 brief checked' : `${a.checks} briefs checked`}
      {a.watch_until && !a.ended && ` · until ${day(a.watch_until)}`}</p>
    {state && <p className="note"><strong>{state}.</strong> New briefs are not compared.</p>}
    {a.latest_check && <CheckNote check={a.latest_check} />}
    <div className="assumption-settings">
      <label>How often to compare
        <select value={a.compare_cadence} onChange={event => void change(() => library.watchSettings(token, a.id,
          { compare_cadence: event.target.value as CompareCadence }), 'Comparison timing saved.')}>
          {(Object.keys(compareCadenceText) as CompareCadence[]).map(k => <option key={k} value={k}>{compareCadenceText[k]}</option>)}
        </select></label>
      <label>Stop watching after
        <input type="date" min={tomorrow()} value={until} onChange={event => setUntil(event.target.value)}
          onBlur={() => { if (until !== (a.watch_until ?? '')) void change(() => library.watchSettings(token, a.id,
            { watch_until: until || null }), until ? 'End date saved.' : 'End date removed.') }} /></label>
    </div>
    <div className="assumption-actions">
      <button className="quiet" onClick={() => void change(() => library.watchSettings(token, a.id, { paused: !a.paused }),
        a.paused ? 'Resumed. Only the newest brief published while paused will be compared.' : 'Paused.')}>
        {a.paused ? 'Resume' : 'Pause'}</button>
      {!confirming ? <button className="quiet" onClick={() => setConfirming(true)}>Check now</button> :
        <span role="group" aria-label="Confirm check now" className="assumption-confirm">
          <span>Compare the newest brief now? This uses one AI call{estimate !== null ? `, about ${usd(estimate)} at most` : ''}.</span>
          <button onClick={() => { setConfirming(false); void change(async () => {
            const result = await library.checkNow(token, a.id)
            if (result.outcome !== 'COMPARED') throw new LibraryError(409, result.outcome, checkOutcomeText[result.outcome])
          }, checkOutcomeText.COMPARED) }}>Compare now</button>
          <button className="quiet" onClick={() => setConfirming(false)}>Cancel</button>
        </span>}
      <button className="link" onClick={() => void change(() => library.unwatch(token, a.id),
        'Stopped watching. The followed item stays until you remove it.')}>Stop watching</button>
    </div>
  </>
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
  async function prefer(changes: Partial<WatchList['preferences']>) {
    try {
      const preferences = await library.setWatchPreferences(token, changes)
      setValue(current => current && { ...current, preferences })
    } catch (cause) { failed(cause) }
  }
  if (!value?.watched) return null
  return <details className="assumption-watch" open={value.challenged > 0}>
    <summary>Assumption Watch: {value.challenged
      ? `${value.challenged} of ${value.watched} watched statements challenged`
      : `${value.watched} statement${value.watched === 1 ? '' : 's'} watched, none challenged`}</summary>
    <p className="note">{value.label}</p>
    <div className="assumption-settings">
      <label className="library-check"><input type="checkbox" checked={value.preferences.paused_all}
        onChange={event => void prefer({ paused_all: event.target.checked })} />Pause all comparisons</label>
      <label className="library-check"><input type="checkbox" checked={value.preferences.alert_only_challenged}
        onChange={event => void prefer({ alert_only_challenged: event.target.checked })} />Beside briefs, show only challenges</label>
    </div>
    <p className="note">This month: {usd(value.monthly.used_usd)} of {usd(value.monthly.max_usd)} used for comparisons.</p>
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
  const [all, setAll] = useState(false)
  if (!value?.checks.length) return null
  const challenged = value.checks.filter(c => c.challenged).length
  const hidden = value.alert_only_challenged && !all ? value.checks.length - challenged : 0
  const shown = hidden ? value.checks.filter(c => c.challenged) : value.checks
  if (!shown.length) return <p className="note brief-assumption-quiet">
    This brief supports {hidden === 1 ? 'a statement' : `${hidden} statements`} in your documents.{' '}
    <button className="link" onClick={() => setAll(true)}>Show</button></p>
  return <aside className="brief-assumption-checks" aria-label="Checks of your documents">
    <h3>{challenged ? `This brief may challenge ${challenged === 1 ? 'a statement' : `${challenged} statements`} in your documents`
      : 'This brief relates to statements in your documents'}</h3>
    <p className="note">{value.label}</p>
    <ul>{shown.map(c => <li key={c.assumption_id} className={c.challenged ? 'challenged' : ''}>
      <p><strong>{verdictText[c.verdict]}:</strong> {c.statement} <small className="note">({c.document_title}{c.location ? `, ${c.location}` : ''})</small></p>
      {c.explanation && <p>{c.explanation}</p>}
      {c.finding_quote && <blockquote className="utterance">Brief: “{c.finding_quote}”</blockquote>}
    </li>)}</ul>
    {hidden > 0 && <button className="link" onClick={() => setAll(true)}>Show {hidden} supporting {hidden === 1 ? 'result' : 'results'}</button>}
  </aside>
}

// Admin: the monthly cap on comparisons, inside the Ask My Knowledge limit.
export function WatchLimitControl({ token, onFailed }: { token: string; onFailed: (cause: unknown) => void }) {
  const [limit, setLimit] = useState<WatchLimit | null>(null)
  const [dollars, setDollars] = useState('')
  const [message, setMessage] = useState('')
  const [saving, setSaving] = useState(false)
  useEffect(() => {
    void library.watchLimit(token).then(value => { setLimit(value); setDollars(String(value.max_usd_month)) })
      .catch(cause => { if (!(cause instanceof LibraryError && cause.status === 404)) onFailed(cause) })
  }, [token, onFailed])
  async function save(event: FormEvent) {
    event.preventDefault()
    if (!limit) return
    const amount = Number(dollars)
    if (!Number.isFinite(amount) || amount < 0) { setMessage('Enter a dollar amount of 0 or more.'); return }
    setSaving(true); setMessage('')
    try { setLimit(await library.changeWatchLimit(token, Math.round(amount * 100) / 100, limit.version)); setMessage('Monthly limit saved.') }
    catch (cause) { if (cause instanceof LibraryError && cause.status !== 401) setMessage(cause.message); else onFailed(cause) }
    finally { setSaving(false) }
  }
  if (!limit) return null
  return <form className="library-limit" onSubmit={event => void save(event)} aria-label="Assumption Watch monthly limit">
    <h2>Assumption Watch monthly limit</h2>
    <p className="note">{limit.note}</p>
    <div className="library-limit-fields">
      <label>Dollars per month<input type="number" min={0} step={0.01} value={dollars} onChange={event => setDollars(event.target.value)} /></label>
    </div>
    <p className="note">Used this month: {usd(limit.used_usd_month)}{limit.check_estimate_usd !== null && ` · about ${usd(limit.check_estimate_usd)} at most per comparison`}</p>
    {message && <p role="status">{message}</p>}
    <div className="library-actions"><button disabled={saving}>{saving ? 'Saving…' : 'Save monthly limit'}</button></div>
  </form>
}
