import { useState } from 'react'
import type { FormEvent } from 'react'
import { routeHref } from '../hooks'
import { Badge } from '../components/ui'
import { failureText, library, when } from './api'
import type { Citation, LibraryAnswer as Answer, LibraryOverview } from './api'
import { BackLink, Icon, Messages, answerCost, useAction, useLibraryLoad, useToken } from './shared'
import { WatchDialog } from './WatchDialog'
import type { WatchTarget } from './WatchDialog'

const removedReason: Record<string, string> = {
  NOT_IN_PASSAGES: 'not stated in the sources', CONTRADICTED: 'contradicted by the sources', OVERSTATED: 'says more than the sources',
  WRONG_CITATION: 'cited the wrong source', QUOTE_NOT_FOUND: 'quote not found in the source', CHECK_MISSING: 'not checked',
  CHECK_DUPLICATED: 'checked inconsistently', NO_QUOTES: 'no supporting quote',
}
type Live = Extract<Citation, { deleted: false }>

/** One answer: checked sentences with their sources beside them, a Watch button per sentence, and a follow-up box. */
export function LibraryAnswer({ id, go }: { id: string; go: (url: string) => void }) {
  const token = useToken()
  const action = useAction()
  const answer = useLibraryLoad<Answer>(() => library.answer(token, id), [token, id])
  const overview = useLibraryLoad<LibraryOverview>(signal => library.overview(token, signal), [token])
  const [active, setActive] = useState<number | null>(null)
  const [follow, setFollow] = useState('')
  const [asking, setAsking] = useState(false)
  const [watch, setWatch] = useState<WatchTarget | null>(null)
  const [confirmDelete, setConfirmDelete] = useState(false)

  const a = answer.data
  const live = (n: number) => a?.citations.find((c): c is Live => c.number === n && !c.deleted)
  const scopeLabel = !a ? '' : a.scope.collection_id ? (overview.data?.collections.find(c => c.id === a.scope.collection_id)?.name ?? 'A deleted collection')
    : a.scope.document_ids?.length ? (a.scope.document_ids.length === 1
      ? overview.data?.documents.find(d => d.id === a.scope.document_ids?.[0])?.title ?? 'One document' : `${a.scope.document_ids.length} documents`) : 'All documents'

  async function ask(event: FormEvent) {
    event.preventDefault()
    if (!a || !follow.trim() || asking) return
    setAsking(true)
    const next = await action.run(() => library.ask(token, follow.trim(), a.scope, a.id))
    setAsking(false)
    if (next) { setFollow(''); go(`/documents/answers/${next.id}`) }
  }
  async function remove() {
    if (!a) return
    const done = await action.run(async () => { await library.removeAnswer(token, a.id); return true })
    if (done) go('/documents')
  }
  function show(n: number) {
    setActive(n)
    const target = document.getElementById(`lib-source-${n}`)
    target?.scrollIntoView?.({ block: 'nearest' }); target?.focus()
  }

  return <div className="lib">
    <BackLink go={go} />
    {answer.loading && <p role="status">Loading the answer…</p>}
    {answer.error && <Messages error={answer.error} notice="" />}
    {a && <div className="lib-columns">
      <article className="lib-answer" aria-labelledby="lib-answer-h">
        <p className="note lib-tight">You asked · {scopeLabel} · {when(a.created_at)}</p>
        <h1 id="lib-answer-h" tabIndex={-1}>{a.question}</h1>
        <Messages error={action.error} notice={action.notice} />

        <section className="card lib-answer-card" aria-label="Answer">
          {a.outcome === 'ANSWERED' && a.sentences.map((s, i) => {
            const source = s.citations.map(live).find(Boolean)
            return <div key={i} className="lib-sentence">
              <p>{s.text}{s.citations.map(n => <button key={n} type="button" className="lib-cite" aria-label={`Show source ${n}`} onClick={() => show(n)}>{n}</button>)}</p>
              {source && <button type="button" className="lib-watch" aria-label={`Watch: ${s.text}`} onClick={() => setWatch({
                kind: 'new', documentId: source.document_id, documentTitle: source.title, statement: s.text, fromAnswer: true,
                quote: source.quote.length <= 300 ? source.quote : undefined, location: source.location,
              })}><Icon.eye />Watch</button>}
            </div>
          })}
          {a.outcome === 'NOT_FOUND' && <p>Not found in your documents. Nothing was guessed from outside knowledge.</p>}
          {a.outcome === 'FAILED' && <p role="alert">{failureText[a.failure_code ?? ''] ?? 'This question could not be answered. Try again.'}</p>}
          {a.unanswered_part && <p className="note">Not found in the passages searched: {a.unanswered_part}</p>}
          {!!a.processing_documents && <p className="note">{a.processing_documents} {a.processing_documents === 1 ? 'document was' : 'documents were'} still being read and not searched.</p>}
          <div className="lib-answer-foot">
            {a.outcome === 'ANSWERED' && <Badge tone="ok">Every sentence quotes your documents</Badge>}
            <span className="note">{a.citations.length} {a.citations.length === 1 ? 'source' : 'sources'} · {answerCost(a)}</span>
            {!confirmDelete ? <button className="quiet" onClick={() => setConfirmDelete(true)}>Delete answer</button>
              : <span role="group" aria-label="Confirm answer deletion" className="lib-confirm">Delete this answer?
                <button className="danger" onClick={() => void remove()}>Delete</button><button className="quiet" onClick={() => setConfirmDelete(false)}>Keep it</button></span>}
          </div>
          {!!a.removed?.length && <details className="lib-removed"><summary>{a.removed.length} drafted {a.removed.length === 1 ? 'sentence was' : 'sentences were'} removed by the check</summary>
            <ul>{a.removed.map((r, i) => <li key={i}>{r.text} <span className="note">({removedReason[r.reason] ?? 'not confirmed'})</span></li>)}</ul></details>}
        </section>

        {a.outcome === 'ANSWERED' && <form className="card lib-ask" onSubmit={e => void ask(e)} aria-busy={asking}>
          <label htmlFor="lib-follow">Ask a follow-up</label>
          <div className="lib-ask-row">
            <input id="lib-follow" maxLength={1000} value={follow} disabled={asking} placeholder="For example: what has to be in the report?" onChange={e => setFollow(e.target.value)} />
            <button disabled={asking || !follow.trim()}>{asking ? 'Answering…' : 'Ask'}</button>
          </div>
        </form>}
      </article>

      <aside className="lib-side lib-sources" aria-label="Sources">
        <h2>{a.outcome === 'ANSWERED' ? 'Sources' : 'Closest passages'}</h2>
        {a.outcome === 'ANSWERED' ? a.citations.map(c => <section key={c.number} id={`lib-source-${c.number}`} tabIndex={-1}
          className={`card lib-source${active === c.number ? ' on' : ''}`}>
          <div className="lib-source-head"><span className="lib-cite" aria-hidden="true">{c.number}</span>
            {c.deleted ? <span className="note">This document was deleted after the answer.</span>
              : <><strong>{c.title}</strong>{c.location && <span className="note">{c.location}</span>}</>}</div>
          {!c.deleted && <><blockquote>“{c.quote}”</blockquote>
            <a href={routeHref(`/documents/${c.document_id}`)} onClick={e => { e.preventDefault(); go(`/documents/${c.document_id}`) }}>Open document</a></>}
        </section>) : (a.closest ?? []).slice(0, 5).map((p, i) => <section key={i} className="card lib-source">
          <div className="lib-source-head"><strong>{p.title}</strong></div>
          <blockquote>{p.text.length > 500 ? `${p.text.slice(0, 500)}…` : p.text}</blockquote>
        </section>)}
        {a.outcome === 'ANSWERED' && a.sentences.some(s => s.citations.some(n => live(n))) &&
          <p className="note">Want to know if this changes? Press <strong>Watch</strong> next to a sentence.</p>}
      </aside>
    </div>}
    {watch && <WatchDialog target={watch} onClose={() => setWatch(null)} onWatched={message => { setWatch(null); action.setNotice(message) }} />}
  </div>
}
