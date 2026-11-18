import { useEffect, useMemo, useState } from 'react'
import type { ResearchView, RunEvent } from '../types'
import { orderedEvents, stageOfActor } from '../analysis/run-view-model'
import type { StageId } from '../analysis/run-view-model'
import { sentence, when } from '../analysis/formatters'
import { useReducedMotion } from '../hooks'

const COLLAPSE_AT = 150
const ICON: Record<string, string> = { researcher: '◇', tool: '⚙', evaluator: '⚖', composer: '✎', fidelity: '✓', publication: '▣', attention: '◎', application: '▢', runtime: '◈', knowledge: '❖' }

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

export function Timeline({ run, stageFilter, onSelectEvidence }: { run: ResearchView; stageFilter: StageId | null; onSelectEvidence?: (ref: string) => void }) {
  const reduced = useReducedMotion()
  const all = useMemo(() => orderedEvents(run), [run])
  const [actor, setActor] = useState('all')
  const [selected, setSelected] = useState<string | null>(null)
  const [expanded, setExpanded] = useState(false)
  const [replay, setReplay] = useState<{ mode: 'off' | 'playing' | 'paused'; shown: number }>({ mode: 'off', shown: 0 })
  const [speed, setSpeed] = useState(1)
  const actors = useMemo(() => [...new Set(all.map(e => e.actor))].sort(), [all])
  useEffect(() => { setSelected(null); setReplay({ mode: 'off', shown: 0 }) }, [all])
  const filtered = all.filter(e => (actor === 'all' || e.actor === actor) && (!stageFilter || stageOfActor(e.actor) === stageFilter))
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
  const current = filtered.find(e => e.event_ref === selected) ?? null
  const refs = current ? referenced(current, run) : null
  // Reduced motion: no autoplay. The reader steps through events manually.
  const begin = () => setReplay({ mode: reduced ? 'paused' : 'playing', shown: reduced ? 1 : 0 })
  const exit = () => setReplay({ mode: 'off', shown: 0 })

  return <section aria-labelledby="timeline-h">
    <h2 id="timeline-h">Recorded events</h2>
    <p className="note">{all.length} loaded event{all.length === 1 ? '' : 's'}. Order is the recorded sequence. Time between events is not a step duration.</p>
    <div className="toolbar" role="group" aria-label="Timeline controls">
      <label>Actor <select value={actor} onChange={e => setActor(e.target.value)}><option value="all">All actors</option>{actors.map(a => <option key={a} value={a}>{a}</option>)}</select></label>
      {!replaying ? <button className="outline" disabled={!filtered.length} onClick={begin}>{reduced ? 'Step through saved history' : '▷ Replay saved history'}</button> : <>
        {!reduced && playing && <button className="outline" onClick={() => setReplay(r => ({ ...r, mode: 'paused' }))}>Pause</button>}
        {!reduced && !playing && replay.shown < filtered.length && <button className="outline" onClick={() => setReplay(r => ({ ...r, mode: 'playing' }))}>Play</button>}
        {reduced && <button className="outline" disabled={replay.shown >= filtered.length} onClick={() => setReplay(r => ({ ...r, shown: r.shown + 1 }))}>Next event</button>}
        <button className="outline" onClick={begin}>Reset</button><button className="quiet" onClick={exit}>Show all</button>
        {!reduced && <label>Speed <select value={speed} onChange={e => setSpeed(Number(e.target.value))}><option value={0.5}>0.5×</option><option value={1}>1×</option><option value={2}>2×</option></select></label>}
        <span className="replay-label" role="status">Replaying saved history — {Math.min(replay.shown, filtered.length)} of {filtered.length}. Not live.</span>
      </>}
    </div>
    {!all.length ? <p>No research actions have been recorded yet.</p> : !filtered.length ? <p>No recorded events match these filters. The underlying record is unchanged.</p> :
      <div className="split">
        <ol className="timeline" aria-label="Recorded research events">{shown.map(e => <li key={e.event_ref} className={replaying ? 'fade-in' : undefined}>
          <button aria-current={selected === e.event_ref} onClick={() => setSelected(e.event_ref)}>
            <span className="seq" aria-hidden="true">{ICON[e.actor.toLowerCase()] ?? '•'}</span>
            <span><strong>{e.actor} · {sentence(e.kind)}</strong><br /><small>#{e.sequence} · {when(e.occurred_at)}</small><br />{e.summary}</span>
          </button></li>)}
          {collapsed && <li><button onClick={() => setExpanded(true)}>Show all {rows.length} events</button></li>}
        </ol>
        <aside className="card" aria-label="Selected event" aria-live="polite">
          {!current ? <p>Select an event to see its recorded detail.</p> : <>
            <h3>{sentence(current.kind)}</h3>
            <dl className="facts"><dt>Actor</dt><dd>{current.actor}</dd><dt>Recorded</dt><dd>{when(current.occurred_at)}</dd><dt>Sequence</dt><dd>{current.sequence}</dd>
              <dt>Stage</dt><dd>{stageOfActor(current.actor) ?? 'Unclassified (application / runtime)'}</dd></dl>
            <p className="utterance">{current.summary}</p>
            {refs && (refs.sources.length > 0 || refs.findings.length > 0) ? <>
              <h3>Referenced evidence</h3>
              <ul>{refs.sources.map(r => <li key={r}>{run.observations.find(o => o.observation_ref === r)?.source_title || 'Inspected source'}{onSelectEvidence && <> <button className="quiet" onClick={() => onSelectEvidence(r)}>Open in sources</button></>}</li>)}
                {refs.findings.map(r => <li key={r}>Finding {r}</li>)}</ul></> :
              <p className="note">This event carries no typed reference to an inspected source, so none is shown.</p>}
            {Object.keys(current.data).length > 0 && <details><summary>Recorded action details</summary><pre>{JSON.stringify(current.data, null, 2)}</pre></details>}
          </>}
        </aside>
      </div>}
  </section>
}
