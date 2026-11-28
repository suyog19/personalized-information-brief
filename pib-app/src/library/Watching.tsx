import { useState } from 'react'
import { routeHref } from '../hooks'
import { Badge } from '../components/ui'
import { LibraryError, checkOutcomeText, library, usd, verdictText } from './api'
import type { Assumption, CompareCadence, WatchList } from './api'
import { BackLink, Messages, compareText, day, useAction, useLibraryLoad, useToken, watchStatus } from './shared'

type Filter = 'all' | 'holds' | 'quiet' | 'paused'
const FILTERS: { id: Filter; label: string }[] = [{ id: 'all', label: 'All' }, { id: 'holds', label: 'Holds' }, { id: 'quiet', label: 'No news' }, { id: 'paused', label: 'Paused' }]
const tomorrow = () => new Date(Date.now() + 86_400_000).toISOString().slice(0, 10)

/** Everything about watching on one page: what needs review first, then every statement, with settings beside them. */
export function Watching({ go }: { go: (url: string) => void }) {
  const token = useToken()
  const action = useAction()
  const list = useLibraryLoad<WatchList>(signal => library.watchList(token, signal), [token])
  const [filter, setFilter] = useState<Filter>('all')
  const [open, setOpen] = useState<string | null>(null)
  const value = list.data
  const review = value?.assumptions.filter(a => a.latest_check?.challenged && !a.paused && !a.ended) ?? []
  const shown = (value?.assumptions ?? []).filter(a => {
    const s = watchStatus(a).label
    return filter === 'all' || (filter === 'holds' && s === 'Holds') || (filter === 'paused' && (s === 'Paused' || s === 'Ended'))
      || (filter === 'quiet' && !['Holds', 'Paused', 'Ended', 'Review'].includes(s))
  })

  async function change<T>(work: () => Promise<T>, done: string) {
    const ok = await action.run(async () => { await work(); return true }, done)
    if (ok) list.reload()
  }
  async function prefer(changes: Partial<WatchList['preferences']>) {
    const preferences = await action.run(() => library.setWatchPreferences(token, changes))
    if (preferences && value) list.setData({ ...value, preferences })
  }
  async function checkNow(a: Assumption) {
    await change(async () => {
      const result = await library.checkNow(token, a.id)
      if (result.outcome !== 'COMPARED') throw new LibraryError(409, result.outcome, checkOutcomeText[result.outcome])
    }, checkOutcomeText.COMPARED)
  }

  const used = value ? Math.min(100, value.monthly.max_usd ? (value.monthly.used_usd / value.monthly.max_usd) * 100 : 100) : 0

  return <div className="lib">
    <BackLink go={go} />
    <div className="lib-head">
      <h1 tabIndex={-1}>Watching</h1>
      <p className="lib-sub">Statements from your documents that PIB checks against new briefs. You only need to act on the ones that need review.</p>
    </div>
    <Messages error={action.error} notice={action.notice} />
    {list.loading && <p role="status">Loading what you watch…</p>}
    {list.error && <Messages error={list.error} notice="" />}
    {value && !value.assumptions.length && <div className="card lib-pad">
      <p style={{ marginTop: 0 }}>You are not watching anything yet.</p>
      <p className="note">Open a document and press <strong>Watch</strong> on a statement, or press <strong>Watch</strong> next to a sentence of an answer.</p>
      <button onClick={() => go('/documents')}>Go to My documents</button>
    </div>}

    {value && !!value.assumptions.length && <div className="lib-columns">
      <div className="lib-main-col">
        {!!review.length && <section aria-labelledby="lib-review-h">
          <h2 id="lib-review-h">Needs your review <span className="note">· {review.length}</span></h2>
          {review.map(a => <ReviewCard key={a.id} a={a} go={go} />)}
        </section>}

        <section className="card lib-all" aria-labelledby="lib-all-h">
          <div className="lib-docs-head">
            <h2 id="lib-all-h">All statements <span className="note">· {value.assumptions.length}</span></h2>
            <div className="lib-chips" role="group" aria-label="Show">{FILTERS.map(f =>
              <button key={f.id} className={`lib-chip${filter === f.id ? ' on' : ''}`} aria-pressed={filter === f.id} onClick={() => setFilter(f.id)}>{f.label}</button>)}</div>
          </div>
          {!shown.length && <p className="lib-pad">Nothing here.</p>}
          <ul className="lib-rows">{shown.map(a => {
            const s = watchStatus(a)
            const expanded = open === a.id
            return <li key={a.id} className="lib-watch-row">
              <div className="lib-row">
                <span className="lib-status"><Badge tone={s.tone}>{s.label}</Badge></span>
                <span className="lib-row-main"><strong>{a.statement}</strong>
                  <small>{a.origin === 'OWNER' ? 'Your statement · ' : ''}{a.document_title ?? 'Deleted document'} · {s.detail}{a.last_compared_at ? ` · compared ${day(a.last_compared_at)}` : ''}</small></span>
                {!a.ended && <button className="quiet" onClick={() => void change(() => library.watchSettings(token, a.id, { paused: !a.paused }),
                  a.paused ? 'Resumed. Only the newest brief published while paused will be compared.' : 'Paused.')}>{a.paused ? 'Resume' : 'Pause'}</button>}
                <button className="quiet" aria-expanded={expanded} aria-label={`Manage ${a.statement}`} onClick={() => setOpen(expanded ? null : a.id)}>{expanded ? 'Close' : 'Manage'}</button>
              </div>
              {expanded && <Manage a={a} estimate={value.check_estimate_usd} busy={action.busy}
                onCompare={c => void change(() => library.watchSettings(token, a.id, { compare_cadence: c }), 'Comparison timing saved.')}
                onUntil={u => void change(() => library.watchSettings(token, a.id, { watch_until: u || null }), u ? 'End date saved.' : 'End date removed.')}
                onCheck={() => void checkNow(a)}
                onStop={() => void change(() => library.unwatch(token, a.id), 'Stopped watching. Its request stays under My requests until you remove it.')} />}
            </li>
          })}</ul>
        </section>
      </div>

      <aside className="card lib-pad lib-side lib-settings" aria-labelledby="lib-settings-h">
        <h2 id="lib-settings-h">Watch settings</h2>
        <label className="lib-switch"><input type="checkbox" checked={value.preferences.paused_all} disabled={action.busy}
          onChange={e => void prefer({ paused_all: e.target.checked })} />Pause all watching</label>
        <label className="lib-switch"><input type="checkbox" checked={value.preferences.alert_only_challenged} disabled={action.busy}
          onChange={e => void prefer({ alert_only_challenged: e.target.checked })} />On briefs, show only possible changes</label>
        <div>
          <p className="lib-label">This month</p>
          <div className="meter" role="img" aria-label={`${usd(value.monthly.used_usd)} of ${usd(value.monthly.max_usd)} used`}><div style={{ width: `${used}%` }} /></div>
          <p className="note lib-tight">{usd(value.monthly.used_usd)} of {usd(value.monthly.max_usd)} used for comparisons
            {value.check_estimate_usd !== null ? ` · about ${usd(value.check_estimate_usd)} at most each` : ''}</p>
        </div>
        <p className="note lib-tight">Watching {value.watched} of at most {value.watch_limit} statements. {value.label}</p>
      </aside>
    </div>}
  </div>
}

function ReviewCard({ a, go }: { a: Assumption; go: (url: string) => void }) {
  const check = a.latest_check!
  return <article className="card lib-review">
    <div className="lib-statement-tags"><Badge tone="caution">{check.verdict === 'CONTRADICTS' ? 'Contradicted' : 'May have changed'}</Badge>
      <span className="note">{a.document_title ?? 'Deleted document'} · compared {day(check.checked_at)}</span></div>
    <p className="lib-statement-text">{a.statement}</p>
    <div className="lib-compare">
      <div><p className="lib-label">Your document says</p><p>{check.statement_quote ? `“${check.statement_quote}”` : a.quote ? `“${a.quote}”` : a.statement}</p></div>
      <div className="brief"><p className="lib-label">The new brief says</p><p>{check.finding_quote ? `“${check.finding_quote}”` : verdictText[check.verdict]}</p></div>
    </div>
    {check.explanation && <p className="note lib-tight">Why: {check.explanation}</p>}
    <div className="toolbar">
      {a.tracking_id && <a className="btn" href={routeHref(`/r/${a.tracking_id}?tab=brief`)} onClick={e => { e.preventDefault(); go(`/r/${a.tracking_id}?tab=brief`) }}>Open brief</a>}
      <a className="btn quiet" href={routeHref(`/documents/${a.document_id}`)} onClick={e => { e.preventDefault(); go(`/documents/${a.document_id}`) }}>Open document</a>
    </div>
  </article>
}

function Manage({ a, estimate, busy, onCompare, onUntil, onCheck, onStop }: {
  a: Assumption; estimate: number | null; busy: boolean
  onCompare: (c: CompareCadence) => void; onUntil: (u: string) => void; onCheck: () => void; onStop: () => void
}) {
  const [until, setUntil] = useState(a.watch_until ?? '')
  const [confirm, setConfirm] = useState<'' | 'check' | 'stop'>('')
  return <div className="lib-manage-row">
    <p className="note lib-tight">Searching for: {a.approved_queries?.join(' · ') || '—'}{a.search_cadence ? ` · ${a.search_cadence.toLowerCase()}` : ''} · {a.checks === 1 ? '1 brief compared' : `${a.checks} briefs compared`}</p>
    <div className="two">
      <div><label htmlFor={`cmp-${a.id}`}>Compare</label>
        <select id={`cmp-${a.id}`} value={a.compare_cadence} disabled={busy || a.ended} onChange={e => onCompare(e.target.value as CompareCadence)}>
          {(Object.keys(compareText) as CompareCadence[]).map(k => <option key={k} value={k}>{compareText[k]}</option>)}</select></div>
      <div><label htmlFor={`until-${a.id}`}>Stop watching on</label>
        <input id={`until-${a.id}`} type="date" min={tomorrow()} value={until} disabled={busy || a.ended}
          onChange={e => setUntil(e.target.value)} onBlur={() => { if (until !== (a.watch_until ?? '')) onUntil(until) }} /></div>
    </div>
    {confirm === 'check' ? <div role="group" aria-label="Confirm check now" className="lib-confirm">
      Compare the newest brief now? This uses one AI call{estimate !== null ? `, about ${usd(estimate)} at most` : ''}.
      <button onClick={() => { setConfirm(''); onCheck() }}>Compare now</button><button className="quiet" onClick={() => setConfirm('')}>Cancel</button></div>
      : confirm === 'stop' ? <div role="group" aria-label="Confirm stop watching" className="lib-confirm">
        Stop watching this statement?
        <button className="danger" onClick={() => { setConfirm(''); onStop() }}>Stop watching</button><button className="quiet" onClick={() => setConfirm('')}>Keep watching</button></div>
      : <div className="toolbar">
        {!a.ended && !a.paused && <button className="outline" disabled={busy} onClick={() => setConfirm('check')}>Check now</button>}
        <button className="quiet" disabled={busy} onClick={() => setConfirm('stop')}>Stop watching</button>
      </div>}
  </div>
}
