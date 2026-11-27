import { useEffect, useState } from 'react'
import { useAuth } from '../hooks'
import { Badge } from '../components/ui'
import { LibraryError, library, libraryMessage, passageLocation, verdictText } from './api'
import type { BriefChecks as Checks, LibraryOverview, RelatedPassages, TopicLinks } from './api'
import { useToken } from './shared'

// Library pieces on a request: the brief's comparison with watched statements, passages from linked
// documents beside a brief, and the document picker on the settings tab. None of it is part of the reviewed brief.

function useQuiet<T>(load: (signal: AbortSignal) => Promise<T>, deps: unknown[]) {
  const { expire } = useAuth()
  const [value, setValue] = useState<T | null>(null)
  useEffect(() => {
    const controller = new AbortController()
    load(controller.signal).then(v => { if (!controller.signal.aborted) setValue(v) }).catch(cause => {
      if (!controller.signal.aborted && cause instanceof LibraryError && cause.status === 401) expire()
    })
    return () => controller.abort()
  }, deps) // eslint-disable-line react-hooks/exhaustive-deps
  return value
}

/** "This brief may change a statement in your documents", shown above a brief only when it relates to one. */
export function BriefChecks({ trackingId, briefId }: { trackingId: string; briefId: string }) {
  const token = useToken()
  const value = useQuiet<Checks>(signal => library.briefChecks(token, trackingId, briefId, signal), [token, trackingId, briefId])
  const [all, setAll] = useState(false)
  if (!value?.checks.length) return null
  const challenged = value.checks.filter(c => c.challenged)
  const shown = value.alert_only_challenged && !all ? challenged : value.checks
  const hidden = value.checks.length - shown.length
  return <aside className={`card lib-brief-checks${challenged.length ? ' challenged' : ''}`} aria-label="Checks of your documents">
    <h3>{challenged.length ? `This brief may change ${challenged.length === 1 ? 'a statement' : `${challenged.length} statements`} you watch`
      : 'This brief relates to statements you watch'}</h3>
    <p className="note lib-tight">{value.label}</p>
    <ul>{shown.map(c => <li key={c.assumption_id}>
      <Badge tone={c.challenged ? 'caution' : c.verdict === 'SUPPORTS' ? 'ok' : 'neutral'}>{verdictText[c.verdict]}</Badge>
      <p><strong>{c.statement}</strong> <span className="note">({c.document_title}{c.location ? `, ${c.location}` : ''})</span></p>
      {c.explanation && <p className="note lib-tight">{c.explanation}</p>}
      {c.finding_quote && <p className="lib-quote">Brief: “{c.finding_quote}”</p>}
    </li>)}</ul>
    {hidden > 0 && <button className="quiet" onClick={() => setAll(true)}>Show {hidden} supporting {hidden === 1 ? 'result' : 'results'}</button>}
  </aside>
}

/** Passages from documents linked to this request that relate to the brief's findings. Searched only when opened. */
export function RelatedDocuments({ trackingId, briefId, findings }: { trackingId: string; briefId: string; findings: { finding_ref: string; text: string }[] }) {
  const token = useToken()
  const links = useQuiet<TopicLinks>(signal => library.topicLinks(token, trackingId, signal), [token, trackingId])
  const [open, setOpen] = useState(false)
  const related = useQuiet<RelatedPassages | null>(signal => open ? library.related(token, trackingId, briefId, signal) : Promise.resolve(null), [token, trackingId, briefId, open])
  if (!links || !(links.documents.length + links.collections.length)) return null
  const finding = (ref: string) => findings.find(f => f.finding_ref === ref)?.text
  return <details className="card lib-related" onToggle={e => setOpen((e.target as HTMLDetailsElement).open)}>
    <summary>Relevant to your documents</summary>
    <p className="note">Found by searching your linked documents for what this brief reports. Not part of the reviewed brief.</p>
    {!related ? <p role="status">Searching your documents…</p> : !related.groups.length ? <p>No passage in your linked documents clearly relates to this brief.</p> :
      <ol>{related.groups.map(g => <li key={g.finding_ref}>
        {finding(g.finding_ref) && <p><strong>Brief:</strong> {finding(g.finding_ref)}</p>}
        {g.passages.map(p => <figure key={`${p.document_id}-${p.passage}`}><blockquote className="lib-quote">{p.text}</blockquote>
          <figcaption className="note">{p.title}{passageLocation(p.locator) ? `, ${passageLocation(p.locator)}` : ''}</figcaption></figure>)}
      </li>)}</ol>}
  </details>
}

/** Settings tab: which of your documents this request's briefs are compared with. Linking changes no research. */
export function TopicDocuments({ trackingId }: { trackingId: string }) {
  const token = useToken()
  const { expire } = useAuth()
  const initial = useQuiet<TopicLinks>(signal => library.topicLinks(token, trackingId, signal), [token, trackingId])
  const [links, setLinks] = useState<TopicLinks | null>(null)
  const [overview, setOverview] = useState<LibraryOverview | null>(null)
  const [docs, setDocs] = useState<string[]>([]); const [cols, setCols] = useState<string[]>([])
  const [error, setError] = useState(''); const [busy, setBusy] = useState(false)
  const current = links ?? initial
  const fail = (cause: unknown) => { if (cause instanceof LibraryError && cause.status === 401) expire(); else setError(libraryMessage(cause)) }
  async function edit() {
    setError('')
    try { const value = await library.overview(token); setOverview(value); setDocs(current?.documents.map(d => d.id) ?? []); setCols(current?.collections.map(c => c.id) ?? []) }
    catch (cause) { fail(cause) }
  }
  async function save() {
    setBusy(true); setError('')
    try { setLinks(await library.setTopicLinks(token, trackingId, docs, cols)); setOverview(null) } catch (cause) { fail(cause) } finally { setBusy(false) }
  }
  if (!current) return null
  const toggle = (list: string[], id: string, on: boolean) => on ? [...list, id] : list.filter(v => v !== id)
  const linked = current.documents.length + current.collections.length
  return <section className="card lib-pad lib-topic-docs" aria-labelledby="lib-topic-h">
    <h3 id="lib-topic-h">Your documents</h3>
    {error && <p role="alert" className="lib-flag">{error}</p>}
    {!overview ? <>
      {linked ? <ul>{current.collections.map(c => <li key={c.id}>{c.name} <span className="note">(collection)</span></li>)}{current.documents.map(d => <li key={d.id}>{d.title}</li>)}</ul>
        : <p className="note">No documents linked. Link some, and each brief here shows passages from them that relate to what research finds.</p>}
      <button className="outline" onClick={() => void edit()}>{linked ? 'Change documents' : 'Link documents'}</button>
    </> : <>
      {!overview.documents.length && !overview.collections.length && <p>Your library is empty. Add documents under My documents first.</p>}
      {!!overview.collections.length && <fieldset className="lib-fieldset"><legend>Collections</legend>{overview.collections.map(c =>
        <label key={c.id} className="lib-check"><input type="checkbox" checked={cols.includes(c.id)} disabled={!cols.includes(c.id) && cols.length >= current.collection_limit}
          onChange={e => setCols(toggle(cols, c.id, e.target.checked))} />{c.name}</label>)}</fieldset>}
      {!!overview.documents.length && <fieldset className="lib-fieldset"><legend>Documents</legend>{overview.documents.map(d =>
        <label key={d.id} className="lib-check"><input type="checkbox" checked={docs.includes(d.id)} disabled={!docs.includes(d.id) && docs.length >= current.document_limit}
          onChange={e => setDocs(toggle(docs, d.id, e.target.checked))} />{d.title}</label>)}</fieldset>}
      <p className="note">Your documents are searched by PIB itself; their text is not sent to search tools.</p>
      <div className="toolbar"><button disabled={busy} onClick={() => void save()}>{busy ? 'Saving…' : 'Save'}</button><button className="quiet" disabled={busy} onClick={() => setOverview(null)}>Cancel</button></div>
    </>}
  </section>
}
