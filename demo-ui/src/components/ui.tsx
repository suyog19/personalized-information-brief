import type { ReactNode } from 'react'
import { DISPOSITION_TEXT, STATUS_LABEL } from '../analysis/run-view-model'
import type { Disposition, StageStatus } from '../analysis/run-view-model'
import { safeSourceUrl } from '../analysis/formatters'

export type Tone = 'ok' | 'caution' | 'bad' | 'neutral' | 'busy'
export const Badge = ({ tone, children }: { tone: Tone; children: ReactNode }) => <span className={`badge tone-${tone}`}>{children}</span>
export const DispositionBadge = ({ value }: { value: Disposition }) => <Badge tone={DISPOSITION_TEXT[value].tone}>{DISPOSITION_TEXT[value].label}</Badge>
const STAGE_TONE: Record<StageStatus, Tone> = { COMPLETED: 'ok', WITHHELD: 'bad', FAILED: 'bad', IN_PROGRESS: 'busy', CANCELLED: 'neutral', NOT_ENABLED: 'neutral', NOT_REACHED: 'neutral', NOT_OBSERVED: 'neutral', NOT_EXPOSED: 'neutral' }
export const StageBadge = ({ status }: { status: StageStatus }) => <Badge tone={STAGE_TONE[status]}>{STATUS_LABEL[status]}</Badge>

export function Callout({ tone = 'neutral', children, role }: { tone?: Tone; children: ReactNode; role?: 'status' | 'alert' }) {
  return <div className={`callout ${tone === 'neutral' ? '' : tone}`} role={role}>{children}</div>
}
export const Loading = ({ what }: { what: string }) => <p role="status"><span className="spinner" aria-hidden="true" /> Loading {what}…</p>
export function ErrorBox({ message, onRetry, retryLabel = 'Refresh' }: { message: string; onRetry?: () => void; retryLabel?: string }) {
  return <Callout tone="bad" role="alert"><p>{message}</p>{onRetry && <button className="outline" onClick={onRetry}>{retryLabel}</button>}</Callout>
}
export const Tiles = ({ tiles }: { tiles: { label: string; value: string; note?: string }[] }) =>
  <div className="tiles">{tiles.map(t => <div className="tile" key={t.label}><span>{t.label}</span><strong>{t.value}</strong>{t.note && <small>{t.note}</small>}</div>)}</div>

export function ExternalLink({ href, children }: { href?: string | null; children: ReactNode }) {
  const safe = safeSourceUrl(href)
  return safe ? <a href={safe} target="_blank" rel="noopener noreferrer">{children}</a> : <>{children}</>
}

// Horizontal bar chart. Always paired with a real table; the scope label is mandatory.
export type BarDatum = { label: string; value: number }
export function BarChart({ title, scope, bars, unit = '' }: { title: string; scope: string; bars: BarDatum[]; unit?: string }) {
  const max = Math.max(1, ...bars.map(b => b.value))
  const rowH = 30; const labelW = 220
  return <figure className="card" style={{ margin: 0 }}>
    <figcaption><strong>{title}</strong><br /><small>{scope}</small></figcaption>
    {!bars.length ? <p>No data in this scope.</p> : <>
      <div className="scroll-x"><svg className="bars" role="img" aria-label={`${title}. ${bars.map(b => `${b.label}: ${b.value}${unit}`).join('; ')}`}
        width="100%" viewBox={`0 0 640 ${bars.length * rowH + 4}`} preserveAspectRatio="xMinYMin meet">
        {bars.map((b, i) => <g key={b.label} transform={`translate(0 ${i * rowH})`}>
          <text x="0" y="19">{b.label.length > 32 ? `${b.label.slice(0, 31)}…` : b.label}<title>{b.label}</title></text>
          <rect className="bar" x={labelW} y="5" height="18" rx="4" width={Math.max(3, (b.value / max) * (640 - labelW - 60))} />
          <text x={labelW + Math.max(3, (b.value / max) * (640 - labelW - 60)) + 6} y="19">{b.value}{unit}</text>
        </g>)}
      </svg></div>
      <details><summary>View as table</summary>
        <table><caption className="sr-only">{title} — {scope}</caption><thead><tr><th>Category</th><th>Value</th></tr></thead>
          <tbody>{bars.map(b => <tr key={b.label}><td>{b.label}</td><td>{b.value}{unit}</td></tr>)}</tbody></table></details>
    </>}
  </figure>
}
