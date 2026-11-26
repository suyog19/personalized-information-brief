// Ask My Knowledge (Library) client for the demo UI: the same endpoints and payloads as web/src/library-api.ts.
// Errors keep the server's safe code and message. A LibraryError is an ApiError, so useLoad ends the session on 401.
import { ApiError } from '../api'

export type IngestionStatus = 'PENDING' | 'PROCESSING' | 'READY' | 'FAILED'
export type LibraryDocument = {
  id: string; title: string; searchable: boolean; collections: string[]
  linked_tracking_ids?: string[]
  assumptions?: { watched: number; challenged: number; proposed: number }
  created_at: string; updated_at: string
  latest: {
    version: number; filename: string; media_type: string; byte_size: number
    status: IngestionStatus; failure_code: string | null
    pages_or_slides: number | null; passages: number | null
    uploaded_at: string; processed_at: string | null
  }
}
export type LibraryCollection = { id: string; name: string; documents: number }
export type AnswerUsage = { max_calls: number; max_usd: number; used_calls: number; used_usd: number; approximate_questions_left: number }
export type LibraryOverview = {
  usage: { bytes: number; byte_limit: number; documents: number; document_limit: number; file_byte_limit: number }
  documents: LibraryDocument[]
  collections: LibraryCollection[]
  answers?: AnswerUsage
  assumption_watch?: { watched: number; challenged: number }
}
export type Scope = { collection_id?: string; document_ids?: string[] }
export type Citation =
  | { number: number; deleted: false; document_id: string; title: string; version: number; passage: number; location: string | null; quote: string }
  | { number: number; deleted: true }
export type Passage = { document_id: string; title: string; version: number; passage: number; text: string; locator: Record<string, unknown> }
export type LibraryAnswer = {
  id: string; question: string
  outcome: 'ANSWERED' | 'NOT_FOUND' | 'FAILED'
  failure_code: string | null
  sentences: { text: string; citations: number[] }[]
  unanswered_part: string | null
  citations: Citation[]
  removed_sentences: number
  removed?: { text: string; reason: string }[]
  previous_answer_id: string | null
  scope: Scope
  cost: { status: 'KNOWN' | 'UNKNOWN' | 'NONE'; usd: number | null; model_calls: number }
  created_at: string
  closest?: Passage[]
  searched_documents?: number
  processing_documents?: number
}
export type AnswerSummary = { id: string; question: string; outcome: LibraryAnswer['outcome']; scope?: Scope; created_at: string }
export type AnswerLimit = {
  max_calls: number; max_usd: number; version: number; updated_at: string | null; updated_by: string | null
  used_calls: number; used_usd: number; approximate_questions_left: number
  open_reservations: number; unknown_charges: number
  shared_wallet: { max_calls: number; max_usd: number; used_calls: number; used_or_held_usd: number } | null
  history: { changed_at: string; changed_by: string; old_max_calls: number; new_max_calls: number; old_max_usd: number; new_max_usd: number }[]
  note: string
}

export type TopicLinks = {
  tracking_id: string
  documents: { id: string; title: string }[]
  collections: { id: string; name: string }[]
  document_limit: number; collection_limit: number
}
export type RelatedPassages = {
  related_version: string; linked_documents: number; reranker: string | null
  groups: { finding_ref: string; passages: Passage[] }[]
}

export type Verdict = 'SUPPORTS' | 'CONTRADICTS' | 'CHANGES' | 'UNRELATED' | 'UNCLEAR' | 'FAILED'
export type SearchWords = { text: string; flags: string[] }
export type SearchCadence = 'DAILY' | 'WEEKLY' | 'MONTHLY'
export type CompareCadence = 'IMMEDIATE' | 'DAILY' | 'WEEKLY'
export type WatchPreferences = { paused_all: boolean; alert_only_challenged: boolean }
export type WatchSettings = { compare_cadence?: CompareCadence; paused?: boolean; watch_until?: string | null }
export type CheckOutcome = 'COMPARED' | 'NO_BRIEF' | 'ALREADY_COMPARED' | 'ANSWER_LIMIT_REACHED' | 'WATCH_MONTHLY_LIMIT'
  | 'MODEL_UNAVAILABLE' | 'ANSWER_UNPRICED' | 'FAILED'
export type WatchLimit = {
  max_usd_month: number; used_usd_month: number; version: number; updated_at: string; updated_by: string | null
  check_estimate_usd: number | null; note: string
  history: { changed_at: string; changed_by: string; from: number; to: number; version: number }[]
}
export type StatementKind = 'ASSUMPTION' | 'CLAIM' | 'NUMBER'
export type OwnStatement = { statement: string; kind: StatementKind; quote?: string; queries: string[] }
export type Assumption = {
  id: string; document_id: string; document_title: string | null; version: number
  kind: StatementKind; statement: string; quote: string | null; location: string | null
  origin: 'EXTRACTED' | 'OWNER'
  proposed_queries: SearchWords[]; status: 'PROPOSED' | 'WATCHED' | 'DISMISSED'
  approved_queries: string[] | null; tracking_id: string | null; watched_at: string | null
  checks: number
  search_cadence: SearchCadence | null; compare_cadence: CompareCadence; paused: boolean
  watch_until: string | null; ended: boolean; last_compared_at: string | null
  latest_check: null | { brief_id: string; verdict: Verdict; challenged: boolean; finding_quote: string | null
    statement_quote: string | null; explanation: string | null; checked_at: string }
}
export type DocumentAssumptions = {
  document_id: string; ready: boolean; current_version: number | null
  extraction: null | { outcome: 'EXTRACTED' | 'NONE_FOUND' | 'FAILED'; failure_code: string | null; version: number
    passages_read: number; passages_total: number; proposed: number; rejected: number; created_at: string }
  assumptions: Assumption[]; watch_limit: number; watched_total: number; note: string; check_estimate_usd: number | null
  own_limit?: number
}
export type WatchList = {
  assumptions: Assumption[]; watched: number; challenged: number; watch_limit: number; label: string
  preferences: WatchPreferences; monthly: { max_usd: number; used_usd: number }; check_estimate_usd: number | null
}
export type BriefChecks = {
  brief_id: string; label: string; checked: number; alert_only_challenged: boolean
  checks: { assumption_id: string; document_id: string; document_title: string; statement: string; location: string | null
    verdict: Verdict; challenged: boolean; finding_id: string | null; finding_quote: string | null
    statement_quote: string | null; explanation: string | null; checked_at: string }[]
}

export class LibraryError extends ApiError {
  constructor(status: number, code: string, public detail: string) { super(status, code); this.message = detail }
}

/** The server's own safe message for a Library failure, else a plain fallback. */
export function libraryMessage(cause: unknown, fallback = 'Something went wrong. Please try again.'): string {
  return cause instanceof LibraryError ? cause.detail : fallback
}

const FALLBACK = 'Something went wrong. Please try again.'

async function call<T>(path: string, token: string, init: RequestInit & { json?: unknown } = {}): Promise<T> {
  const { json, headers, ...rest } = init
  let response: Response
  try {
    response = await fetch(path, {
      cache: 'no-store', credentials: 'omit', ...rest,
      headers: {
        Authorization: `Bearer ${token}`,
        ...(json === undefined ? {} : { 'Content-Type': 'application/json' }),
        ...headers,
      },
      ...(json === undefined ? {} : { body: JSON.stringify(json) }),
    })
  } catch (cause) {
    if (cause instanceof DOMException && cause.name === 'AbortError') throw cause
    throw new LibraryError(0, 'NETWORK', 'PIB could not be reached. Check that it is running and try again.')
  }
  const value = await response.json().catch(() => null)
  if (!response.ok) {
    const error = value?.error
    throw new LibraryError(response.status, typeof error?.code === 'string' ? error.code : 'UNAVAILABLE',
      typeof error?.message === 'string' ? error.message : FALLBACK)
  }
  return value as T
}

const enc = (value: string) => encodeURIComponent(value)

export const library = {
  overview: (token: string, signal?: AbortSignal) => call<LibraryOverview>('/api/v1/library', token, { signal }),
  upload: (token: string, file: File, collectionId?: string) => call<LibraryDocument>('/api/v1/library/documents', token, {
    method: 'POST', body: file,
    headers: { 'Content-Type': 'application/octet-stream', 'X-PIB-Filename': enc(file.name), ...(collectionId ? { 'X-PIB-Collection': collectionId } : {}) },
  }),
  replace: (token: string, id: string, file: File) => call<LibraryDocument>(`/api/v1/library/documents/${id}/content`, token, {
    method: 'PUT', body: file, headers: { 'Content-Type': 'application/octet-stream', 'X-PIB-Filename': enc(file.name) },
  }),
  rename: (token: string, id: string, title: string) => call<LibraryDocument>(`/api/v1/library/documents/${id}`, token, { method: 'PATCH', json: { title } }),
  remove: (token: string, id: string) => call<unknown>(`/api/v1/library/documents/${id}`, token, { method: 'DELETE' }),
  createCollection: (token: string, name: string) => call<LibraryCollection>('/api/v1/library/collections', token, { method: 'POST', json: { name } }),
  renameCollection: (token: string, id: string, name: string) => call<LibraryCollection>(`/api/v1/library/collections/${id}`, token, { method: 'PATCH', json: { name } }),
  removeCollection: (token: string, id: string) => call<unknown>(`/api/v1/library/collections/${id}`, token, { method: 'DELETE' }),
  setMember: (token: string, collectionId: string, documentId: string, member: boolean) =>
    call<unknown>(`/api/v1/library/collections/${collectionId}/documents/${documentId}`, token, { method: member ? 'PUT' : 'DELETE' }),
  ask: (token: string, question: string, scope: Scope, previousAnswerId?: string) => call<LibraryAnswer>('/api/v1/library/answers', token, {
    method: 'POST', json: { question, ...scope, ...(previousAnswerId ? { previous_answer_id: previousAnswerId } : {}) },
  }),
  history: (token: string, signal?: AbortSignal) => call<{ answers: AnswerSummary[] }>('/api/v1/library/answers', token, { signal }),
  answer: (token: string, id: string) => call<LibraryAnswer>(`/api/v1/library/answers/${id}`, token),
  removeAnswer: (token: string, id: string) => call<unknown>(`/api/v1/library/answers/${id}`, token, { method: 'DELETE' }),
  topicLinks: (token: string, trackingId: string, signal?: AbortSignal) =>
    call<TopicLinks>(`/api/v1/tracking/${enc(trackingId)}/library`, token, { signal }),
  setTopicLinks: (token: string, trackingId: string, document_ids: string[], collection_ids: string[]) =>
    call<TopicLinks>(`/api/v1/tracking/${enc(trackingId)}/library`, token, { method: 'PUT', json: { document_ids, collection_ids } }),
  related: (token: string, trackingId: string, briefId: string, signal?: AbortSignal) =>
    call<RelatedPassages>(`/api/v1/tracking/${enc(trackingId)}/briefs/${enc(briefId)}/library`, token, { signal }),
  assumptions: (token: string, documentId: string, signal?: AbortSignal) =>
    call<DocumentAssumptions>(`/api/v1/library/documents/${enc(documentId)}/assumptions`, token, { signal }),
  extractAssumptions: (token: string, documentId: string) =>
    call<DocumentAssumptions>(`/api/v1/library/documents/${enc(documentId)}/assumptions`, token, { method: 'POST', json: {} }),
  addOwnStatement: (token: string, documentId: string, body: OwnStatement) =>
    call<DocumentAssumptions>(`/api/v1/library/documents/${enc(documentId)}/assumptions/own`, token, { method: 'POST', json: body }),
  setAssumptionStatus: (token: string, id: string, status: 'PROPOSED' | 'DISMISSED') =>
    call<Assumption>(`/api/v1/library/assumptions/${enc(id)}`, token, { method: 'PATCH', json: { status } }),
  screenWords: (token: string, id: string, queries: string[]) =>
    call<{ queries: SearchWords[] }>(`/api/v1/library/assumptions/${enc(id)}/screen`, token, { method: 'POST', json: { queries } }),
  watch: (token: string, id: string, body: { queries: string[]; search_cadence: SearchCadence; compare_cadence: CompareCadence; watch_until?: string }) =>
    call<Assumption & { created_tracking_id: string }>(`/api/v1/library/assumptions/${enc(id)}/watch`, token, { method: 'POST', json: body }),
  watchSettings: (token: string, id: string, settings: WatchSettings) =>
    call<Assumption>(`/api/v1/library/assumptions/${enc(id)}/settings`, token, { method: 'PATCH', json: settings }),
  checkNow: (token: string, id: string) =>
    call<{ assumption: Assumption; outcome: CheckOutcome }>(`/api/v1/library/assumptions/${enc(id)}/check`, token, { method: 'POST', json: {} }),
  setWatchPreferences: (token: string, changes: Partial<WatchPreferences>) =>
    call<WatchPreferences>('/api/v1/library/watch/preferences', token, { method: 'PATCH', json: changes }),
  watchLimit: (token: string) => call<WatchLimit>('/api/v1/admin/assumption-watch-limit', token),
  changeWatchLimit: (token: string, max_usd_month: number, expected_version: number) =>
    call<WatchLimit>('/api/v1/admin/assumption-watch-limit', token, { method: 'PATCH', json: { max_usd_month, expected_version } }),
  unwatch: (token: string, id: string) =>
    call<Assumption>(`/api/v1/library/assumptions/${enc(id)}/unwatch`, token, { method: 'POST', json: {} }),
  watchList: (token: string, signal?: AbortSignal) => call<WatchList>('/api/v1/library/watch', token, { signal }),
  briefChecks: (token: string, trackingId: string, briefId: string, signal?: AbortSignal) =>
    call<BriefChecks>(`/api/v1/tracking/${enc(trackingId)}/briefs/${enc(briefId)}/assumptions`, token, { signal }),
  limit: (token: string) => call<AnswerLimit>('/api/v1/admin/library-limit', token),
  changeLimit: (token: string, max_calls: number, max_usd: number, expected_version: number) =>
    call<AnswerLimit>('/api/v1/admin/library-limit', token, { method: 'PATCH', json: { max_calls, max_usd, expected_version } }),
}

export const ACCEPT = '.pdf,.docx,.pptx,.md,.markdown,.txt'

export const failureText: Record<string, string> = {
  MODEL_UNAVAILABLE: 'AI answers are not available right now. Check the provider and API key in Administration.',
  ANSWER_BUDGET_EXHAUSTED: 'The shared AI allowance is used up, or an earlier charge is still unresolved, so no AI was called.',
  ANSWER_TIMEOUT: 'The answer took too long. Try again.',
  ANSWER_INVALID: 'The AI returned an answer that could not be used. Nothing unchecked is shown.',
  CHECK_UNAVAILABLE: 'The answer could not be checked against your documents, so it is not shown.',
  ANSWER_INPUT_LIMIT: 'The question and passages were too long to send. Try a narrower question or one collection.',
  ANSWER_LIMIT_REACHED: 'Ask My Knowledge has reached its answer limit. An Admin can raise it. No AI was called.',
  ANSWER_UNPRICED: 'The selected model has no configured price, so answers are turned off.',
  ANSWER_FAILED: 'The AI provider did not return an answer. Check the provider in Administration, or try again.',
}

export const verdictText: Record<Verdict, string> = {
  SUPPORTS: 'Supported by this brief',
  CONTRADICTS: 'Contradicted by this brief',
  CHANGES: 'Changed by this brief',
  UNRELATED: 'Not related',
  UNCLEAR: 'Unclear',
  FAILED: 'Not checked',
}

export const searchCadenceText: Record<SearchCadence, string> = { DAILY: 'Every day', WEEKLY: 'Every week', MONTHLY: 'Every month' }
export const compareCadenceText: Record<CompareCadence, string> = {
  IMMEDIATE: 'Every new brief, right away', DAILY: 'Newest brief, once a day', WEEKLY: 'Newest brief, once a week',
}
export const checkOutcomeText: Record<CheckOutcome, string> = {
  COMPARED: 'Compared with the newest brief.',
  NO_BRIEF: 'There is no brief to compare yet.',
  ALREADY_COMPARED: 'The newest brief was already compared.',
  ANSWER_LIMIT_REACHED: 'Ask My Knowledge has reached its limit, so nothing was compared. An Admin can raise it.',
  WATCH_MONTHLY_LIMIT: 'Assumption Watch has reached its monthly limit, so nothing was compared. An Admin can raise it.',
  MODEL_UNAVAILABLE: 'AI is not available right now. Check the provider and API key in Administration.',
  ANSWER_UNPRICED: 'The selected model has no configured price, so comparisons are turned off.',
  FAILED: 'The comparison could not be completed.',
}

export const flagText: Record<string, string> = {
  SECRET: 'looks like a password, key or card number',
  CONTACT: 'contains an email address or link',
  LONG_NUMBER: 'contains a long number',
  ORGANISATION: 'names a company',
  AMOUNT: 'contains an amount of money',
  DOCUMENT_NAME: 'uses words from the document’s name',
}

export const documentFailureText: Record<string, string> = {
  DOCUMENT_UNREADABLE: 'The file could not be read.',
  DOCUMENT_NO_TEXT: 'No readable text was found. Scanned images are not supported yet.',
  DOCUMENT_ENCRYPTED: 'The file is password-protected.',
  DOCUMENT_LIMIT: 'The document is too large to index.',
  PROCESSING_ATTEMPTS: 'Processing failed several times.',
}

export function size(bytes: number): string {
  if (bytes <= 0) return '0 KB'
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`
  return `${(bytes / (1024 * 1024)).toFixed(bytes < 10 * 1024 * 1024 ? 1 : 0)} MB`
}

export function usd(value: number): string {
  return `$${value.toFixed(2)}`
}

export function when(iso: string, now = new Date()): string {
  const date = new Date(iso)
  const days = Math.floor((new Date(now.toDateString()).getTime() - new Date(date.toDateString()).getTime()) / 86_400_000)
  if (days <= 0) return 'today'
  if (days === 1) return 'yesterday'
  if (days < 7) return `${days} days ago`
  return date.toLocaleDateString()
}

// Where a passage is in its document, as the server's citation locations say it.
export function passageLocation(locator: Record<string, unknown>): string {
  const parts: string[] = []
  if (typeof locator.slide === 'number') parts.push(`slide ${locator.slide}${locator.speaker_notes ? ' (speaker notes)' : ''}`)
  else if (typeof locator.page_start === 'number') {
    const end = typeof locator.page_end === 'number' ? locator.page_end : locator.page_start
    parts.push(end !== locator.page_start ? `pages ${locator.page_start}–${end}` : `page ${locator.page_start}`)
  }
  if (Array.isArray(locator.headings) && locator.headings.length) parts.push(locator.headings.map(String).join(' > '))
  if (typeof locator.section === 'string' && locator.section) parts.push(`section ${locator.section}`)
  return parts.join(', ')
}
