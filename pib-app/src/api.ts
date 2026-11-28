import type { Answer, BriefPage, Capabilities, FinalBrief, JudgeBudget, JudgeOverview, Judgment, KnowledgeChange, KnowledgeCorrection, KnowledgeView, ResearchAvailability, ResearchView, RunOutcomeListing, Session, TraceListing, Tracking, User, Workbench } from './types'
import { browserSession } from './config'

export class ApiError extends Error {
  constructor(public status: number, public code?: string) { super(`Request failed (${status})`) }
}

type Init = { body?: unknown; method?: string; etag?: string; signal?: AbortSignal }

// The public Platform DEV ingress uses its existing same-origin, HttpOnly bridge.
const bridgeRoute = /^\/(api\/v1\/tracking(?:\/trk_[a-f0-9]{32}(?:\/responses|\/changes|\/research(?:\/res_[a-f0-9]{32}\/cancel)?|\/briefs(?:\/brf_[a-f0-9]{32}|\?before=brf_[a-f0-9]{32})?)?)?|auth\/(?:otp\/(?:request|verify)|logout)|me)$/

export async function call<T>(path: string, token?: string, init: Init = {}): Promise<T> {
  if (browserSession && (!bridgeRoute.test(path) || init.method === 'DELETE')) throw new ApiError(404)
  const response = await fetch(browserSession ? '/browser' + path : path, {
    method: init.method ?? (init.body === undefined ? 'GET' : 'POST'), cache: 'no-store',
    credentials: browserSession ? 'same-origin' : 'omit', redirect: 'error', signal: init.signal,
    headers: {
      ...(!browserSession && token ? { Authorization: `Bearer ${token}` } : {}),
      ...(init.body === undefined ? {} : { 'Content-Type': 'application/json' }),
      ...(init.etag ? { 'If-Match': init.etag } : {}),
    },
    ...(init.body === undefined ? {} : { body: JSON.stringify(init.body) }),
  })
  if (!response.ok) {
    const payload = await response.json().catch(() => null)
    throw new ApiError(response.status, payload?.error?.code)
  }
  if (response.status === 204) return undefined as T
  const value = await response.json()
  const etag = response.headers.get('etag')
  if (etag && value && typeof value === 'object' && 'id' in value) (value as { etag?: string }).etag = etag
  return value as T
}

const seg = encodeURIComponent
const need = (id: string) => `/api/v1/tracking/${seg(id)}`
const knowledge = '/api/v1/knowledge'

export function createApi(token: string) {
  return {
    capabilities: (signal?: AbortSignal) => browserSession
      ? Promise.resolve<Capabilities>({ research_workbench: false })
      : call<Capabilities>('/api/v1/capabilities', token, { signal }),
    list: (signal?: AbortSignal) => call<{ items: Tracking[] }>('/api/v1/tracking', token, { signal }),
    read: (id: string, signal?: AbortSignal) => call<Tracking>(need(id), token, { signal }),
    create: (message: string, signal?: AbortSignal) => call<Tracking>('/api/v1/tracking', token, { body: { message }, signal }),
    respond: (id: string, answer: Answer) => call<Tracking>(`${need(id)}/responses`, token, { body: answer }),
    change: (id: string, etag: string, message: string, signal?: AbortSignal) =>
      call<Tracking>(`${need(id)}/changes`, token, { body: { message }, etag, signal }),
    remove: (id: string) => call<void>(need(id), token, { method: 'DELETE' }),
    research: (id: string, signal?: AbortSignal) => call<ResearchAvailability>(`${need(id)}/research`, token, { signal }),
    startResearch: (id: string, etag: string, body: unknown) => call<ResearchView>(`${need(id)}/research`, token, { body, etag }),
    cancelResearch: (id: string, run: string) => call<ResearchView>(`${need(id)}/research/${seg(run)}/cancel`, token, { body: {} }),
    workbench: (id: string, etag: string, run?: string, signal?: AbortSignal) =>
      call<Workbench>(`${need(id)}/workbench${run ? `?run_id=${seg(run)}` : ''}`, token, { etag, signal }),
    briefs: (id: string, before?: string, signal?: AbortSignal) => call<BriefPage>(`${need(id)}/briefs${before ? `?before=${seg(before)}` : ''}`, token, { signal }),
    brief: (id: string, briefId: string, signal?: AbortSignal) => call<FinalBrief>(`${need(id)}/briefs/${seg(briefId)}`, token, { signal }),
    judgments: (id: string, briefId: string, signal?: AbortSignal) =>
      call<JudgeOverview>(`${need(id)}/briefs/${seg(briefId)}/judgments`, token, { signal }),
    addJudgeBudget: (usd: number) => call<JudgeBudget>('/api/v1/brief-judge/budget', token, { body: { usd } }),
    runJudgment: (id: string, briefId: string) =>
      call<Judgment>(`${need(id)}/briefs/${seg(briefId)}/judgments`, token, { body: {} }),
    knowledge: (signal?: AbortSignal) => call<KnowledgeView>(knowledge, token, { signal }),
    changeKnowledge: ({ kind, ...fields }: KnowledgeChange, generation: number, key: string, signal: AbortSignal) =>
      call<KnowledgeView | KnowledgeCorrection | { knowledge: KnowledgeView }>(`${knowledge}/${kind}`, token, {
        body: { ...fields, expected_generation: generation, idempotency_key: key }, signal,
      }),
    correction: (id: string, signal: AbortSignal) => call<KnowledgeCorrection>(`${knowledge}/corrections/${seg(id)}`, token, { signal }),
    traces: (params: URLSearchParams, signal?: AbortSignal) => call<TraceListing>(`/api/v1/admin/llm-traces${params.size ? `?${params}` : ''}`, token, { signal }),
    traceOutcomes: (params: URLSearchParams, signal?: AbortSignal) => call<RunOutcomeListing>(`/api/v1/admin/llm-traces/outcomes${params.size ? `?${params}` : ''}`, token, { signal }),
    logout: () => call<void>('/auth/logout', token, { body: {} }),
  }
}
export type Api = ReturnType<typeof createApi>

export async function readSession(accessToken: string, signal?: AbortSignal): Promise<Session> {
  const result = await call<{ user: User; session?: { expiresAt: string } }>('/me', accessToken, { signal })
  const { user } = result
  if (user.status !== 'ACTIVE' || !(user.roles.includes('USER') || (!browserSession && user.roles.includes('ADMIN'))))
    throw new ApiError(403)
  return { accessToken, user, expiresAt: result.session?.expiresAt }
}
