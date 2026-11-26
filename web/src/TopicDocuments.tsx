import { useEffect, useRef, useState } from 'react'
import { library, LibraryError, passageLocation, type LibraryOverview, type RelatedPassages, type TopicLinks } from './library-api'

// Library documents linked to one thing the owner follows (Ask My Knowledge 2b).
export function TopicDocuments({ token, trackingId, onExpired }: { token: string; trackingId: string; onExpired: () => void }) {
  const [links, setLinks] = useState<TopicLinks | null>(null)
  const [overview, setOverview] = useState<LibraryOverview | null>(null)
  const [editing, setEditing] = useState(false)
  const [documents, setDocuments] = useState<string[]>([])
  const [collections, setCollections] = useState<string[]>([])
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const expired = useRef(onExpired); expired.current = onExpired
  function failed(cause: unknown) {
    if (cause instanceof LibraryError && cause.status === 401) expired.current()
    else setError(cause instanceof LibraryError ? cause.message : 'Your documents could not be loaded.')
  }
  useEffect(() => {
    const controller = new AbortController()
    void library.topicLinks(token, trackingId, controller.signal).then(setLinks)
      .catch(cause => { if (!controller.signal.aborted) failed(cause) })
    return () => controller.abort()
  }, [token, trackingId])
  async function edit() {
    setError('')
    try {
      const value = await library.overview(token)
      setOverview(value)
      setDocuments(links?.documents.map(d => d.id) ?? [])
      setCollections(links?.collections.map(c => c.id) ?? [])
      setEditing(true)
    } catch (cause) { failed(cause) }
  }
  async function save() {
    setBusy(true); setError('')
    try { setLinks(await library.setTopicLinks(token, trackingId, documents, collections)); setEditing(false) }
    catch (cause) { failed(cause) } finally { setBusy(false) }
  }
  const toggle = (list: string[], id: string, on: boolean) => on ? [...list, id] : list.filter(v => v !== id)
  if (!links && !error) return null
  const linked = (links?.documents.length ?? 0) + (links?.collections.length ?? 0)
  return <section className="topic-documents" aria-labelledby="topic-documents-heading">
    <h2 id="topic-documents-heading">Your documents</h2>
    {error && <p role="alert">{error}</p>}
    {links && !editing && <>
      {linked ? <ul>{links.collections.map(c => <li key={c.id}>{c.name} <small className="note">(collection)</small></li>)}
        {links.documents.map(d => <li key={d.id}>{d.title}</li>)}</ul> :
        <p>No documents are linked. Link documents from your library, and briefs here will show passages from them that relate to what research finds.</p>}
      <button className="quiet" onClick={() => void edit()}>{linked ? 'Change documents' : 'Link documents'}</button>
    </>}
    {links && editing && overview && <div className="topic-documents-edit">
      {!overview.documents.length && !overview.collections.length ? <p>Your library is empty. Add documents under Documents first.</p> : <>
        {!!overview.collections.length && <fieldset><legend>Collections</legend>{overview.collections.map(c =>
          <label key={c.id} className="library-check"><input type="checkbox" checked={collections.includes(c.id)}
            disabled={!collections.includes(c.id) && collections.length >= links.collection_limit}
            onChange={event => setCollections(toggle(collections, c.id, event.target.checked))} />{c.name}</label>)}</fieldset>}
        {!!overview.documents.length && <fieldset><legend>Documents</legend>{overview.documents.map(d =>
          <label key={d.id} className="library-check"><input type="checkbox" checked={documents.includes(d.id)}
            disabled={!documents.includes(d.id) && documents.length >= links.document_limit}
            onChange={event => setDocuments(toggle(documents, d.id, event.target.checked))} />{d.title}</label>)}</fieldset>}
      </>}
      <p className="note">Linking changes nothing about what is followed or researched. Your documents are searched by PIB itself; their text is not sent to search tools or the AI.</p>
      <button disabled={busy} onClick={() => void save()}>{busy ? 'Saving…' : 'Save'}</button>
      <button className="quiet" disabled={busy} onClick={() => setEditing(false)}>Cancel</button>
    </div>}
  </section>
}

// Passages from linked documents that relate to a brief's findings, shown beside it.
export function RelatedDocuments({ token, trackingId, briefId, findings, onExpired }: {
  token: string; trackingId: string; briefId: string
  findings: { finding_ref: string; text: string }[]; onExpired: () => void
}) {
  const [linked, setLinked] = useState<number | null>(null)
  const [open, setOpen] = useState(false)
  const [related, setRelated] = useState<RelatedPassages | null>(null)
  const [error, setError] = useState('')
  const expired = useRef(onExpired); expired.current = onExpired
  function failed(cause: unknown) {
    if (cause instanceof LibraryError && cause.status === 401) expired.current()
    else setError(cause instanceof LibraryError ? cause.message : 'Related passages could not be loaded.')
  }
  useEffect(() => {
    const controller = new AbortController()
    void library.topicLinks(token, trackingId, controller.signal)
      .then(value => setLinked(value.documents.length + value.collections.length))
      .catch(() => { if (!controller.signal.aborted) setLinked(0) })
    return () => controller.abort()
  }, [token, trackingId])
  useEffect(() => {
    if (!open || related) return
    const controller = new AbortController()
    void library.related(token, trackingId, briefId, controller.signal).then(setRelated)
      .catch(cause => { if (!controller.signal.aborted) failed(cause) })
    return () => controller.abort()
  }, [open, related, token, trackingId, briefId])
  if (!linked) return null
  const finding = (ref: string) => findings.find(f => f.finding_ref === ref)?.text
  return <details className="related-documents" onToggle={event => setOpen((event.target as HTMLDetailsElement).open)}>
    <summary>Relevant to your documents</summary>
    <p className="note">Found by searching the documents linked here for what this brief reports. It is not part of the reviewed brief, and PIB has not checked how the two relate.</p>
    {error ? <p role="alert">{error}</p> : !related ? <p role="status">Searching your documents…</p> :
      !related.groups.length ? <p>No passage in your linked documents clearly relates to this brief.</p> :
      <ol>{related.groups.map(group => <li key={group.finding_ref}>
        {finding(group.finding_ref) && <p className="utterance"><strong>Brief:</strong> {finding(group.finding_ref)}</p>}
        {group.passages.map(p => <figure key={`${p.document_id}-${p.passage}`}>
          <blockquote className="utterance">{p.text}</blockquote>
          <figcaption>{p.title}{passageLocation(p.locator) ? `, ${passageLocation(p.locator)}` : ''}</figcaption>
        </figure>)}
      </li>)}</ol>}
  </details>
}
