import { afterEach, expect, test, vi } from 'vitest'
import { ApiError, request } from './api'
afterEach(() => vi.unstubAllGlobals())
test('transport carries only established identity transport and exact question evidence', async () => {
  const fetcher = vi
    .fn()
    .mockResolvedValue(new Response('{"state":"working"}', { status: 202 }))
  vi.stubGlobal('fetch', fetcher)
  const body = { question_id: 'q-current', option_ids: ['one', 'two'] }
  await request(
    '/api/v1/tracking/trk_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa/responses',
    'synthetic-test-token',
    body
  )
  expect(fetcher).toHaveBeenCalledWith(
    '/api/v1/tracking/trk_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa/responses',
    expect.objectContaining({
      method: 'POST',
      cache: 'no-store',
      credentials: 'omit',
      redirect: 'error',
      headers: {
        Authorization: 'Bearer synthetic-test-token',
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(body)
    })
  )
})
test.each([401, 403, 404, 409, 429, 500, 503])(
  'HTTP %i is bounded without exposing backend diagnostics or retrying',
  async (status) => {
    const fetcher = vi
      .fn()
      .mockResolvedValue(new Response('private diagnostic', { status }))
    vi.stubGlobal('fetch', fetcher)
    await expect(request('/api/v1/tracking', 'fixture')).rejects.toEqual(
      new ApiError(status)
    )
    expect(fetcher).toHaveBeenCalledTimes(1)
  }
)
test.each([
  '/v0.1/runs',
  '/api/v1/admin/providers',
  '/api/v1/tracking/trk_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa/research',
  'https://unexpected.test/me',
  '//unexpected.test/me'
])('consumer rejects out-of-scope route %s', async (path) => {
  const fetcher = vi.fn()
  vi.stubGlobal('fetch', fetcher)
  await expect(request(path)).rejects.toThrow('Unsupported consumer route')
  expect(fetcher).not.toHaveBeenCalled()
})
