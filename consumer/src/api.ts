export type FormationRecovery = {
  version: string
  phase: 'working' | 'repairing' | 'awaiting_input' | 'interrupted'
  reason: string
  run_id: string
  revision: number
  draft?: { kind: 'user_input'; text: string; run_id: string; revision: number } | null
  actions: string[]
  diagnostic_ref?: string | null
}
// Product API v0.1 browser projection only. No Runtime or vendor contracts.
export type User = { emailId: string; status: string; roles: string[] }
export type Session = { user: User; session: { expiresAt: string } }
export type Question = {
  id: string
  text: string
  options: { id: string; label: string }[]
  multiple: boolean
  allow_text: boolean
  allow_skip: boolean
}
export type Tracking = {
  message?: string | null
  recovery?: FormationRecovery | null
  id: string
  state: 'working' | 'needs_input' | 'saved' | 'error'
  question?: Question
  title?: string
  summary?: string
  description?: string
  frequency_label?: string
  details?: { key: string; label: string; value: string }[]
  unresolved_information?: string[]
  etag?: string
}
export type Answer = {
  question_id: string
  option_id?: string
  option_ids?: string[]
  message?: string
  skip?: boolean
}
export class ApiError extends Error {
  constructor(public status: number) {
    super('Request failed')
  }
}
// Browser authority is exclusively the same-origin HTTP-only cookie bridge.
const configuredOrigin = import.meta.env.VITE_PIB_API_ORIGIN
if (configuredOrigin && new URL(configuredOrigin).origin !== location.origin)
  throw new Error('Consumer session bridge must be same-origin')
export async function request<T>(
  path: string,
  body?: unknown,
  signal?: AbortSignal,
  options?: { etag?: string }
): Promise<T> {
  if (
    !/^\/(api\/v1\/tracking(?:\/trk_[a-f0-9]{32}(?:\/responses|\/changes|\/research(?:\/res_[a-f0-9]{32}(?:\/cancel)?)?|\/briefs(?:\/brf_[a-f0-9]{32}|\?before=brf_[a-f0-9]{32})?)?)?|auth\/(?:otp\/(?:request|verify)|logout)|me)$/.test(
      path
    )
  )
    throw new Error('Unsupported consumer route')
  const response = await fetch('/browser' + path, {
    method: body === undefined ? 'GET' : 'POST',
    cache: 'no-store',
    credentials: 'same-origin',
    redirect: 'error',
    signal,
    headers: {
      ...(options?.etag ? { 'If-Match': options.etag } : {}),
      ...(body === undefined ? {} : { 'Content-Type': 'application/json' })
    },
    ...(body === undefined ? {} : { body: JSON.stringify(body) })
  })
  if (!response.ok) throw new ApiError(response.status)
  if (response.status === 204) return undefined as T
  const value = await response.json()
  const etag = response.headers.get('etag')
  if (etag && value.id) value.etag = etag
  return value as T
}
