// Product API v0.1 browser projection only. No Runtime or vendor contracts.
export type User = { emailId: string; status: string; roles: string[] }
export type Session = { accessToken: string; user: User }
export type Question = {
  id: string
  text: string
  options: { id: string; label: string }[]
  multiple: boolean
  allow_text: boolean
  allow_skip: boolean
}
export type Tracking = {
  id: string
  state: 'working' | 'needs_input' | 'saved' | 'error'
  question?: Question
  title?: string
  summary?: string
  description?: string
  frequency_label?: string
  details?: { key: string; label: string; value: string }[]
  unresolved_information?: string[]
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
function origin(value: string | undefined) {
  if (!value) return ''
  const url = new URL(value)
  if (
    url.protocol !== 'https:' ||
    url.username ||
    url.password ||
    url.pathname !== '/' ||
    url.search ||
    url.hash
  )
    throw new Error('API origin must be an HTTPS origin')
  return url.origin
}
// One configured ingress routes /auth and /me to Platform, /api to PIB.
// Default same-origin transport avoids inventing cross-origin IAM policy.
const apiOrigin = origin(import.meta.env.VITE_PIB_API_ORIGIN)
export async function request<T>(
  path: string,
  token?: string,
  body?: unknown,
  signal?: AbortSignal
): Promise<T> {
  if (
    !/^\/(api\/v1\/tracking(?:\/trk_[a-f0-9]{32}(?:\/responses)?)?|auth\/(?:otp\/(?:request|verify)|logout)|me)$/.test(
      path
    )
  )
    throw new Error('Unsupported consumer route')
  const response = await fetch(apiOrigin + path, {
    method: body === undefined ? 'GET' : 'POST',
    cache: 'no-store',
    credentials: 'omit',
    redirect: 'error',
    signal,
    headers: {
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(body === undefined ? {} : { 'Content-Type': 'application/json' })
    },
    ...(body === undefined ? {} : { body: JSON.stringify(body) })
  })
  if (!response.ok) throw new ApiError(response.status)
  return response.status === 204
    ? (undefined as T)
    : ((await response.json()) as T)
}
