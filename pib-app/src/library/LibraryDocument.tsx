import { useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { Badge } from '../components/ui'
import { ACCEPT, documentFailureText, failureText, library, size, when } from './api'
import type { Assumption, DocumentAssumptions, LibraryOverview } from './api'
import { BackLink, Icon, Messages, day, kindText, useAction, useLibraryLoad, useToken, watchStatus } from './shared'
import { WatchDialog } from './WatchDialog'
import type { WatchTarget } from './WatchDialog'

const extractionText: Record<string, string> = { ...failureText, LIBRARY_DOCUMENT_NOT_READY: 'This document is still being read.' }

/** One document: its statements to watch first, with ask and manage actions close by. */
export function LibraryDocument({ id, go }: { id: string; go: (url: string) => void }) {
  const token = useToken()
  const action = useAction()
  const overview = useLibraryLoad<LibraryOverview>(signal => library.overview(token, signal), [token],
    value => value.documents.some(d => d.id === id && (d.latest.status === 'PENDING' || d.latest.status === 'PROCESSING')) ? 3000 : false)
  const doc = overview.data?.documents.find(d => d.id === id)
  const ready = doc?.latest.status === 'READY'
  const statements = useLibraryLoad<DocumentAssumptions>(signal => library.assumptions(token, id, signal), [token, id, ready])
  const [watch, setWatch] = useState<WatchTarget | null>(null)
  const [managing, setManaging] = useState<'' | 'menu' | 'rename' | 'delete'>('')
  const [title, setTitle] = useState('')
  const [question, setQuestion] = useState('')
  const [asking, setAsking] = useState(false)
  const replaceInput = useRef<HTMLInputElement>(null)

  const value = statements.data
  const shown = value?.assumptions.filter(a => a.status !== 'DISMISSED') ?? []
  const dismissed = value?.assumptions.filter(a => a.status === 'DISMISSED') ?? []
  const full = !!value && value.watched_total >= value.watch_limit
  const extraction = value?.extraction

  async function change<T>(work: () => Promise<T>, done: string) {
    const result = await action.run(async () => { await work(); return true }, done)
    if (result) { statements.reload(); overview.reload() }
  }
  async function find() {
    const next = await action.run(() => library.extractAssumptions(token, id))
    if (next) { statements.setData(next); overview.reload() }
  }
  async function ask(event: FormEvent) {
    event.preventDefault()
    if (!question.trim() || asking) return
    setAsking(true)
    const answer = await action.run(() => library.ask(token, question.trim(), { document_ids: [id] }))
    setAsking(false)
    if (answer) go(`/documents/answers/${answer.id}`)
  }
  async function rename(event: FormEvent) {
    event.preventDefault()
    if (title.trim()) { await change(() => library.rename(token, id, title.trim()), 'Renamed.'); setManaging('') }
  }
  async function replace(file: File | undefined) {
    if (file) { await change(() => library.replace(token, id, file), 'New version uploaded. PIB is reading it now.'); setManaging('') }
  }
  async function remove() {
    const done = await action.run(async () => { await library.remove(token, id); return true })
    if (done) go('/documents')
  }

  if (overview.error) return <div className="lib"><BackLink go={go} /><Messages error={overview.error} notice="" /></div>
  if (!overview.data) return <div className="lib"><BackLink go={go} /><p role="status">Loading the document…</p></div>
  if (!doc) return <div className="lib"><BackLink go={go} /><p>This document is no longer in your library.</p></div>
  const collections = overview.data.collections

  return <div className="lib lib-narrow">
    <BackLink go={go} />
    <div className="lib-doc-head">
      <div className="lib-row-main">
        <h1 tabIndex={-1}>{doc.title}</h1>
        <p className="note lib-tight">{doc.latest.filename} · {doc.latest.passages ?? '…'} passages · {size(doc.latest.byte_size)} · added {when(doc.created_at)}
          {doc.collections.length ? ` · in ${doc.collections.map(c => collections.find(x => x.id === c)?.name).filter(Boolean).join(', ')}` : ''}</p>
      </div>
      {doc.latest.status === 'READY' ? <Badge tone="ok">Ready</Badge> : doc.latest.status === 'FAILED' ? <Badge tone="bad">Failed</Badge> : <Badge tone="neutral">Reading…</Badge>}
      <button className="outline" aria-expanded={!!managing} onClick={() => setManaging(managing ? '' : 'menu')}>Manage</button>
    </div>
    {doc.latest.status === 'FAILED' && <div className="callout bad"><p style={{ margin: 0 }}>{documentFailureText[doc.latest.failure_code ?? ''] ?? 'The file could not be processed.'}</p></div>}

    {managing && <div className="card lib-pad lib-manage">
      {managing === 'menu' && <div className="toolbar">
        <button className="quiet" onClick={() => { setTitle(doc.title); setManaging('rename') }}>Rename</button>
        <button className="quiet" onClick={() => replaceInput.current?.click()}>Replace file</button>
        <button className="quiet" onClick={() => setManaging('delete')}>Delete document</button>
        <input ref={replaceInput} type="file" accept={ACCEPT} hidden aria-label="Choose a replacement file" onChange={e => { void replace(e.target.files?.[0]); e.target.value = '' }} />
      </div>}
      {managing === 'menu' && !!collections.length && <fieldset className="lib-fieldset"><legend>Collections</legend>
        {collections.map(c => <label key={c.id} className="lib-check"><input type="checkbox" checked={doc.collections.includes(c.id)}
          onChange={e => void change(() => library.setMember(token, c.id, id, e.target.checked), e.target.checked ? `Added to “${c.name}”.` : `Removed from “${c.name}”.`)} />{c.name}</label>)}
      </fieldset>}
      {managing === 'rename' && <form className="lib-inline" onSubmit={e => void rename(e)}>
        <input aria-label="Document title" autoFocus maxLength={300} value={title} onChange={e => setTitle(e.target.value)} />
        <button disabled={!title.trim()}>Save</button><button type="button" className="quiet" onClick={() => setManaging('menu')}>Cancel</button>
      </form>}
      {managing === 'delete' && <div role="group" aria-label="Confirm document deletion" className="lib-confirm">
        Delete “{doc.title}”? Its passages and watched statements go too. Past answers keep their quotes.
        <button className="danger" onClick={() => void remove()}>Delete document</button><button className="quiet" onClick={() => setManaging('menu')}>Keep it</button>
      </div>}
    </div>}

    <Messages error={action.error} notice={action.notice} />

    {ready && <form className="card lib-ask" onSubmit={e => void ask(e)} aria-busy={asking}>
      <label htmlFor="lib-doc-question">Ask about this document</label>
      <div className="lib-ask-row">
        <input id="lib-doc-question" maxLength={1000} value={question} disabled={asking} onChange={e => setQuestion(e.target.value)} />
        <button disabled={asking || !question.trim()}>{asking ? 'Answering…' : 'Ask'}</button>
      </div>
    </form>}

    <section aria-labelledby="lib-statements-h">
      <div className="lib-section-head">
        <h2 id="lib-statements-h">Statements to watch {!!shown.length && <span className="note">· {shown.length}</span>}</h2>
        {value?.ready && <button className="outline" onClick={() => setWatch({ kind: 'new', documentId: id, documentTitle: doc.title, statement: '' })}><Icon.plus />Add your own</button>}
      </div>
      <p className="lib-sub">PIB finds statements here that depend on the outside world. <strong>Watch</strong> one and PIB tells you when a new brief supports or changes it.</p>
      {statements.loading && <p role="status">Loading statements…</p>}
      {statements.error && <Messages error={statements.error} notice="" />}
      {value && !value.ready && <p className="lib-empty">This document is still being read. Statements can be found once it is ready.</p>}
      {value?.ready && !extraction && !shown.length && <div className="card lib-pad lib-find">
        <p style={{ margin: 0 }}>PIB has not looked for statements in this document yet.</p>
        <button disabled={action.busy} onClick={() => void find()}>{action.busy ? 'Reading the document…' : 'Find statements to watch'}</button>
        <p className="note lib-tight">Uses one AI call. Nothing is watched until you choose.</p>
      </div>}
      {extraction?.outcome === 'FAILED' && <div className="callout bad" role="alert"><p style={{ margin: 0 }}>{extractionText[extraction.failure_code ?? ''] ?? 'Statements could not be found.'}</p></div>}
      {extraction?.outcome === 'NONE_FOUND' && !shown.length && <p className="lib-empty">No statements that depend on the outside world were found. You can still add your own.</p>}
      {full && <p className="note">You are watching the most statements allowed ({value?.watch_limit}). Stop watching one to watch another.</p>}

      <ul className="lib-statements">{shown.map(a => <Statement key={a.id} a={a} full={full}
        onWatch={() => setWatch({ kind: 'existing', assumption: a })}
        onView={() => go('/documents/watching')}
        onDismiss={() => void change(() => library.setAssumptionStatus(token, a.id, 'DISMISSED'), 'Marked as not relevant.')} />)}</ul>

      {!!dismissed.length && <details className="lib-dismissed"><summary>Not relevant ({dismissed.length})</summary>
        <ul>{dismissed.map(a => <li key={a.id}>{a.statement} <button className="quiet" onClick={() => void change(() => library.setAssumptionStatus(token, a.id, 'PROPOSED'), 'Statement restored.')}>Restore</button></li>)}</ul>
      </details>}
      {extraction && <p className="note">
        Found by PIB on {day(extraction.created_at)}
        {extraction.passages_read < extraction.passages_total ? `, reading the first ${extraction.passages_read} of ${extraction.passages_total} passages` : ''}
        {value && value.current_version !== null && extraction.version !== value.current_version ? ', from an earlier version of this document' : ''}.
        {' '}Only search words you approve leave your library.
        {' '}<button className="quiet lib-small" disabled={action.busy} onClick={() => void find()}>{action.busy ? 'Reading…' : 'Find again'}</button></p>}
    </section>

    {watch && <WatchDialog target={watch} onClose={() => { setWatch(null); statements.reload() }}
      onWatched={message => { setWatch(null); action.setNotice(message); statements.reload(); overview.reload() }} />}
  </div>
}

function Statement({ a, full, onWatch, onView, onDismiss }: { a: Assumption; full: boolean; onWatch: () => void; onView: () => void; onDismiss: () => void }) {
  const status = a.status === 'WATCHED' ? watchStatus(a) : null
  return <li className="card lib-statement">
    <div className="lib-row-main">
      <div className="lib-statement-tags"><span className="lib-kind">{a.origin === 'OWNER' ? 'Yours' : kindText[a.kind]}</span>
        {status && <Badge tone="busy">Watching</Badge>}
        {status && status.tone !== 'neutral' && <Badge tone={status.tone}>{status.label}</Badge>}</div>
      <p className="lib-statement-text">{a.statement}</p>
      {a.quote ? <p className="lib-quote">“{a.quote}”{a.location ? ` · ${a.location}` : ''}</p> : <p className="note lib-tight">Your own statement, not linked to words in the document.</p>}
    </div>
    <div className="lib-statement-actions">
      {a.status === 'WATCHED' ? <button className="quiet" onClick={onView}>View</button> : <>
        <button disabled={full} onClick={onWatch}>Watch</button>
        <button className="quiet" onClick={onDismiss}>{a.origin === 'OWNER' ? 'Not now' : 'Not relevant'}</button>
      </>}
    </div>
  </li>
}
