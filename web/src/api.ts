export type User = { emailId: string; status: string; roles: string[] }
export type Session = { accessToken: string; user: User }
export type Question = {
  id: string; text: string; options: { id: string; label: string }[]
  allow_text: boolean; allow_skip: boolean; multiple: boolean
}
export type Tracking = {
  id: string; state: 'working' | 'needs_input' | 'saved' | 'error'
  question?: Question; title?: string; description?: string; summary?: string
  frequency_label?: string; etag?: string
  details?: { key: string; label: string; value: string }[]
  unresolved_information?: string[]
}
export type Answer = {
  question_id: string; message?: string; option_id?: string; option_ids?: string[]; skip?: boolean
}
export class ApiError extends Error {
  constructor(public status: number) { super('Request failed') }
}

export async function request<T>(path: string, token?: string, body?: unknown, signal?: AbortSignal,
  options?: { method?: string; etag?: string }): Promise<T> {
  const response = await fetch(path, {
    method: options?.method || (body === undefined ? 'GET' : 'POST'), cache: 'no-store', signal,
    headers: {
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(body === undefined ? {} : { 'Content-Type': 'application/json' }),
      ...(options?.etag ? { 'If-Match': options.etag } : {}),
    },
    ...(body === undefined ? {} : { body: JSON.stringify(body) }),
  })
  if (!response.ok) throw new ApiError(response.status)
  if (response.status === 204) return undefined as T
  const value = await response.json()
  const etag = response.headers.get('etag')
  if (etag && value.id) value.etag = etag
  return value as T
}

export type Narrative = { id: string; version: number; prose: string; basis: 'EXPLICIT' | 'OBSERVED' | 'INFERRED' | 'MIXED'; applicability: string }
export type KnowledgeView = {
  status: 'AVAILABLE' | 'EMPTY' | 'UNAVAILABLE'; generation?: number
  controls?: { learning_enabled: boolean; personalization_enabled: boolean; revision: number }
  narratives?: Narrative[]
}
export type Correction = { id: string; status: string; outcome?: string }

export type ResearchView = {
  id: string; tracking_id: string
  state: 'queued' | 'researching' | 'completed' | 'partial' | 'inconclusive' | 'failed' | 'cancelled' | 'superseded' | 'expired'
  briefing?: {
    title: string; summary: string; observed_through: string; limitations: string[]
    findings: { finding_ref: string; text: string; citation_observation_refs: string[] }[]
  }
  sources: { id: string; url: string; title?: string }[]
}
