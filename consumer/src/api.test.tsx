import { afterEach, expect, test, vi } from 'vitest'
import { ApiError, request } from './api'
import { safeSourceUrl } from './research-api'
afterEach(() => vi.unstubAllGlobals())

test('retained request changes use the narrow cookie bridge route and exact ETag', async () => {
  const fetcher = vi.fn().mockResolvedValue(new Response('{"state":"working"}', { status: 202 }))
  vi.stubGlobal('fetch', fetcher)
  await request('/api/v1/tracking/trk_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa/changes',
    { message: 'Compare cycling routes' }, undefined, { etag: '"expected-revision"' })
  expect(fetcher.mock.calls[0][0]).toBe('/browser/api/v1/tracking/trk_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa/changes')
  expect(fetcher.mock.calls[0][1].headers['If-Match']).toBe('"expected-revision"')
  await expect(request('/api/v1/tracking/trk_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa/recover', {})).rejects.toThrow('Unsupported consumer route')
})
test('saved ETag is preserved exactly and research admission sends If-Match', async () => {
  const fetcher = vi
    .fn()
    .mockResolvedValueOnce(
      new Response(
        '{"id":"trk_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","state":"saved"}',
        { headers: { etag: '"eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee"' } }
      )
    )
    .mockResolvedValueOnce(new Response('{"status":"QUEUED"}'))
  vi.stubGlobal('fetch', fetcher)
  const saved = await request<{ etag: string }>(
    '/api/v1/tracking/trk_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'
  )
  await request(
    '/api/v1/tracking/trk_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa/research',
    {},
    undefined,
    { etag: saved.etag }
  )
  expect(fetcher.mock.calls[1][1].headers['If-Match']).toBe(
    '"eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee"'
  )
})
test.each([
  'javascript:alert(1)',
  'data:text/html,unsafe',
  'https://user:password@example.test/report',
  'file:///private',
  'not a URL'
])('source links reject unsafe or credential-bearing URL %s', (value) => {
  expect(safeSourceUrl(value)).toBeUndefined()
})
test('transport carries only established identity transport and exact question evidence', async () => {
  const fetcher = vi
    .fn()
    .mockResolvedValue(new Response('{"state":"working"}', { status: 202 }))
  vi.stubGlobal('fetch', fetcher)
  const body = { question_id: 'q-current', option_ids: ['one', 'two'] }
  await request(
    '/api/v1/tracking/trk_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa/responses',
    body
  )
  expect(fetcher).toHaveBeenCalledWith(
    '/browser/api/v1/tracking/trk_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa/responses',
    expect.objectContaining({
      method: 'POST',
      cache: 'no-store',
      credentials: 'same-origin',
      redirect: 'error',
      headers: {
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
    await expect(request('/api/v1/tracking')).rejects.toEqual(
      new ApiError(status)
    )
    expect(fetcher).toHaveBeenCalledTimes(1)
  }
)
test.each([
  '/v0.1/runs',
  '/api/v1/admin/providers',
  '/api/v1/tracking/trk_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa/workbench',
  'https://unexpected.test/me',
  '//unexpected.test/me'
])('consumer rejects out-of-scope route %s', async (path) => {
  const fetcher = vi.fn()
  vi.stubGlobal('fetch', fetcher)
  await expect(request(path)).rejects.toThrow('Unsupported consumer route')
  expect(fetcher).not.toHaveBeenCalled()
})
