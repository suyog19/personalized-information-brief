import type { Answer, BriefPage, Capabilities, FinalBrief, MonitoringView, ResearchAvailability, ResearchView, Session, Tracking, TraceListing, User, Workbench } from './types'

export class ApiError extends Error {
  constructor(public status: number) { super(`Request failed (${status})`) }
}

type Init = { body?: unknown; method?: string; etag?: string; signal?: AbortSignal }

// Credentials live only in React memory and are sent as a bearer header. Nothing touches browser storage.
async function call<T>(path: string, token?: string, init: Init = {}): Promise<T> {
  const response = await fetch(path, {
    method: init.method ?? (init.body === undefined ? 'GET' : 'POST'), cache: 'no-store', credentials: 'omit', signal: init.signal,
    headers: {
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(init.body === undefined ? {} : { 'Content-Type': 'application/json' }),
      ...(init.etag ? { 'If-Match': init.etag } : {}),
    },
    ...(init.body === undefined ? {} : { body: JSON.stringify(init.body) }),
  })
  if (!response.ok) throw new ApiError(response.status)
  if (response.status === 204) return undefined as T
  const value = await response.json()
  const etag = response.headers.get('etag')
  if (etag && value && typeof value === 'object' && 'id' in value) (value as { etag?: string }).etag = etag
  return value as T
}

const seg = encodeURIComponent
const need = (id: string) => `/api/v1/tracking/${seg(id)}`

export function createApi(token: string) {
  return {
    capabilities: (signal?: AbortSignal) => call<Capabilities>('/api/v1/capabilities', token, { signal }),
    list: (signal?: AbortSignal) => call<{ items: Tracking[] }>('/api/v1/tracking', token, { signal }),
    read: (id: string, signal?: AbortSignal) => call<Tracking>(need(id), token, { signal }),
    create: (message: string) => call<Tracking>('/api/v1/tracking', token, { body: { message } }),
    respond: (id: string, answer: Answer) => call<Tracking>(`${need(id)}/responses`, token, { body: answer }),
    remove: (id: string) => call<void>(need(id), token, { method: 'DELETE' }),
    research: (id: string, signal?: AbortSignal) => call<ResearchAvailability>(`${need(id)}/research`, token, { signal }),
    startResearch: (id: string, etag: string, body: unknown) => call<ResearchView>(`${need(id)}/research`, token, { body, etag }),
    cancelResearch: (id: string, run: string) => call<ResearchView>(`${need(id)}/research/${seg(run)}/cancel`, token, { body: {} }),
    workbench: (id: string, etag: string, run?: string, signal?: AbortSignal) =>
      call<Workbench>(`${need(id)}/workbench${run ? `?run_id=${seg(run)}` : ''}`, token, { etag, signal }),
    briefs: (id: string, before?: string, signal?: AbortSignal) => call<BriefPage>(`${need(id)}/briefs${before ? `?before=${seg(before)}` : ''}`, token, { signal }),
    brief: (id: string, briefId: string, signal?: AbortSignal) => call<FinalBrief>(`${need(id)}/briefs/${seg(briefId)}`, token, { signal }),
    monitoring: (id: string, signal?: AbortSignal) => call<MonitoringView>(`${need(id)}/monitoring`, token, { signal }),
    traces: (params: URLSearchParams, signal?: AbortSignal) => call<TraceListing>(`/api/v1/admin/llm-traces${params.size ? `?${params}` : ''}`, token, { signal }),
    logout: () => call<void>('/auth/logout', token, { body: {} }),
  }
}
export type Api = ReturnType<typeof createApi>

// The local Academic Demo accepts an unverified email and issues an in-memory bearer.
// The backend enforces that this is loopback/demo-only; this UI cannot widen that.
export async function demoLogin(emailId: string): Promise<Session> {
  const { accessToken } = await call<{ accessToken: string }>('/auth/local/login', undefined, { body: { emailId } })
  const me = await call<{ user: User }>('/me', accessToken)
  if (me.user.status !== 'ACTIVE' || !me.user.roles.includes('USER')) throw new ApiError(403)
  return { accessToken, user: me.user }
}
