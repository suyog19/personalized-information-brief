import { useState } from 'react'
import type { FormEvent } from 'react'
import { ApiError } from '../api'
import { describeError, routeHref, useAuth, useLoad } from '../hooks'
import { Callout, ErrorBox, Loading } from '../components/ui'
import { PersonalizationInvitation } from './Knowledge'

export function Home({ go }: { go: (url: string) => void }) {
  const { api, capabilities, expire } = useAuth()
  const [message, setMessage] = useState(''); const [busy, setBusy] = useState(false); const [error, setError] = useState('')
  const list = useLoad(signal => api.list(signal), [])
  async function create(e: FormEvent) {
    e.preventDefault(); setBusy(true); setError('')
    try { const view = await api.create(message); setMessage(''); go(`/r/${view.id}`) } catch (cause) {
      if (cause instanceof ApiError && cause.status === 401) expire(); else setError(cause instanceof ApiError && cause.status === 503 ? 'Execution is not available right now.' : describeError(cause))
    } finally { setBusy(false) }
  }
  return <div>
    <section className="hero narrow" style={{ paddingLeft: 0 }}>
      <h1 tabIndex={-1}>What would you like to know?</h1>
      <p>Describe a topic, question or information need. PIB clarifies it with you first. Research starts only when you ask for it.</p>
      {capabilities.issue && <Callout tone="caution" role="status"><p style={{ margin: 0 }}>{capabilities.issue}</p></Callout>}
      <form onSubmit={e => void create(e)}>
        <label htmlFor="ask">Your question or information need</label>
        <textarea id="ask" rows={5} maxLength={8000} value={message} disabled={busy} required placeholder="For example: how are AI coding assistants being evaluated in real engineering work?" onChange={e => setMessage(e.target.value)} />
        <p><button disabled={busy || !message.trim() || !!capabilities.issue}>{busy ? 'Working on it…' : 'Continue'}</button></p>
        <p className="note">Example wording only. Nothing here is a finished answer until research has run and been published.</p>
      </form>
      {error && <ErrorBox message={error} />}
    </section>
    <PersonalizationInvitation />
    <section aria-labelledby="mine-h"><h2 id="mine-h">Your requests</h2>
      {list.loading && <Loading what="your requests" />}
      {list.error && <ErrorBox message={list.error} onRetry={list.reload} />}
      {list.data && !list.data.items.length && <p>Nothing here yet. Ask your first question above.</p>}
      {list.data && list.data.items.length > 0 && <div className="grid">{list.data.items.map(item => <a key={item.id} className="card req-card" href={routeHref(`/r/${item.id}`)} onClick={e => { e.preventDefault(); go(`/r/${item.id}`) }}>
        <strong>{item.title || (item.state === 'needs_input' ? 'Needs your input' : item.state === 'working' ? 'Working on it…' : 'Could not be saved')}</strong>
        {item.summary && <small>{item.summary}</small>}
        <small>{item.state === 'saved' ? 'Saved request' : item.state === 'needs_input' ? 'Needs your input' : item.state === 'working' ? 'In progress' : 'Not saved'}</small></a>)}</div>}
    </section>
  </div>
}
