// Compact HTML charts for the Admin analysis. Text stays at body size at any width (no scaled SVG).
// Every chart carries a visible legend or labels plus a table view, so identity is never colour alone.
import type { ReactNode } from 'react'

// Validated (dataviz validator, light surface #ffffff): adjacent CVD ΔE ≥ 9, normal-vision ΔE ≥ 17.
// Light hues sit below 3:1 on white, so every part also has a printed label, legend entry and table row.
export type Swatch = { color: string; ink: string }
const LIGHT_INK = '#ffffff', DARK_INK = '#172c29'
export const CATEGORICAL: Swatch[] = [
  { color: '#2a78d6', ink: LIGHT_INK }, { color: '#eb6834', ink: DARK_INK }, { color: '#1baf7a', ink: DARK_INK },
  { color: '#eda100', ink: DARK_INK }, { color: '#e87ba4', ink: DARK_INK }, { color: '#008300', ink: LIGHT_INK },
  { color: '#6250d6', ink: LIGHT_INK },
]
export const STATUS: Record<'good' | 'caution' | 'bad' | 'neutral', Swatch> = {
  good: { color: '#2f8f5f', ink: LIGHT_INK }, caution: { color: '#d39b3a', ink: DARK_INK },
  bad: { color: '#c4524b', ink: LIGHT_INK }, neutral: { color: '#7d8a91', ink: LIGHT_INK },
}

const fmtInt = (v: number) => Math.round(v).toLocaleString('en-US')
const share = (v: number, total: number) => (total ? (v / total) * 100 : 0)
const pctText = (p: number) => (p > 0 && p < 1 ? '<1%' : `${Math.round(p)}%`)

function Figure({ title, scope, children, table }: { title: string; scope?: string; children: ReactNode; table: ReactNode }) {
  return <figure className="chart">
    <figcaption><strong>{title}</strong>{scope && <><br /><small>{scope}</small></>}</figcaption>
    {children}
    <details><summary>View as table</summary>{table}</details>
  </figure>
}

/** One whole split into ≤ 6 parts. Share printed inside a block when it fits; amounts in the legend. */
export type Part = { key: string; label: string; value: number; swatch: Swatch }
export function SegmentedBar({ title, scope, parts, format = fmtInt }: { title: string; scope?: string; parts: Part[]; format?: (v: number) => string }) {
  const shown = parts.filter(p => p.value > 0)
  const total = shown.reduce((a, p) => a + p.value, 0)
  const describe = (p: Part) => `${p.label}: ${format(p.value)} (${pctText(share(p.value, total))})`
  return <Figure title={title} scope={scope} table={<table><caption className="sr-only">{title}</caption>
    <thead><tr><th>Part</th><th>Amount</th><th>Share</th></tr></thead>
    <tbody>{shown.map(p => <tr key={p.key}><td>{p.label}</td><td>{format(p.value)}</td><td>{pctText(share(p.value, total))}</td></tr>)}</tbody></table>}>
    {!total ? <p className="note">No data in this selection.</p> : <>
      <div className="segbar" role="img" aria-label={`${title}. ${shown.map(describe).join('; ')}`}>
        {shown.map(p => { const s = share(p.value, total)
          return <span key={p.key} className="seg" tabIndex={0} title={describe(p)} aria-label={describe(p)}
            style={{ flexGrow: p.value, background: p.swatch.color, color: p.swatch.ink }}>{s >= 9 ? pctText(s) : ''}</span> })}
      </div>
      <ul className="legend">{shown.map(p => <li key={p.key}><span className="swatch" style={{ background: p.swatch.color }} aria-hidden="true" />{p.label} <span className="muted">{format(p.value)}</span></li>)}</ul>
    </>}
  </Figure>
}

/** Ordered categories (steps, time buckets) as columns. Muted columns are context drawn in grey. */
export type Column = { label: string; value: number; note?: string; muted?: boolean }
export function ColumnChart({ title, scope, columns, format = fmtInt, mutedLegend, noteHeader = 'Detail' }: {
  title: string; scope?: string; columns: Column[]; format?: (v: number) => string; mutedLegend?: string; noteHeader?: string
}) {
  const max = Math.max(1, ...columns.map(c => c.value))
  const labelAll = columns.length <= 12
  const peak = columns.reduce((best, c, i) => (c.value > columns[best].value ? i : best), 0)
  return <Figure title={title} scope={scope} table={<table><caption className="sr-only">{title}</caption>
    <thead><tr><th>Category</th><th>Value</th>{columns.some(c => c.note) && <th>{noteHeader}</th>}</tr></thead>
    <tbody>{columns.map(c => <tr key={c.label}><td>{c.label}</td><td>{format(c.value)}</td>{columns.some(x => x.note) && <td>{c.note ?? ''}</td>}</tr>)}</tbody></table>}>
    {!columns.length ? <p className="note">No data in this selection.</p> : <>
      <div className="colchart scroll-x" role="img" aria-label={`${title}. ${columns.map(c => `${c.label}: ${format(c.value)}${c.note ? ` (${c.note})` : ''}`).join('; ')}`}>
        {columns.map((c, i) => <div key={c.label} className={`col${c.muted ? ' muted' : ''}`} tabIndex={0} title={`${c.label}: ${format(c.value)}${c.note ? ` · ${c.note}` : ''}`}>
          <span className="plot"><span className="bar" style={{ height: `${Math.max(2, (c.value / max) * 100)}%` }}>
            <span className="cap">{labelAll || i === peak || i === columns.length - 1 ? format(c.value) : ''}</span></span></span>
          <span className="tick">{c.label}</span>
        </div>)}
      </div>
      {mutedLegend && columns.some(c => c.muted) && <ul className="legend"><li><span className="swatch muted-swatch" aria-hidden="true" />{mutedLegend}</li></ul>}
    </>}
  </Figure>
}

/** A thin bar and figure inside a table cell, for ranked lists that would otherwise need a full chart row each. */
export function InlineBar({ value, max, text }: { value: number; max: number; text?: string }) {
  return <span className="inline-bar"><span className="track" aria-hidden="true"><span className="fill" style={{ width: `${max ? Math.max(3, (value / max) * 100) : 0}%` }} /></span>
    <span className="figure">{text ?? fmtInt(value)}</span></span>
}
