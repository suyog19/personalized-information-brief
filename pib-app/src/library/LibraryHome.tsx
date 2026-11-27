import { useRef, useState } from 'react'
import type { DragEvent, FormEvent } from 'react'
import { routeHref, useAuth } from '../hooks'
import { Badge, Callout } from '../components/ui'
import { ACCEPT, documentFailureText, library, size, when } from './api'
import type { LibraryDocument, LibraryOverview, Scope, WatchList } from './api'
import { LibraryLimits } from './Limits'
import { Icon, Messages, useAction, useLibraryLoad, useToken, watchStatus } from './shared'

const POLL_MS = 3000
const RECENT = 5

const busyDoc = (d: LibraryDocument) => d.latest.status === 'PENDING' || d.latest.status === 'PROCESSING'

/** My documents: ask, see what needs review, and manage documents, all from one page. */
export function LibraryHome({ go }: { go: (url: string) => void }) {
  const token = useToken()
  const { capabilities } = useAuth()
  const action = useAction()
  const overview = useLibraryLoad<LibraryOverview>(signal => library.overview(token, signal), [token],
    value => value.documents.some(busyDoc) ? POLL_MS : false)
  const history = useLibraryLoad(signal => library.history(token, signal), [token])
  const watched = overview.data?.assumption_watch?.watched ?? 0
  const watchList = useLibraryLoad<WatchList | null>(signal => watched ? library.watchList(token, signal) : Promise.resolve(null), [token, watched])
  const [question, setQuestion] = useState('')
  const [scope, setScope] = useState('')
  const [filter, setFilter] = useState('')
  const [asking, setAsking] = useState(false)
  const [uploads, setUploads] = useState<{ name: string; state: 'uploading' | 'done' | 'failed'; message?: string }[]>([])
  const [dragging, setDragging] = useState(false)
  const [allRecent, setAllRecent] = useState(false)
  const [naming, setNaming] = useState<'' | 'new' | 'rename'>('')
  const [name, setName] = useState('')
  const [confirmDelete, setConfirmDelete] = useState(false)
  const file = useRef<HTMLInputElement>(null)

  const data = overview.data
  const collections = data?.collections ?? []
  const ready = data?.documents.filter(d => d.searchable).length ?? 0
  const selected = collections.find(c => c.id === filter)
  const documents = (data?.documents ?? []).filter(d => !filter || d.collections.includes(filter))
  const challenged = data?.assumption_watch?.challenged ?? 0
  const review = watchList.data?.assumptions.find(a => a.latest_check?.challenged)
  const top = [...(watchList.data?.assumptions ?? [])].sort((a, b) => Number(!!b.latest_check?.challenged) - Number(!!a.latest_check?.challenged)).slice(0, 3)
  const recent = allRecent ? history.data?.answers ?? [] : (history.data?.answers ?? []).slice(0, RECENT)

  async function ask(event: FormEvent) {
    event.preventDefault()
    const text = question.trim()
    if (!text || asking) return
    setAsking(true)
    const scoped: Scope = scope ? { collection_id: scope } : {}
    const answer = await action.run(() => library.ask(token, text, scoped))
    setAsking(false)
    if (answer) go(`/documents/answers/${answer.id}`)
  }

  async function upload(files: File[]) {
    if (!files.length) return
    action.setError(''); action.setNotice('')
    setUploads(files.map(f => ({ name: f.name, state: 'uploading' })))
    for (const [index, f] of files.entries()) {
      const done = await action.run(() => library.upload(token, f, filter || undefined))
      setUploads(current => current.map((item, i) => i === index ? { ...item, state: done ? 'done' : 'failed' } : item))
      overview.reload()
    }
  }

  async function saveName(event: FormEvent) {
    event.preventDefault()
    const value = name.trim()
    if (!value) return
    const done = naming === 'new'
      ? await action.run(() => library.createCollection(token, value), `Collection “${value}” created.`)
      : selected && await action.run(() => library.renameCollection(token, selected.id, value), 'Collection renamed.')
    if (done) { setNaming(''); setName(''); overview.reload() }
  }

  async function removeCollection() {
    if (!selected) return
    const done = await action.run(async () => { await library.removeCollection(token, selected.id); return true }, 'Collection deleted. Its documents are kept.')
    if (done) { setFilter(''); setConfirmDelete(false); overview.reload() }
  }

  const open = (path: string) => (e: { preventDefault: () => void }) => { e.preventDefault(); go(path) }

  return <div className="lib">
    <div className="lib-head">
      <h1 tabIndex={-1}>My documents</h1>
      <p className="lib-sub">Ask questions about files you upload. Every answer quotes the passage it comes from.</p>
    </div>
    {capabilities.issue && <Callout tone="caution" role="status"><p style={{ margin: 0 }}>{capabilities.issue}</p></Callout>}

    <form className="card lib-ask" onSubmit={e => void ask(e)} aria-busy={asking}>
      <label htmlFor="lib-question">Ask your documents</label>
      <div className="lib-ask-row">
        <input id="lib-question" maxLength={1000} value={question} disabled={asking}
          placeholder="For example: how quickly must a data breach be reported?" onChange={e => setQuestion(e.target.value)} />
        <select aria-label="Search in" value={scope} disabled={asking} onChange={e => setScope(e.target.value)}>
          <option value="">All documents</option>
          {collections.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
        </select>
        <button disabled={asking || !question.trim() || !ready}>{asking ? 'Answering…' : 'Ask'}</button>
      </div>
      {asking ? <p role="status" className="note lib-tight">Searching your documents, writing an answer and checking every sentence against its source…</p>
        : <p className="note lib-tight">
          {data && !ready ? 'Upload a document and wait until it is ready to ask questions. ' : ''}
          {data?.answers ? `About ${data.answers.approximate_questions_left} questions left. ` : ''}Your documents are never sent to web search.</p>}
    </form>

    <Messages error={action.error} notice={action.notice} />

    {challenged > 0 && <a className="lib-attention" href={routeHref('/documents/watching')} onClick={open('/documents/watching')}>
      <Badge tone="caution">Needs review</Badge>
      <span>{challenged === 1 && review ? <><strong>A new brief may change a statement you watch:</strong> “{review.statement}”</>
        : <strong>New briefs may change {challenged} statements you watch.</strong>}</span>
      <span className="lib-attention-go">Review →</span>
    </a>}

    <div className="lib-columns">
      <section className={`card lib-docs${dragging ? ' dragging' : ''}`} aria-labelledby="lib-docs-h"
        onDragOver={(e: DragEvent) => { e.preventDefault(); setDragging(true) }} onDragLeave={() => setDragging(false)}
        onDrop={(e: DragEvent) => { e.preventDefault(); setDragging(false); void upload(Array.from(e.dataTransfer.files)) }}>
        <div className="lib-docs-head">
          <h2 id="lib-docs-h">Documents {data && <span className="note">· {data.documents.length}</span>}</h2>
          <button className="quiet" onClick={() => { setNaming('new'); setName('') }}>New collection</button>
          <button onClick={() => file.current?.click()}><Icon.upload />Upload</button>
          <input ref={file} type="file" multiple accept={ACCEPT} hidden aria-label="Choose files to upload"
            onChange={e => { void upload(Array.from(e.target.files ?? [])); e.target.value = '' }} />
        </div>

        {naming && <form className="lib-inline" onSubmit={e => void saveName(e)}>
          <input aria-label="Collection name" autoFocus maxLength={120} value={name} placeholder="For example: Compliance" onChange={e => setName(e.target.value)} />
          <button disabled={!name.trim() || action.busy}>{naming === 'new' ? 'Create' : 'Rename'}</button>
          <button type="button" className="quiet" onClick={() => setNaming('')}>Cancel</button>
        </form>}

        {!!collections.length && <div className="lib-chips" role="group" aria-label="Show">
          <button className={`lib-chip${filter ? '' : ' on'}`} aria-pressed={!filter} onClick={() => { setFilter(''); setConfirmDelete(false) }}>All</button>
          {collections.map(c => <button key={c.id} className={`lib-chip${filter === c.id ? ' on' : ''}`} aria-pressed={filter === c.id}
            onClick={() => { setFilter(c.id); setConfirmDelete(false) }}>{c.name} · {c.documents}</button>)}
        </div>}
        {selected && <div className="lib-collection-bar">
          <span className="note">Uploads go into “{selected.name}”.</span>
          <button className="quiet" onClick={() => { setNaming('rename'); setName(selected.name) }}>Rename</button>
          {!confirmDelete ? <button className="quiet" onClick={() => setConfirmDelete(true)}>Delete collection</button>
            : <span role="group" aria-label="Confirm collection deletion" className="lib-confirm">Delete “{selected.name}”? Documents are kept.
              <button className="danger" onClick={() => void removeCollection()}>Delete</button><button className="quiet" onClick={() => setConfirmDelete(false)}>Keep it</button></span>}
        </div>}

        {!!uploads.length && <ul className="lib-uploads" aria-live="polite">{uploads.map((u, i) => <li key={i}>
          {u.name}: {u.state === 'uploading' ? 'uploading…' : u.state === 'done' ? 'uploaded, reading it now' : 'not uploaded'}</li>)}</ul>}

        {overview.loading && <p role="status" className="lib-pad">Loading your documents…</p>}
        {overview.error && <div className="lib-pad"><Messages error={overview.error} notice="" /><button className="outline" onClick={overview.reload}>Try again</button></div>}
        {data && !data.documents.length && <p className="lib-pad">Upload your first document to start asking questions. Nothing is sent to an AI until you ask.</p>}
        {data && !!data.documents.length && !documents.length && <p className="lib-pad">No documents in this collection yet.</p>}
        <ul className="lib-rows">{documents.map(d => <li key={d.id}>
          <a className="lib-row" href={routeHref(`/documents/${d.id}`)} onClick={open(`/documents/${d.id}`)}>
            <span className={`lib-doc-icon${d.latest.status === 'READY' ? '' : ' muted'}`}><Icon.doc /></span>
            <span className="lib-row-main"><strong>{d.title}</strong>
              <small>{d.latest.status === 'FAILED' ? documentFailureText[d.latest.failure_code ?? ''] ?? 'The file could not be processed.'
                : `${d.latest.filename.split('.').pop()?.toUpperCase()} · ${d.latest.passages ?? '…'} passages · ${size(d.latest.byte_size)} · added ${when(d.created_at)}`}</small></span>
            {!!d.assumptions?.challenged && <Badge tone="caution">Review</Badge>}
            {!!d.assumptions?.watched && <Badge tone="busy">{d.assumptions.watched} watched</Badge>}
            {d.latest.status === 'READY' ? <Badge tone="ok">Ready</Badge> : d.latest.status === 'FAILED' ? <Badge tone="bad">Failed</Badge> : <Badge tone="neutral">Reading…</Badge>}
          </a></li>)}</ul>
        {data && <p className="note lib-drop">Drop PDF, Word, PowerPoint, Markdown or text files here · up to {size(data.usage.file_byte_limit)} each · {size(data.usage.bytes)} of {size(data.usage.byte_limit)} used</p>}
      </section>

      <div className="lib-side">
        <section className="card lib-pad" aria-labelledby="lib-watch-h">
          <div className="lib-side-head"><h2 id="lib-watch-h">Watching</h2>
            {watched > 0 && <a href={routeHref('/documents/watching')} onClick={open('/documents/watching')}>See all {watched}</a>}</div>
          <p className="note lib-tight">Statements from your documents that PIB checks against new briefs.</p>
          {!watched ? <p className="lib-empty">Open a document and press <strong>Watch</strong> on a statement, or on a sentence of an answer.</p>
            : <ul className="lib-watch-mini">{top.map(a => { const s = watchStatus(a); return <li key={a.id}><Badge tone={s.tone}>{s.label}</Badge><span>{a.statement}</span></li> })}</ul>}
        </section>

        <section className="card lib-pad" aria-labelledby="lib-recent-h">
          <h2 id="lib-recent-h">Recent questions</h2>
          {history.data && !history.data.answers.length && <p className="lib-empty">Questions you ask appear here.</p>}
          <ul className="lib-recent">{recent.map(a => <li key={a.id}>
            <a href={routeHref(`/documents/answers/${a.id}`)} onClick={open(`/documents/answers/${a.id}`)}>{a.question}</a>
            <small className="note">{when(a.created_at)}{' · '}
              {a.scope?.collection_id ? (collections.find(c => c.id === a.scope?.collection_id)?.name ?? 'Deleted collection')
                : a.scope?.document_ids?.length ? a.scope.document_ids.length + ' selected documents' : 'All documents'}{a.outcome === 'NOT_FOUND' ? ' · not found' : a.outcome === 'FAILED' ? ' · not answered' : ''}</small>
          </li>)}</ul>
          {(history.data?.answers.length ?? 0) > RECENT && <button className="quiet" onClick={() => setAllRecent(v => !v)}>{allRecent ? 'Show recent only' : `Show all ${history.data?.answers.length}`}</button>}
        </section>
      </div>
    </div>
    {capabilities.admin && <LibraryLimits onChanged={overview.reload} />}
  </div>
}
