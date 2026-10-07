export type User = { emailId: string; status: string; roles: string[] }
export type Session = { accessToken: string; user: User }
export type Question = {
  id: string; text: string; options: { id: string; label: string }[]
  allow_text: boolean; allow_skip: boolean; multiple: boolean
}
export type Tracking = {
  id: string; state: 'working' | 'needs_input' | 'saved' | 'error'
  question?: Question; title?: string; description?: string
}
export type Answer = {
  question_id: string; message?: string; option_id?: string; option_ids?: string[]; skip?: boolean
}
export class ApiError extends Error {
  constructor(public status: number) { super('Request failed') }
}

export async function request<T>(path: string, token?: string, body?: unknown, signal?: AbortSignal): Promise<T> {
  const response = await fetch(path, {
    method: body === undefined ? 'GET' : 'POST', cache: 'no-store', signal,
    headers: {
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(body === undefined ? {} : { 'Content-Type': 'application/json' }),
    },
    ...(body === undefined ? {} : { body: JSON.stringify(body) }),
  })
  if (!response.ok) throw new ApiError(response.status)
  return response.json() as Promise<T>
}
