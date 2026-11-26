import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { LibraryError, library, usd } from './api'
import type { AnswerLimit, WatchLimit } from './api'
import { Messages, useAction, useToken } from './shared'

// Admin only: the Ask My Knowledge answer limit and the Assumption Watch monthly cap, kept out of the way
// in one folded section. Both are optimistic-version writes on the existing Admin endpoints.

export function LibraryLimits({ onChanged }: { onChanged: () => void }) {
  const token = useToken()
  const action = useAction()
  const [open, setOpen] = useState(false)
  const [limit, setLimit] = useState<AnswerLimit | null>(null)
  const [watch, setWatch] = useState<WatchLimit | null>(null)
  const [calls, setCalls] = useState(''); const [dollars, setDollars] = useState(''); const [monthly, setMonthly] = useState('')
  useEffect(() => {
    if (!open) return
    void action.run(async () => {
      const value = await library.limit(token)
      setLimit(value); setCalls(String(value.max_calls)); setDollars(String(value.max_usd))
      try { const w = await library.watchLimit(token); setWatch(w); setMonthly(String(w.max_usd_month)) }
      catch (cause) { if (!(cause instanceof LibraryError && cause.status === 404)) throw cause }
    })
  }, [open]) // eslint-disable-line react-hooks/exhaustive-deps

  async function saveAnswers(event: FormEvent) {
    event.preventDefault()
    if (!limit) return
    const maxCalls = Number(calls), maxUsd = Number(dollars)
    if (!Number.isInteger(maxCalls) || maxCalls < 0 || !Number.isFinite(maxUsd) || maxUsd < 0) { action.setError('Enter whole calls and a dollar amount of 0 or more.'); return }
    const value = await action.run(() => library.changeLimit(token, maxCalls, Math.round(maxUsd * 100) / 100, limit.version), 'Answer limit saved.')
    if (value) { setLimit(value); onChanged() }
  }
  async function saveWatch(event: FormEvent) {
    event.preventDefault()
    if (!watch) return
    const amount = Number(monthly)
    if (!Number.isFinite(amount) || amount < 0) { action.setError('Enter a dollar amount of 0 or more.'); return }
    const value = await action.run(() => library.changeWatchLimit(token, Math.round(amount * 100) / 100, watch.version), 'Monthly watch limit saved.')
    if (value) setWatch(value)
  }

  return <details className="card lib-limits" onToggle={e => setOpen((e.target as HTMLDetailsElement).open)}>
    <summary>Administrator: Ask My Knowledge limits</summary>
    <Messages error={action.error} notice={action.notice} />
    {!limit ? (open && !action.error && <p role="status">Loading limits…</p>) : <div className="two">
      <form onSubmit={e => void saveAnswers(e)} aria-label="Ask My Knowledge limit">
        <h3>Answers</h3>
        <p className="note">{limit.note}</p>
        <label htmlFor="lim-calls">AI calls (about 2 per question)</label>
        <input id="lim-calls" type="number" min={0} step={1} value={calls} onChange={e => setCalls(e.target.value)} />
        <label htmlFor="lim-usd">Dollars</label>
        <input id="lim-usd" type="number" min={0} step={0.01} value={dollars} onChange={e => setDollars(e.target.value)} />
        <p className="note">Used: {limit.used_calls} calls, {usd(limit.used_usd)}
          {limit.unknown_charges > 0 && ` · ${limit.unknown_charges} uncertain ${limit.unknown_charges === 1 ? 'charge' : 'charges'} counted at full reservation`}
          {limit.shared_wallet && ` · shared demo allowance ${usd(limit.shared_wallet.used_or_held_usd)} of ${usd(limit.shared_wallet.max_usd)} used or held`}</p>
        <button disabled={action.busy}>Save answer limit</button>
      </form>
      {watch && <form onSubmit={e => void saveWatch(e)} aria-label="Assumption Watch monthly limit">
        <h3>Watching</h3>
        <p className="note">{watch.note}</p>
        <label htmlFor="lim-month">Dollars per month</label>
        <input id="lim-month" type="number" min={0} step={0.01} value={monthly} onChange={e => setMonthly(e.target.value)} />
        <p className="note">Used this month: {usd(watch.used_usd_month)}{watch.check_estimate_usd !== null && ` · about ${usd(watch.check_estimate_usd)} at most per comparison`}</p>
        <button disabled={action.busy}>Save monthly limit</button>
      </form>}
    </div>}
  </details>
}
