import { useEffect, useRef, useState } from 'react'
import type { FormEvent, KeyboardEvent } from 'react'
import { flagText, library } from './api'
import type { Assumption, CompareCadence, SearchCadence, SearchWords, StatementKind } from './api'
import { Icon, Messages, compareText, kindText, useAction, useToken } from './shared'

// One-step Watch. For a statement PIB found (or one already added) it approves search words and timing.
// For a new statement of the owner's own (typed, or a cited answer sentence) it first adds it at no AI cost,
// then watches it. Search words are screened by the server before watching; flagged words block the watch.

export type WatchTarget =
  | { kind: 'existing'; assumption: Assumption }
  | { kind: 'new'; documentId: string; documentTitle: string; statement: string; quote?: string; location?: string | null; fromAnswer?: boolean }

const OFTEN: { value: SearchCadence; label: string }[] = [{ value: 'DAILY', label: 'Daily' }, { value: 'WEEKLY', label: 'Weekly' }, { value: 'MONTHLY', label: 'Monthly' }]
const tomorrow = () => new Date(Date.now() + 86_400_000).toISOString().slice(0, 10)

export function WatchDialog({ target, onClose, onWatched }: {
  target: WatchTarget; onClose: () => void; onWatched: (message: string) => void
}) {
  const token = useToken()
  const action = useAction()
  const [current, setCurrent] = useState<WatchTarget>(target)
  const existing = current.kind === 'existing' ? current.assumption : null
  const [statement, setStatement] = useState(existing?.statement ?? (target.kind === 'new' ? target.statement : ''))
  const [quote, setQuote] = useState(target.kind === 'new' ? target.quote ?? '' : '')
  const [kind, setKind] = useState<StatementKind>(existing?.kind ?? 'ASSUMPTION')
  const [words, setWords] = useState<SearchWords[]>(existing?.proposed_queries ?? [])
  const [draft, setDraft] = useState('')
  const [often, setOften] = useState<SearchCadence>('WEEKLY')
  const [compare, setCompare] = useState<CompareCadence>('IMMEDIATE')
  const [until, setUntil] = useState('')
  const first = useRef<HTMLTextAreaElement>(null)
  useEffect(() => { first.current?.focus() }, [])

  const title = existing?.document_title ?? (target.kind === 'new' ? target.documentTitle : '')
  const shownQuote = existing ? existing.quote : target.kind === 'new' && target.fromAnswer ? target.quote : null
  const location = existing ? existing.location : target.kind === 'new' ? target.location : null
  const pending = draft.trim()
  const all = pending.length >= 3 && words.length < 3 && !words.some(w => w.text === pending) ? [...words, { text: pending, flags: [] }] : words
  const flagged = all.some(w => w.flags.length)
  const ready = statement.trim().length > 0 && all.length > 0 && all.every(w => w.text.trim().length >= 3) && !flagged

  function addWord() {
    if (pending.length < 3 || words.length >= 3 || words.some(w => w.text === pending)) return
    setWords([...words, { text: pending, flags: [] }]); setDraft('')
  }
  function onWordKey(event: KeyboardEvent<HTMLInputElement>) {
    if (event.key === 'Enter') { event.preventDefault(); addWord() }
  }

  async function submit(event: FormEvent) {
    event.preventDefault()
    if (!ready || action.busy) return
    const queries = all.map(w => w.text.trim())
    setWords(all); setDraft('')
    let watched = existing
    if (current.kind === 'new') {
      // Adding costs nothing; afterwards the dialog works on the added statement, so a retry cannot add it twice.
      const value = await action.run(() => library.addOwnStatement(token, current.documentId, {
        statement: statement.trim(), kind, queries, ...(quote.trim() ? { quote: quote.trim() } : {}),
      }))
      if (!value) return
      const added = value.assumptions.find(a => a.origin === 'OWNER' && a.status === 'PROPOSED'
        && a.statement.toLowerCase() === statement.trim().toLowerCase())
      if (!added) { action.setError('The statement was added, but could not be found. Open the document to watch it.'); return }
      watched = added
      setCurrent({ kind: 'existing', assumption: added })
    }
    if (!watched) return
    const screened = await action.run(() => library.screenWords(token, watched.id, queries))
    if (!screened) return
    if (screened.queries.some(q => q.flags.length)) {
      setWords(screened.queries)
      action.setError('Some search words may reveal private details from your document. Change or remove the highlighted words.')
      return
    }
    const done = await action.run(() => library.watch(token, watched.id, {
      queries, search_cadence: often, compare_cadence: compare, ...(until ? { watch_until: until } : {}),
    }))
    if (done) onWatched('Watching. PIB follows your search words as a new request; if it asks you a question, answer it under My requests.')
  }

  return <div className="lib-overlay" onKeyDown={e => { if (e.key === 'Escape') onClose() }}>
    <form className="lib-dialog" role="dialog" aria-modal="true" aria-labelledby="watch-h" onSubmit={e => void submit(e)}>
      <div className="lib-dialog-head">
        <h2 id="watch-h">Watch this statement</h2>
        <button type="button" className="quiet lib-icon" aria-label="Close" onClick={onClose}><Icon.close /></button>
      </div>
      <div className="lib-dialog-body">
        <div>
          <label htmlFor="watch-statement">Statement</label>
          <textarea id="watch-statement" ref={first} rows={2} maxLength={400} value={statement}
            readOnly={!!existing} onChange={e => setStatement(e.target.value)} />
          <p className="note lib-tight">From {title}{location ? `, ${location}` : ''}
            {shownQuote ? <> · “{shownQuote.length > 160 ? `${shownQuote.slice(0, 160)}…` : shownQuote}”</> : existing && !existing.quote ? ' · your own statement' : ''}</p>
        </div>

        <div>
          <span className="lib-label" id="watch-words">PIB will look for news about</span>
          <div className="lib-words" role="group" aria-labelledby="watch-words">
            {words.map((w, i) => <span key={`${w.text}-${i}`} className={`lib-word${w.flags.length ? ' flagged' : ''}`}>
              {w.text}
              <button type="button" className="lib-word-x" aria-label={`Remove ${w.text}`} onClick={() => setWords(words.filter((_, j) => j !== i))}><Icon.close /></button>
            </span>)}
            {words.length < 3 && <input className="lib-word-input" aria-label="Add search words" maxLength={100} value={draft}
              placeholder={words.length ? 'Add more words' : 'A general topic, e.g. EU data breach reporting rules'}
              onChange={e => setDraft(e.target.value)} onKeyDown={onWordKey} onBlur={addWord} />}
          </div>
          {words.filter(w => w.flags.length).map(w => <p key={w.text} className="lib-flag" role="alert">
            “{w.text}” {w.flags.map(f => flagText[f] ?? 'may reveal private details').join(', ')}.</p>)}
          <p className="note lib-tight lib-private"><Icon.lock /><span>Only these words are used to search. Your document stays private.</span></p>
        </div>

        <div>
          <span className="lib-label" id="watch-often">Check for news</span>
          <div className="lib-seg" role="group" aria-labelledby="watch-often">
            {OFTEN.map(o => <button key={o.value} type="button" aria-pressed={often === o.value} onClick={() => setOften(o.value)}>{o.label}</button>)}
          </div>
          <p className="note lib-tight">Each new brief is compared with your statement, using one AI call.</p>
        </div>

        <details className="lib-more">
          <summary>More options</summary>
          <label htmlFor="watch-compare">Compare</label>
          <select id="watch-compare" value={compare} onChange={e => setCompare(e.target.value as CompareCadence)}>
            {(Object.keys(compareText) as CompareCadence[]).map(k => <option key={k} value={k}>{compareText[k]}</option>)}
          </select>
          <label htmlFor="watch-until">Stop watching on (optional)</label>
          <input id="watch-until" type="date" min={tomorrow()} value={until} onChange={e => setUntil(e.target.value)} />
          {current.kind === 'new' && <>
            <label htmlFor="watch-kind">Type</label>
            <select id="watch-kind" value={kind} onChange={e => setKind(e.target.value as StatementKind)}>
              {(Object.keys(kindText) as StatementKind[]).map(k => <option key={k} value={k}>{kindText[k]}</option>)}
            </select>
            {!current.fromAnswer && <>
              <label htmlFor="watch-quote">Words from the document (optional)</label>
              <input id="watch-quote" maxLength={300} value={quote} onChange={e => setQuote(e.target.value)} />
              <p className="note lib-tight">PIB checks these words really are in the document.</p>
            </>}
          </>}
        </details>
        <Messages error={action.error} notice="" />
      </div>
      <div className="lib-dialog-foot">
        <button type="button" className="quiet" onClick={onClose}>Cancel</button>
        <button disabled={!ready || action.busy}>{action.busy ? 'Starting…' : 'Start watching'}</button>
      </div>
    </form>
  </div>
}
