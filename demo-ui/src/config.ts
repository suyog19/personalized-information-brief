// Optional external URLs, configured only in this app's own environment (never read from the backend).
function safe(value: string | undefined): string | undefined {
  if (!value) return undefined
  try { const u = new URL(value); return ['http:', 'https:'].includes(u.protocol) && !u.username ? u.href : undefined } catch { return undefined }
}
export const legacyUrl = safe(import.meta.env.VITE_DEMO_UI_LEGACY_URL as string | undefined)
export const legacyAdminUrl = legacyUrl ? new URL('/admin/executions', legacyUrl).href : undefined
