import { Fragment, useEffect, useMemo, useState } from 'react'
import type { ResearchView, RunEvent } from '../types'
import { isKeyEvent, orderedEvents, stageOfEvent } from '../analysis/run-view-model'
import type { StageId } from '../analysis/run-view-model'
import { sentence, when } from '../analysis/formatters'
import { useReducedMotion } from '../hooks'

const COLLAPSE_AT = 150
const STAGE_NAME: Record<StageId, string> = { intent: 'Intent', research: 'Research', review: 'Independent review', attention: 'Attention', composer: 'Composer', fidelity: 'Fidelity', publication: 'Publication' }
const ICON: Record<string, string> = { researcher: '◇', tool: '⚙', evaluator: '⚖', composer: '✎', fidelity: '✓', publication: '▣', attention: '◎', application: '▢', runtime: '◈', model: '✦', knowledge: '❖' }

// Exact string equality with a known ref only: never similarity.
function referenced(event: RunEvent, run: ResearchView) {
  const sources = new Set(run.observations.map(o => o.observation_ref)); const findings = new Set(run.outcome?.findings.map(f => f.finding_ref) ?? [])
  const found = { sources: new Set<string>(), findings: new Set<string>() }
  const walk = (value: unknown, depth = 0) => {
    if (depth > 4) return
    if (typeof value === 'string') { if (sources.has(value)) found.sources.add(value); if (findings.has(value)) found.findings.add(value) }
    else if (Array.isArray(value)) value.forEach(v => walk(v, depth + 1))
    else if (value && typeof value === 'object') Object.values(value).forEach(v => walk(v, depth + 1))
  }
  walk(event.data)
  return { sources: [...found.sources], findings: [...found.findings] }
}

// Recorded facts: only primitive values actually present (and one level of a primitive-only object such as
// usage). Nothing is computed, renamed into a conclusion or inferred.
function facts(data: Record<string, unknown>): [string, string][] {
  const out: [string, string][] = []
  const prim = (v: unknown): v is string | number | boolean => ['string', 'number', 'boolean'].includes(typeof v)
  for (const [k, v] of Object.entries(data ?? {})) {
    if (prim(v)) { const text = String(v); if (text.length <= 140) out.push([k, text]) }
    else if (v && typeof v === 'object' && !Array.isArray(v)) {
      const inner = Object.entries(v as Record<string, unknown>).filter(([, x]) => prim(x))
      if (inner.length && inner.length <= 8) for (const [ik, iv] of inner) out.push([`${k}.${ik}`, String(iv)])
    }
  }
  return out.slice(0, 16)
}

export function Timeline({ run, stageFilter, onSelectEvidence }: { run: ResearchView; stageFilter: StageId | null; onSelectEvidence?: (ref: string) => void }) {
  const reduced = useReducedMotion()
  const all = useMemo(() => orderedEvents(run), [run])
  const [view, setView] = useState<'key' | 'all'>('key')
  const [actor, setActor] = useState('all')
  const [selected, setSelected] = useState<string | null>(null)
  const [expanded, setExpanded] = useState(false)
  const [replay, setReplay] = useState<{ mode: 'off' | 'playing' | 'paused'; shown: number }>({ mode: 'off', shown: 0 })
  const [speed, setSpeed] = useState(1)
  const base = useMemo(() => (view === 'key' ? all.filter(isKeyEvent) : all), [all, view])
  const actors = useMemo(() => [...new Set(base.map(e => e.actor))].sort(), [base])
  useEffect(() => { setSelected(null); setReplay({ mode: 'off', shown: 0 }) }, [all])
  useEffect(() => { if (actor !== 'all' && !actors.includes(actor)) setActor('all') }, [actors, actor])
  const filtered = base.filter(e => (actor === 'all' || e.actor === actor) && (!stageFilter || stageOfEvent(e) === stageFilter))
  const replaying = replay.mode !== 'off'
  const rows = replaying ? filtered.slice(0, replay.shown) : filtered
  // Replay is a traversal of events that were already recorded; it never implies live progress.
  const playing = replay.mode === 'playing' && replay.shown < filtered.length
  useEffect(() => {
    if (replay.mode !== 'playing') return
    if (replay.shown >= filtered.length) { setReplay(r => ({ ...r, mode: 'paused' })); return }
    const timer = setTimeout(() => setReplay(r => ({ ...r, shown: r.shown + 1 })), 700 / speed)
    return () => clearTimeout(timer)
  }, [replay.mode, replay.shown, speed, filtered.length])
  const collapsed = !replaying && !expanded && rows.length > COLLAPSE_AT
  const shown = collapsed ? rows.slice(0, 100) : rows
  // The detail pane never starts empty: it follows the replay, otherwise it shows the first event, until the reader picks one.
  const current = filtered.find(e => e.event_ref === selected) ?? (replaying ? rows.at(-1) : filtered[0]) ?? null
  const refs = current ? referenced(current, run) : null
  const currentStage = current ? stageOfEvent(current) : null
  const currentFacts = current ? facts(current.data) : []
  const hidden = all.length - all.filter(isKeyEvent).length
  // Reduced motion: no autoplay. The reader steps through events manually.
  const begin = () => { setSelected(null); setReplay({ mode: reduced ? 'paused' : 'playing', shown: reduced ? 1 : 0 }) }
  const exit = () => { setSelected(null); setReplay({ mode: 'off', shown: 0 }) }

  return <section aria-labelledby="timeline-h">
    <h2 id="timeline-h">Recorded events</h2>
    <p className="note">Order is the recorded sequence. Time between events is not a step duration.
      {' '}{view === 'key' ? <>Showing {base.length} key step{base.length === 1 ? '' : 's'} of {all.length} recorded events; {hidden} routine runtime and model-call receipts are hidden here. Nothing is removed from the record.</> : <>Showing all {all.length} recorded events.</>}</p>
    <div className="toolbar" role="group" aria-label="Timeline controls">
      <div role="group" aria-label="Event detail level">
        <button className={view === 'key' ? '' : 'outline'} aria-pressed={view === 'key'} onClick={() => setView('key')}>Key steps</button>{' '}
        <button className={view === 'all' ? '' : 'outline'} aria-pressed={view === 'all'} onClick={() => setView('all')}>All recorded events</button></div>
      <label>Actor <select value={actor} onChange={e => setActor(e.target.value)}><option value="all">All actors</option>{actors.map(a => <option key={a} value={a}>{a}</option>)}</select></label>
      {!replaying ? <button className="outline" disabled={!filtered.length} onClick={begin}>{reduced ? 'Step through saved history' : '▷ Replay saved history'}</button> : <>
        {!reduced && playing && <button className="outline" onClick={() => setReplay(r => ({ ...r, mode: 'paused' }))}>Pause</button>}
        {!reduced && !playing && replay.shown < filtered.length && <button className="outline" onClick={() => setReplay(r => ({ ...r, mode: 'playing' }))}>Play</button>}
        <button className="outline" disabled={replay.shown >= filtered.length || playing} onClick={() => setReplay(r => ({ ...r, mode: 'paused', shown: r.shown + 1 }))}>Next event</button>
        <button className="outline" onClick={begin}>Reset</button><button className="quiet" onClick={exit}>Show all</button>
        {!reduced && <label>Speed <select value={speed} onChange={e => setSpeed(Number(e.target.value))}><option value={0.5}>0.5×</option><option value={1}>1×</option><option value={2}>2×</option></select></label>}
        <span className="replay-label" role="status">Replaying saved history — {Math.min(replay.shown, filtered.length)} of {filtered.length}. Not live.</span>
      </>}
    </div>
    {!all.length ? <p>No research actions have been recorded yet.</p> : !filtered.length ? <p>No recorded events match these filters. The underlying record is unchanged.</p> :
      <div className="split">
        <ol className="timeline" aria-label="Recorded research events">{shown.map(e => { const st = stageOfEvent(e); return <li key={e.event_ref} className={replaying ? 'fade-in' : undefined}>
          <button aria-current={current?.event_ref === e.event_ref} onClick={() => setSelected(e.event_ref)}>
            <span className="seq" aria-hidden="true">{ICON[e.actor.toLowerCase()] ?? '•'}</span>
            <span><strong>{e.actor} · {sentence(e.kind)}</strong>{st && <small> · {STAGE_NAME[st]}</small>}<br /><small>#{e.sequence} · {when(e.occurred_at)}</small><br />{e.summary}</span>
          </button></li> })}
          {collapsed && <li><button onClick={() => setExpanded(true)}>Show all {rows.length} events</button></li>}
        </ol>
        <aside className="card" aria-label="Selected event" aria-live="polite">
          {!current ? <p>No event selected.</p> : <>
            <h3>{sentence(current.kind)}</h3>
            <dl className="facts"><dt>Actor</dt><dd>{current.actor}</dd><dt>Recorded</dt><dd>{when(current.occurred_at)}</dd><dt>Sequence</dt><dd>#{current.sequence}</dd>
              <dt>Stage</dt><dd>{currentStage ? STAGE_NAME[currentStage] : 'Not attributed to a stage (runtime or application)'}</dd></dl>
            <p className="utterance">{current.summary}</p>
            {currentFacts.length > 0 && <><h3>Recorded details</h3><dl className="facts">{currentFacts.map(([k, v]) => <Fragment key={k}><dt>{k.replace(/[._]/g, ' ')}</dt><dd>{v}</dd></Fragment>)}</dl></>}
            {refs && (refs.sources.length > 0 || refs.findings.length > 0) ? <>
              <h3>Referenced evidence</h3>
              <ul>{refs.sources.map(r => <li key={r}>{run.observations.find(o => o.observation_ref === r)?.source_title || 'Inspected source'}{onSelectEvidence && <> <button className="quiet" onClick={() => onSelectEvidence(r)}>Open in sources</button></>}</li>)}
                {refs.findings.map(r => <li key={r}>Finding {r}</li>)}</ul></> :
              <p className="note">This event carries no typed reference to an inspected source, so none is shown.</p>}
            {Object.keys(current.data).length > 0 && <details><summary>Full recorded data (JSON)</summary><pre>{JSON.stringify(current.data, null, 2)}</pre></details>}
          </>}
        </aside>
      </div>}
  </section>
}
