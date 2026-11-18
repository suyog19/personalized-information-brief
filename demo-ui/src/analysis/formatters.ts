// Unknown / absent is never rendered as zero.
export const UNKNOWN = 'Unknown'

export function num(value: unknown): string {
  return typeof value === 'number' && Number.isFinite(value) ? value.toLocaleString('en-US') : UNKNOWN
}
export function usd(value: unknown, digits = 4): string {
  return typeof value === 'number' && Number.isFinite(value) ? `USD ${value.toFixed(digits)}` : UNKNOWN
}
export function when(value: unknown): string {
  if (typeof value !== 'string' || !Number.isFinite(Date.parse(value))) return UNKNOWN
  return new Date(value).toLocaleString('en-GB', { dateStyle: 'medium', timeStyle: 'short' })
}
export const humanize = (value: string) => value.replaceAll('_', ' ').toLowerCase()
export const sentence = (value: string) => { const text = value.replace(/[._-]+/g, ' ').toLowerCase(); return text.charAt(0).toUpperCase() + text.slice(1) }

// Only http(s) without credentials; the synthetic snapshot host never becomes a link.
export function safeSourceUrl(value: string | null | undefined): string | undefined {
  if (!value) return undefined
  try {
    const url = new URL(value)
    return ['https:', 'http:'].includes(url.protocol) && !url.username && !url.password && url.hostname !== 'pib-snapshot.invalid' ? url.href : undefined
  } catch { return undefined }
}
export function hostOf(value: string | null | undefined): string | undefined {
  const url = safeSourceUrl(value)
  return url ? new URL(url).hostname : undefined
}
export function median(values: number[]): number | undefined {
  if (!values.length) return undefined
  const sorted = [...values].sort((a, b) => a - b)
  const mid = Math.floor(sorted.length / 2)
  return sorted.length % 2 ? sorted[mid] : (sorted[mid - 1] + sorted[mid]) / 2
}
