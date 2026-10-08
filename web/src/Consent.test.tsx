import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import { Consent } from './Consent'
import type { KnowledgeView } from './api'

afterEach(() => vi.restoreAllMocks())
const initial: KnowledgeView = { status: 'EMPTY', generation: 0, controls: {
  learning_enabled: false, personalization_enabled: false, revision: 0,
}, narratives: [] }

test('shows loading while the knowledge request is pending without actionable consent', () => {
  vi.spyOn(globalThis, 'fetch').mockImplementation(() => new Promise(() => {}))
  render(<Consent token="owner" reload={0} onExpired={vi.fn()} />)
  expect(screen.getByRole('status')).toHaveTextContent('Checking personalization availability')
  expect(screen.queryByRole('button', { name: 'Enable personalization' })).toBeNull()
})

for (const failure of ['http', 'network', 'unavailable', 'incomplete']) {
  test(`surfaces ${failure} readiness failure and retry re-fetches before offering choices`, async () => {
    const fetcher = vi.spyOn(globalThis, 'fetch')
    if (failure === 'network') fetcher.mockRejectedValueOnce(new Error('offline'))
    else fetcher.mockResolvedValueOnce(new Response(JSON.stringify(
      failure === 'unavailable' ? { status: 'UNAVAILABLE' } : {}
    ), { status: failure === 'http' ? 503 : 200 }))
    fetcher.mockImplementation(async () => new Response(JSON.stringify(initial)))
    render(<Consent token="owner" reload={0} onExpired={vi.fn()} />)
    expect(await screen.findByRole('heading', { name: 'Personalization unavailable' })).toBeVisible()
    expect(screen.queryByRole('button', { name: 'Enable personalization' })).toBeNull()
    await userEvent.click(screen.getByRole('button', { name: 'Retry personalization' }))
    expect(await screen.findByRole('button', { name: 'Enable personalization' })).toBeVisible()
    expect(fetcher).toHaveBeenCalledTimes(2)
  })
}

test('an expired session is handed back to authentication without offering consent', async () => {
  const expired = vi.fn()
  vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response('{}', { status: 401 }))
  render(<Consent token="owner" reload={0} onExpired={expired} />)
  await waitFor(() => expect(expired).toHaveBeenCalledOnce())
  expect(screen.queryByRole('button', { name: 'Enable personalization' })).toBeNull()
})

test('a failed refresh clears old consent authority', async () => {
  vi.spyOn(globalThis, 'fetch')
    .mockResolvedValueOnce(new Response(JSON.stringify(initial)))
    .mockResolvedValueOnce(new Response('{}', { status: 503 }))
  const app = render(<Consent token="owner" reload={0} onExpired={vi.fn()} />)
  await screen.findByRole('button', { name: 'Enable personalization' })
  app.rerender(<Consent token="owner" reload={1} onExpired={vi.fn()} />)
  await screen.findByRole('heading', { name: 'Personalization unavailable' })
  expect(screen.queryByRole('button', { name: 'Enable personalization' })).toBeNull()
})

for (const enabled of [true, false]) {
  test(`persists onboarding ${enabled ? 'acceptance' : 'decline'} across refresh and login`, async () => {
    let view = structuredClone(initial)
    const post = vi.fn()
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (_url, init) => {
      if (init?.method === 'POST') {
        const body = JSON.parse(init.body as string)
        post(body)
        expect(body).toMatchObject({ learning_enabled: enabled, personalization_enabled: enabled, expected_generation: 0 })
        expect(body.idempotency_key).toBeTruthy()
        view = { ...view, generation: 1, controls: { learning_enabled: enabled, personalization_enabled: enabled, revision: 1 } }
      }
      return new Response(JSON.stringify(view))
    })
    const app = render(<Consent token="owner" reload={0} onExpired={vi.fn()} />)
    await userEvent.click(await screen.findByRole('button', { name: enabled ? 'Enable personalization' : 'Not now' }))
    await waitFor(() => expect(screen.queryByRole('button', { name: 'Not now' })).toBeNull())
    app.unmount()
    render(<Consent token="owner" reload={0} onExpired={vi.fn()} />)
    await waitFor(() => expect(fetch).toHaveBeenCalledTimes(3))
    expect(screen.queryByRole('button', { name: 'Not now' })).toBeNull()
    expect(post).toHaveBeenCalledTimes(1)
  })
}

for (const learning of [false, true]) for (const use of [false, true]) {
  test(`honors existing independent choices ${learning}/${use}`, async () => {
    const fetcher = vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(JSON.stringify({
      ...initial, controls: { learning_enabled: learning, personalization_enabled: use, revision: 2 },
    })))
    render(<Consent token="owner" reload={0} onExpired={vi.fn()} />)
    await waitFor(() => expect(fetcher).toHaveBeenCalledOnce())
    expect(screen.queryByRole('button', { name: 'Not now' })).toBeNull()
  })
}

test('CAS conflict reads current choices and never retries with new authority', async () => {
  let changed = false
  const post = vi.fn()
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (_url, init) => {
    if (init?.method === 'POST') { changed = true; post(); return new Response('{}', { status: 409 }) }
    return new Response(JSON.stringify(changed ? { ...initial, generation: 1, controls: {
      learning_enabled: true, personalization_enabled: false, revision: 1,
    } } : initial))
  })
  render(<Consent token="owner" reload={0} onExpired={vi.fn()} />)
  await userEvent.click(await screen.findByRole('button', { name: 'Enable personalization' }))
  await waitFor(() => expect(fetch).toHaveBeenCalledTimes(3))
  expect(screen.queryByRole('button', { name: 'Not now' })).toBeNull()
  expect(post).toHaveBeenCalledOnce()
})

test('lost acknowledgement retries the same operation and account switch discards late response', async () => {
  const bodies: unknown[] = []
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (_url, init) => {
    if (init?.method === 'POST') {
      bodies.push(JSON.parse(init.body as string))
      if (bodies.length === 1) throw new Error('lost acknowledgement')
      return new Response(JSON.stringify({ ...initial, generation: 1, controls: { ...initial.controls!, revision: 1 } }))
    }
    return new Response(JSON.stringify(initial))
  })
  const app = render(<Consent key="a" token="a" reload={0} onExpired={vi.fn()} />)
  await userEvent.click(await screen.findByRole('button', { name: 'Not now' }))
  await screen.findByRole('alert')
  await userEvent.click(screen.getByRole('button', { name: 'Not now' }))
  expect(bodies[0]).toEqual(bodies[1])
  app.rerender(<Consent key="b" token="b" reload={0} onExpired={vi.fn()} />)
  expect(await screen.findByRole('button', { name: 'Enable personalization' })).toBeVisible()
})
