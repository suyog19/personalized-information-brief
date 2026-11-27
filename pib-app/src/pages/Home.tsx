import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { browserSession } from '../config'
import { ApiError } from '../api'
import { describeError, routeHref, useAuth, useLoad } from '../hooks'
import { Callout, ErrorBox, Loading } from '../components/ui'
import { PersonalizationInvitation } from './Knowledge'

const createPendingKey = 'pib-consumer-create-unacknowledged-v1'
function createPending() {
  try { return browserSession && sessionStorage.getItem(createPendingKey) === '1' }
  catch { return false }
}
function markPending(value: boolean) {
  if (!browserSession) return
  try {
    if (value) sessionStorage.setItem(createPendingKey, '1')
    else sessionStorage.removeItem(createPendingKey)
  } catch { /* The mounted view also remembers the pending state. */ }
}

export function Home({ go }: { go: (url: string) => void }) {
  const { api, capabilities, expire } = useAuth()
  const [message, setMessage] = useState(''); const [busy, setBusy] = useState(false); const [error, setError] = useState('')
  const creation = useRef<AbortController | null>(null)
  useEffect(() => () => creation.current?.abort(), [])
  const [uncertain, setUncertain] = useState(createPending)
  const list = useLoad(signal => api.list(signal), [])
  async function create(e: FormEvent) {
    e.preventDefault()
    if (creation.current || uncertain || !message.trim() || capabilities.issue) return
    const controller = new AbortController()
    creation.current = controller
    setBusy(true)
    setError('')
    markPending(true)
    try {
      const view = await api.create(message, controller.signal)
      if (controller.signal.aborted) return
      markPending(false)
      setMessage('')
      go('/r/' + view.id)
    } catch (cause) {
      if (controller.signal.aborted) return
      if (browserSession) {
        const explicitlyRejected = cause instanceof ApiError && [400, 401, 403, 429].includes(cause.status)
        if (explicitlyRejected) markPending(false)
        else {
          setUncertain(true)
          list.reload()
        }
      }
      if (cause instanceof ApiError && cause.status === 401) expire()
      else setError(cause instanceof ApiError && cause.status === 503 ? 'Execution is not available right now.' : describeError(cause))
    } finally {
      if (!controller.signal.aborted) {
        creation.current = null
        setBusy(false)
      }
    }
  }
  return <div>
    <section className="hero narrow" style={{ paddingLeft: 0 }}>
      <h1 tabIndex={-1}>What would you like to know?</h1>
      <p>Describe a topic, question or information need. PIB clarifies it with you first. Research starts only when you ask for it.</p>
      {capabilities.issue && <Callout tone="caution" role="status"><p style={{ margin: 0 }}>{capabilities.issue}</p></Callout>}
      {uncertain && <Callout tone="caution" role="status">
        <p>Check your saved requests before creating another. The last creation may have reached PIB.</p>
        <button disabled={!list.data || busy} onClick={() => { markPending(false); setUncertain(false) }}>
          I checked my requests; create a separate request
        </button>
      </Callout>}
      <form onSubmit={e => void create(e)}>
        <label htmlFor="ask">Your question or information need</label>
        <textarea id="ask" rows={5} maxLength={8000} value={message} disabled={busy || uncertain} required placeholder="For example: how are AI coding assistants being evaluated in real engineering work?" onChange={e => setMessage(e.target.value)} />
        <p><button disabled={busy || uncertain || !message.trim() || !!capabilities.issue}>{busy ? 'Working on it…' : 'Continue'}</button></p>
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
        {item.message && <small>{item.message}</small>}
        <small>{item.state === 'saved' ? 'Saved request' : item.state === 'needs_input' ? 'Needs your input' : item.state === 'working' ? 'In progress' : 'Not saved'}</small></a>)}</div>}
    </section>
  </div>
}
