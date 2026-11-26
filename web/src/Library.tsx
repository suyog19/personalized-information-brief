import { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react'
import type { DragEvent, FormEvent, RefObject } from 'react'
import { ACCEPT, LibraryError, documentFailureText, failureText, library, size, usd, when } from './library-api'
import { DocumentAssumptions, OwnStatementForm, WatchLimitControl, WatchSummary } from './AssumptionWatch'
import type { AnswerLimit, AnswerSummary, LibraryAnswer, LibraryCollection, LibraryDocument, LibraryOverview, Scope } from './library-api'

const RECENT = 5
const POLL_MS = 3000

type Props = { token: string; onExpired: () => void; admin: boolean; simulated?: boolean }
const Expired = createContext<() => void>(() => undefined)

export function Library({ token, onExpired, admin, simulated }: Props) {
  const [overview, setOverview] = useState<LibraryOverview | null>(null)
  const [history, setHistory] = useState<AnswerSummary[] | null>(null)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [question, setQuestion] = useState('')
  const [scope, setScope] = useState('')
  const [followUp, setFollowUp] = useState<LibraryAnswer | null>(null)
  const [answer, setAnswer] = useState<LibraryAnswer | null>(null)
  const [asking, setAsking] = useState(false)
  const [uploads, setUploads] = useState<{ name: string; state: 'uploading' | 'done' | 'failed'; message?: string }[]>([])
  const [uploadTo, setUploadTo] = useState('')
  const [dragging, setDragging] = useState(false)
  const [showAll, setShowAll] = useState(false)
  const [limitOpen, setLimitOpen] = useState(false)
  const [reload, setReload] = useState(0)
  const mounted = useRef(true)
  const heading = useRef<HTMLHeadingElement>(null)
  const answerHeading = useRef<HTMLHeadingElement>(null)
  const fileInput = useRef<HTMLInputElement>(null)

  useEffect(() => { mounted.current = true; heading.current?.focus(); return () => { mounted.current = false } }, [])

  const failed = useCallback((cause: unknown) => {
    if (!mounted.current || (cause instanceof DOMException && cause.name === 'AbortError')) return
    if (cause instanceof LibraryError && cause.status === 401) { onExpired(); return }
    setError(cause instanceof LibraryError ? cause.message : 'Something went wrong. Please try again.')
  }, [onExpired])

  useEffect(() => {
    const controller = new AbortController()
    void Promise.all([library.overview(token, controller.signal), library.history(token, controller.signal)])
      .then(([value, past]) => { if (!controller.signal.aborted) { setOverview(value); setHistory(past.answers) } })
      .catch(failed)
    return () => controller.abort()
  }, [token, reload, failed])

  const processing = overview?.documents.some(d => d.latest.status === 'PENDING' || d.latest.status === 'PROCESSING')
  useEffect(() => {
    if (!processing) return
    const timer = setTimeout(() => setReload(value => value + 1), POLL_MS)
    return () => clearTimeout(timer)
  }, [processing, overview])

  async function act(work: () => Promise<unknown>, done?: string) {
    setError(''); setNotice('')
    try { await work(); if (mounted.current) { if (done) setNotice(done); setReload(value => value + 1) } }
    catch (cause) { failed(cause) }
  }

  async function upload(files: File[]) {
    if (!files.length) return
    setError(''); setNotice('')
    setUploads(files.map(file => ({ name: file.name, state: 'uploading' })))
    for (const [index, file] of files.entries()) {
      let state: 'done' | 'failed' = 'done'
      let message: string | undefined
      try { await library.upload(token, file, uploadTo || undefined) }
      catch (cause) {
        if (cause instanceof LibraryError && cause.status === 401) { onExpired(); return }
        state = 'failed'; message = cause instanceof LibraryError ? cause.message : 'Upload failed.'
      }
      if (!mounted.current) return
      setUploads(current => current.map((item, i) => i === index ? { ...item, state, message } : item))
      setReload(value => value + 1)
    }
  }

  function scopeOf(value: string): Scope { return value ? { collection_id: value } : {} }

  async function ask(event: FormEvent) {
    event.preventDefault()
    const text = question.trim()
    if (!text || asking) return
    setAsking(true); setError(''); setNotice('')
    try {
      const result = await library.ask(token, text, followUp ? followUp.scope : scopeOf(scope), followUp?.id)
      if (!mounted.current) return
      setAnswer(result); setQuestion(''); setFollowUp(null); setReload(value => value + 1)
      setTimeout(() => answerHeading.current?.focus())
    } catch (cause) { failed(cause) }
    finally { if (mounted.current) setAsking(false) }
  }

  async function open(id: string) {
    setError('')
    try { const result = await library.answer(token, id); if (mounted.current) { setAnswer(result); setTimeout(() => answerHeading.current?.focus()) } }
    catch (cause) { failed(cause) }
  }

  const collections = overview?.collections ?? []
  const collectionName = (id?: string) => collections.find(c => c.id === id)?.name
  const scopeLabel = (value?: Scope) => value?.collection_id ? (collectionName(value.collection_id) ?? 'A deleted collection')
    : value?.document_ids?.length ? `${value.document_ids.length} selected documents` : 'All documents'
  const ready = overview?.documents.filter(d => d.searchable).length ?? 0
  const recent = showAll ? history ?? [] : (history ?? []).slice(0, RECENT)

  if (!overview && error) return <section className="library">
    <h1 ref={heading} tabIndex={-1}>My documents</h1>
    <p role="alert" className="error">{error}</p>
    <button className="quiet" onClick={() => { setError(''); setReload(value => value + 1) }}>Try again</button>
  </section>

  return <Expired.Provider value={onExpired}><section className="library" aria-busy={asking}>
    <p className="eyebrow">Ask my knowledge</p>
    <div className="library-title">
      <h1 ref={heading} tabIndex={-1}>My documents</h1>
      {overview?.answers && <p className="note library-usage">
        Answers: {overview.answers.used_calls} of {overview.answers.max_calls} AI calls used ({usd(overview.answers.used_usd)} of {usd(overview.answers.max_usd)})
        {' · '}about {overview.answers.approximate_questions_left} questions left
        {admin && <> · <button className="link" onClick={() => setLimitOpen(value => !value)} aria-expanded={limitOpen}>Change limit</button></>}
      </p>}
    </div>
    {limitOpen && admin && <LimitControl token={token} onFailed={failed} onChanged={() => setReload(value => value + 1)} onClose={() => setLimitOpen(false)} />}
    {limitOpen && admin && <WatchLimitControl token={token} onFailed={failed} />}
    {simulated && <p role="status" className="note">Simulated providers: upload and search work, but AI answers are unavailable.</p>}
    {error && <p role="alert" className="error">{error}</p>}
    {notice && <p role="status">{notice}</p>}

    <form className="library-ask" onSubmit={event => void ask(event)}>
      <label htmlFor="library-question">{followUp ? 'Your follow-up question' : 'Ask a question about your documents'}</label>
      {followUp && <p className="library-followup">Following up on “{followUp.question}”
        <button type="button" className="link" onClick={() => setFollowUp(null)}>Ask a new question instead</button></p>}
      <div className="library-ask-row">
        <input id="library-question" maxLength={1000} value={question} disabled={asking}
          placeholder="What delivery penalty does the supplier contract set?" onChange={event => setQuestion(event.target.value)} />
        {!followUp && <select aria-label="Search in" value={scope} disabled={asking} onChange={event => setScope(event.target.value)}>
          <option value="">All documents</option>
          {collections.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
        </select>}
        <button disabled={asking || !question.trim() || !ready}>{asking ? 'Answering…' : 'Ask'}</button>
      </div>
      {!ready && overview && <p className="note">Upload a document and wait until it is ready to ask questions.</p>}
      {asking && <p role="status" className="note">Searching your documents, writing an answer and checking every sentence against its sources…</p>}
    </form>

    {answer && <AnswerView token={token} answer={answer} heading={answerHeading} scopeLabel={scopeLabel(answer.scope)}
      onFollowUp={() => { setFollowUp(answer); document.getElementById('library-question')?.focus() }}
      onDelete={() => void act(async () => { await library.removeAnswer(token, answer.id); setAnswer(null) }, 'Answer deleted.')} />}

    {!!history?.length && <section className="library-recent" aria-labelledby="library-recent-heading">
      <h2 id="library-recent-heading">Recent questions</h2>
      <ul className="library-rows">{recent.map(item => <li key={item.id}>
        <button className="library-row-button" onClick={() => void open(item.id)} aria-current={answer?.id === item.id || undefined}>
          <span>{item.question}</span>
          <small>{scopeLabel(item.scope)} · {item.outcome === 'NOT_FOUND' ? 'not found · ' : item.outcome === 'FAILED' ? 'not answered · ' : ''}{when(item.created_at)}</small>
        </button>
      </li>)}</ul>
      {history.length > RECENT && <button className="link" onClick={() => setShowAll(value => !value)}>
        {showAll ? 'Show recent only' : `Show all (${history.length})`}</button>}
    </section>}

    <section className={`library-documents${dragging ? ' dragging' : ''}`} aria-labelledby="library-documents-heading"
      onDragOver={(event: DragEvent) => { event.preventDefault(); setDragging(true) }}
      onDragLeave={() => setDragging(false)}
      onDrop={(event: DragEvent) => { event.preventDefault(); setDragging(false); void upload(Array.from(event.dataTransfer.files)) }}>
      <div className="library-documents-head">
        <h2 id="library-documents-heading">Your documents</h2>
        <div className="library-actions">
          <NewCollection onCreate={name => act(() => library.createCollection(token, name), `Collection “${name}” created.`)} />
          <button onClick={() => fileInput.current?.click()}>Upload</button>
        </div>
      </div>
      <input ref={fileInput} type="file" multiple accept={ACCEPT} hidden aria-label="Choose files to upload"
        onChange={event => { void upload(Array.from(event.target.files ?? [])); event.target.value = '' }} />
      {overview && <p className="note">
        Drop files here or use Upload. PDF, Word, PowerPoint, Markdown or text, up to {size(overview.usage.file_byte_limit)} each
        {' · '}{size(overview.usage.bytes)} of {size(overview.usage.byte_limit)} used
      </p>}
      {!!collections.length && <label className="library-inline">Upload into
        <select value={uploadTo} onChange={event => setUploadTo(event.target.value)}>
          <option value="">No collection</option>
          {collections.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
        </select></label>}
      {!!uploads.length && <ul className="library-uploads" aria-live="polite">{uploads.map((item, i) => <li key={i}>
        {item.name}: {item.state === 'uploading' ? 'uploading…' : item.state === 'done' ? 'uploaded, processing will start shortly' : item.message}
      </li>)}</ul>}
      {!overview && <p role="status">Loading your documents…</p>}
      {overview && !overview.documents.length && <p>Upload your first document to start asking questions about it. Nothing is sent to an AI until you ask.</p>}
      {overview && collections.map(c => <CollectionGroup key={c.id} collection={c} token={token} all={overview.documents} collections={collections} act={act} />)}
      {overview && (() => {
        const loose = overview.documents.filter(d => !d.collections.length)
        return !!loose.length && <div className="library-group">
          {!!collections.length && <h3>Not in a collection</h3>}
          <ul className="library-rows">{loose.map(d => <DocumentRow key={d.id} document={d} token={token} collections={collections} act={act} />)}</ul>
        </div>
      })()}
    </section>
    {overview?.assumption_watch && overview.assumption_watch.watched > 0 &&
      <WatchSummary token={token} onExpired={onExpired} reload={reload} />}
  </section></Expired.Provider>
}

const removedReason: Record<string, string> = {
  NOT_IN_PASSAGES: 'not stated in the sources',
  CONTRADICTED: 'contradicted by the sources',
  OVERSTATED: 'says more than the sources',
  WRONG_CITATION: 'cited the wrong source',
  QUOTE_NOT_FOUND: 'quote not found in the source',
  CHECK_MISSING: 'not checked',
  CHECK_DUPLICATED: 'checked inconsistently',
  NO_QUOTES: 'no supporting quote',
}

function AnswerView({ token, answer, heading, scopeLabel, onFollowUp, onDelete }: {
  token: string; answer: LibraryAnswer; heading: RefObject<HTMLHeadingElement | null>; scopeLabel: string
  onFollowUp: () => void; onDelete: () => void
}) {
  const expired = useContext(Expired)
  const [watching, setWatching] = useState(false)
  const [chosen, setChosen] = useState<number | null>(null)
  const [watchNotice, setWatchNotice] = useState('')
  const [watchError, setWatchError] = useState('')
  // A sentence can be watched when it cites a document that still exists.
  const sources = answer.sentences.map(s => s.citations.map(n => answer.citations.find(c => c.number === n))
    .find(c => c && !c.deleted))
  const source = chosen === null ? undefined : sources[chosen]
  const failed = (cause: unknown) => {
    if (cause instanceof LibraryError && cause.status === 401) expired()
    else setWatchError(cause instanceof LibraryError ? cause.message : 'The statement could not be added.')
  }
  const cost = answer.cost.status === 'NONE' ? 'No AI cost' : answer.cost.usd === null ? 'Cost unknown'
    : answer.cost.status === 'UNKNOWN' ? `At least ${usd(answer.cost.usd)} (charge not fully reported)` : `Cost ${usd(answer.cost.usd)}`
  return <article className={`library-answer library-answer-${answer.outcome.toLowerCase()}`} aria-labelledby="library-answer-heading">
    <h2 id="library-answer-heading" ref={heading} tabIndex={-1}>{answer.question}</h2>
    <p className="note">Searched: {scopeLabel}</p>
    {answer.outcome === 'ANSWERED' && <>
      <p className="library-answer-text">{answer.sentences.map((s, i) => <span key={i}>{s.text}{s.citations.map(n =>
        <button key={n} type="button" className="cite" aria-label={`Show source ${n}`}
          onClick={() => { const target = document.getElementById(`citation-${answer.id}-${n}`); target?.scrollIntoView?.({ block: 'nearest' }); target?.focus() }}>{n}</button>)}{' '}</span>)}</p>
      <p className="note">Every sentence above was checked against the quoted source text.
        {answer.removed_sentences > 0 && ` ${answer.removed_sentences} unsupported ${answer.removed_sentences === 1 ? 'sentence was' : 'sentences were'} removed.`}</p>
      <ol className="library-citations">{answer.citations.map(c => <li key={c.number} id={`citation-${answer.id}-${c.number}`} tabIndex={-1}>
        <span className="cite" aria-hidden="true">{c.number}</span>
        {c.deleted ? <span className="note">Source deleted. The document was removed after this answer.</span> : <div>
          <strong>{c.title}</strong>{c.location && <span className="note"> · {c.location}</span>}
          <blockquote>{c.quote}</blockquote>
        </div>}
      </li>)}</ol>
      {answer.unanswered_part && <p className="note">Not found in the passages searched: {answer.unanswered_part}</p>}
    </>}
    {answer.outcome === 'NOT_FOUND' && <p>Not found in your documents. Nothing was guessed from outside knowledge.</p>}
    {answer.outcome === 'FAILED' && <p role="alert" className="error">{failureText[answer.failure_code ?? ''] ?? 'This question could not be answered. Try again.'}</p>}
    {!!answer.processing_documents && <p className="note">{answer.processing_documents} {answer.processing_documents === 1 ? 'document is' : 'documents are'} still processing and {answer.processing_documents === 1 ? 'was' : 'were'} not searched.</p>}
    {answer.outcome !== 'ANSWERED' && !!answer.closest?.length && <details className="library-closest" open>
      <summary>{answer.outcome === 'NOT_FOUND' ? 'Closest passages' : 'Matching passages'}</summary>
      <ol>{answer.closest.slice(0, 5).map((p, i) => <li key={i}><strong>{p.title}</strong><blockquote>{p.text.length > 600 ? p.text.slice(0, 600) + '…' : p.text}</blockquote></li>)}</ol>
    </details>}
    {!!answer.removed?.length && <details className="library-removed">
      <summary>Removed by the check ({answer.removed.length})</summary>
      <p className="note">These drafted sentences were not shown because the independent check could not confirm them in the quoted text.</p>
      <ul>{answer.removed.map((r, i) => <li key={i}>{r.text} <span className="note">({removedReason[r.reason] ?? 'not confirmed'})</span></li>)}</ul>
    </details>}
    <p className="note">{cost} · {when(answer.created_at)}</p>
    <div className="library-actions">
      {answer.outcome === 'ANSWERED' && <button className="quiet" onClick={onFollowUp}>Ask a follow-up</button>}
      {answer.outcome === 'ANSWERED' && sources.some(Boolean) && !watching &&
        <button className="quiet" onClick={() => { setWatching(true); setWatchNotice(''); setWatchError('') }}>Watch a statement…</button>}
      <button className="quiet" onClick={onDelete}>Delete answer</button>
    </div>
    {watchNotice && <p role="status">{watchNotice}</p>}
    {watching && <section className="assumptions" aria-label="Watch a statement from this answer">
      <h3>Watch a statement from this answer</h3>
      <p className="note">Choose a sentence. It is added to the cited document's Assumption Watch, where you approve its search words.</p>
      {watchError && <p role="alert">{watchError}</p>}
      {chosen === null ? <ul className="assumption-list">{answer.sentences.map((s, i) => sources[i] && <li key={i}>
        <p>{s.text}</p><button className="quiet" onClick={() => { setChosen(i); setWatchError('') }}>Watch this</button></li>)}</ul>
        : source && !source.deleted && <>
          <p className="note">From “{source.title}”{source.location && `, ${source.location}`}.</p>
          <OwnStatementForm key={chosen} token={token} documentId={source.document_id}
            initial={{ statement: answer.sentences[chosen].text, quote: source.quote.length <= 300 ? source.quote : '' }}
            onFailed={failed} onCancel={() => setChosen(null)}
            onAdded={() => {
              setWatching(false); setChosen(null)
              setWatchNotice(`Added to “${source.title}” at no AI cost. Open the document's Manage → Assumption Watch to approve its search words and start watching.`)
            }} /></>}
      {chosen === null && <button className="quiet" onClick={() => setWatching(false)}>Close</button>}
    </section>}
  </article>
}

function NewCollection({ onCreate }: { onCreate: (name: string) => Promise<void> }) {
  const [open, setOpen] = useState(false)
  const [name, setName] = useState('')
  if (!open) return <button className="quiet" onClick={() => setOpen(true)}>New collection</button>
  return <form className="library-inline-form" onSubmit={event => { event.preventDefault(); if (name.trim()) void onCreate(name.trim()).then(() => { setOpen(false); setName('') }) }}>
    <input aria-label="Collection name" autoFocus maxLength={120} value={name} placeholder="Supplier work" onChange={event => setName(event.target.value)} />
    <button disabled={!name.trim()}>Create</button>
    <button type="button" className="quiet" onClick={() => setOpen(false)}>Cancel</button>
  </form>
}

type Act = (work: () => Promise<unknown>, done?: string) => Promise<void>

function CollectionGroup({ collection, token, all, collections, act }: {
  collection: LibraryCollection; token: string; all: LibraryDocument[]; collections: LibraryCollection[]; act: Act
}) {
  const [mode, setMode] = useState<'view' | 'rename' | 'delete'>('view')
  const [name, setName] = useState(collection.name)
  const members = all.filter(d => d.collections.includes(collection.id))
  return <div className="library-group">
    {mode === 'rename' ? <form className="library-inline-form" onSubmit={event => { event.preventDefault(); void act(() => library.renameCollection(token, collection.id, name.trim()), 'Collection renamed.').then(() => setMode('view')) }}>
      <input aria-label="Collection name" autoFocus maxLength={120} value={name} onChange={event => setName(event.target.value)} />
      <button disabled={!name.trim()}>Save</button><button type="button" className="quiet" onClick={() => setMode('view')}>Cancel</button>
    </form> : <div className="library-group-head">
      <h3>{collection.name} <span className="note">· {members.length} {members.length === 1 ? 'document' : 'documents'}</span></h3>
      <button className="link" aria-label={`Rename collection ${collection.name}`} onClick={() => { setName(collection.name); setMode('rename') }}>Rename</button>
      <button className="link" aria-label={`Delete collection ${collection.name}`} onClick={() => setMode('delete')}>Delete</button>
    </div>}
    {mode === 'delete' && <div className="library-confirm" role="group" aria-label="Confirm collection deletion">
      <p>Delete the collection “{collection.name}”? Its documents stay in your library.</p>
      <button onClick={() => void act(() => library.removeCollection(token, collection.id), 'Collection deleted. Its documents are kept.')}>Delete collection</button>
      <button className="quiet" onClick={() => setMode('view')}>Keep it</button>
    </div>}
    {members.length ? <ul className="library-rows">{members.map(d => <DocumentRow key={d.id} document={d} token={token} collections={collections} act={act} />)}</ul>
      : <p className="note">No documents yet. Upload into this collection or add documents from their menu.</p>}
  </div>
}

function status(document: LibraryDocument): { label: string; tone: string; detail?: string } {
  const latest = document.latest
  if (latest.status === 'READY') return { label: 'Ready', tone: 'ready' }
  if (latest.status === 'FAILED') return { label: "Couldn't read", tone: 'failed',
    detail: (documentFailureText[latest.failure_code ?? ''] ?? 'Processing failed.') + (document.searchable ? ' The previous version is still searchable.' : '') }
  return { label: latest.status === 'PENDING' ? 'Waiting' : 'Processing…', tone: 'processing',
    detail: document.searchable ? 'Replacing; the previous version is still searchable.' : undefined }
}

function DocumentRow({ document, token, collections, act }: { document: LibraryDocument; token: string; collections: LibraryCollection[]; act: Act }) {
  const [mode, setMode] = useState<'view' | 'menu' | 'rename' | 'delete' | 'assumptions'>('view')
  const [title, setTitle] = useState(document.title)
  const onExpired = useContext(Expired)
  const watched = document.assumptions
  const replaceInput = useRef<HTMLInputElement>(null)
  const state = status(document)
  const extent = document.latest.pages_or_slides ? `${document.latest.pages_or_slides} ${document.latest.media_type.includes('presentation') ? 'slides' : 'pages'}` : size(document.latest.byte_size)
  return <li className="library-document">
    <div className="library-document-main">
      <span className="library-document-title">{document.title}</span>
      <small className="note">{document.latest.filename} · {extent}{document.latest.version > 1 ? ` · version ${document.latest.version}` : ''}</small>
      {state.detail && <small className="note">{state.detail}</small>}
      {!!document.linked_tracking_ids?.length && <small className="note library-linked">Linked to {document.linked_tracking_ids.length === 1 ? 'one thing' : `${document.linked_tracking_ids.length} things`} you follow</small>}
      {!!watched?.watched && <small className={`note library-linked${watched.challenged ? ' challenged' : ''}`}>
        {watched.watched} statement{watched.watched === 1 ? '' : 's'} watched{watched.challenged ? `, ${watched.challenged} challenged by a recent brief` : ''}</small>}
    </div>
    <span className={`library-badge ${state.tone}`}>{state.label}</span>
    <button className="link" aria-expanded={mode !== 'view'} aria-label={`Manage ${document.title}`} onClick={() => setMode(mode === 'view' ? 'menu' : 'view')}>{mode === 'view' ? 'Manage' : 'Close'}</button>
    <input ref={replaceInput} type="file" accept={ACCEPT} hidden aria-label={`Replace ${document.title}`}
      onChange={event => { const file = event.target.files?.[0]; event.target.value = ''; if (file) void act(() => library.replace(token, document.id, file), `Replacing “${document.title}”. The current version stays searchable until the new one is ready.`).then(() => setMode('view')) }} />
    {mode === 'menu' && <div className="library-menu">
      <button className="quiet" onClick={() => { setTitle(document.title); setMode('rename') }}>Rename</button>
      <button className="quiet" onClick={() => replaceInput.current?.click()}>Replace file</button>
      <button className="quiet" onClick={() => setMode('delete')}>Delete</button>
      {document.searchable && <button className="quiet" onClick={() => setMode('assumptions')}>Assumption Watch</button>}
      {!!collections.length && <fieldset className="library-membership"><legend>Collections</legend>
        {collections.map(c => <label key={c.id} className="library-check"><input type="checkbox" checked={document.collections.includes(c.id)}
          onChange={event => void act(() => library.setMember(token, c.id, document.id, event.target.checked))} />{c.name}</label>)}
      </fieldset>}
    </div>}
    {mode === 'rename' && <form className="library-inline-form library-menu" onSubmit={event => { event.preventDefault(); void act(() => library.rename(token, document.id, title.trim()), 'Document renamed.').then(() => setMode('view')) }}>
      <input aria-label="Document title" autoFocus maxLength={300} value={title} onChange={event => setTitle(event.target.value)} />
      <button disabled={!title.trim()}>Save</button><button type="button" className="quiet" onClick={() => setMode('view')}>Cancel</button>
    </form>}
    {mode === 'assumptions' && <div className="library-menu">
      <DocumentAssumptions token={token} documentId={document.id} onExpired={onExpired} />
    </div>}
    {mode === 'delete' && <div className="library-confirm library-menu" role="group" aria-label="Confirm document deletion">
      <p>Delete “{document.title}”? Its text and passages are removed from your library, and past answers will show its citations as “source deleted”.</p>
      <button onClick={() => void act(() => library.remove(token, document.id), 'Document deleted.')}>Delete document</button>
      <button className="quiet" onClick={() => setMode('view')}>Keep it</button>
    </div>}
  </li>
}

function LimitControl({ token, onFailed, onChanged, onClose }: { token: string; onFailed: (cause: unknown) => void; onChanged: () => void; onClose: () => void }) {
  const [limit, setLimit] = useState<AnswerLimit | null>(null)
  const [calls, setCalls] = useState('')
  const [dollars, setDollars] = useState('')
  const [saving, setSaving] = useState(false)
  const [message, setMessage] = useState('')
  useEffect(() => {
    void library.limit(token).then(value => { setLimit(value); setCalls(String(value.max_calls)); setDollars(String(value.max_usd)) }).catch(onFailed)
  }, [token, onFailed])
  async function save(event: FormEvent) {
    event.preventDefault()
    if (!limit) return
    const maxCalls = Number(calls), maxUsd = Number(dollars)
    if (!Number.isInteger(maxCalls) || maxCalls < 0 || !Number.isFinite(maxUsd) || maxUsd < 0) { setMessage('Enter whole calls and a dollar amount of 0 or more.'); return }
    setSaving(true); setMessage('')
    try {
      const value = await library.changeLimit(token, maxCalls, Math.round(maxUsd * 100) / 100, limit.version)
      setLimit(value); setMessage('Limit saved.'); onChanged()
    } catch (cause) {
      if (cause instanceof LibraryError && cause.status !== 401) setMessage(cause.message)
      else onFailed(cause)
    } finally { setSaving(false) }
  }
  return <form className="library-limit" onSubmit={event => void save(event)} aria-label="Ask My Knowledge limit">
    <h2>Ask My Knowledge limit</h2>
    {!limit ? <p role="status">Loading the limit…</p> : <>
      <p className="note">{limit.note}</p>
      <div className="library-limit-fields">
        <label>AI calls (about 2 per question)<input type="number" min={0} step={1} value={calls} onChange={event => setCalls(event.target.value)} /></label>
        <label>Dollars<input type="number" min={0} step={0.01} value={dollars} onChange={event => setDollars(event.target.value)} /></label>
      </div>
      <p className="note">Used: {limit.used_calls} calls, {usd(limit.used_usd)}
        {limit.open_reservations > 0 && ` · ${limit.open_reservations} answering now`}
        {limit.unknown_charges > 0 && ` · ${limit.unknown_charges} uncertain ${limit.unknown_charges === 1 ? 'charge' : 'charges'} counted at full reservation`}</p>
      {limit.shared_wallet ? <p className="note">Shared demo allowance: {limit.shared_wallet.used_calls} of {limit.shared_wallet.max_calls} calls, {usd(limit.shared_wallet.used_or_held_usd)} of {usd(limit.shared_wallet.max_usd)} used or held. The limit can't be set above it.</p>
        : <p className="note">The shared allowance could not be read here.</p>}
      {message && <p role="status">{message}</p>}
      <div className="library-actions"><button disabled={saving}>{saving ? 'Saving…' : 'Save limit'}</button><button type="button" className="quiet" onClick={onClose}>Close</button></div>
      {!!limit.history.length && <details><summary>Change history</summary><ul className="library-rows">{limit.history.map((h, i) => <li key={i}>
        {when(h.changed_at)}: {h.old_max_calls} → {h.new_max_calls} calls, {usd(Number(h.old_max_usd))} → {usd(Number(h.new_max_usd))} <small className="note">by {h.changed_by}</small>
      </li>)}</ul></details>}
    </>}
  </form>
}
