import { call } from '../api'

export { ApiError } from '../api'
export type { FormationRecovery, Tracking } from '../types'

export function request<T>(
  path: string, token?: string, body?: unknown, signal?: AbortSignal,
  options?: { method?: string; etag?: string },
): Promise<T> {
  return call<T>(path, token, { ...options, body, signal })
}
