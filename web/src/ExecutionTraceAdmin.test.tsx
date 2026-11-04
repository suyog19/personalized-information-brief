import { beforeEach, expect, it, vi } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { ExecutionTraceAdmin } from './ExecutionTraceAdmin'

let settings: { enabled: boolean; version: number }
let patches: unknown[]
let status: string
let binary: boolean
const original = 'a'.repeat(65536) + 'complete-original-tail'
const expired = vi.fn()
beforeEach(() => {
  settings = { enabled: true, version: 0 }; patches = []; status = 'COMPLETE'; binary = false
  vi.stubGlobal('fetch', vi.fn(async (path: string, init: RequestInit) => {
    if (path.endsWith('/settings')) {
      if (init.method === 'PATCH') {
        const patch = JSON.parse(init.body as string); patches.push(patch)
        settings = { enabled: patch.enabled, version: settings.version + 1 }
      }
      return new Response(JSON.stringify(settings))
    }
    if (path.includes('/artifacts/')) return new Response(JSON.stringify({ capture_status: status,
      ...(status === 'COMPLETE' ? { base64: btoa(binary ? '\xff\x00' : original), representation: 'http-response-body', sha256: 'synthetic-digest' } : {}) }))
    return new Response(JSON.stringify({ settings, next: null, totals: { provider_attempts: 1, actual_provider_billed_usd: null }, items: [{
      id: 1, attempt: 1, trace_id: 'synthetic', runtime_run_ref: 'runtime:synthetic', tracking_ref: 'trk_synthetic',
      operation_ref: 'operation:synthetic', prompt_version: 'prompt:v1', schema_version: 'schema:v1',
      execution_kind: 'APPLICATION', conversation_id: '',
      event: { event: 'RESPONSE', at: '2026-11-04T00:00:00Z', capture_status: status },
    }] }))
  }))
})

it('persists the DEV setting with the saved optimistic version', async () => {
  const user = userEvent.setup()
  render(<ExecutionTraceAdmin token="synthetic" onExpired={expired} />)
  await user.click(await screen.findByRole('checkbox'))
  await user.click(screen.getByRole('button', { name: 'Save trace setting' }))
  await waitFor(() => expect(patches).toEqual([{ enabled: false, expected_version: 0 }]))
  expect(screen.getByText('OFF')).toBeInTheDocument()
})

it('renders bounded segments while copying the entire original artifact', async () => {
  const user = userEvent.setup()
  const copy = vi.fn().mockResolvedValue(undefined)
  Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: copy } })
  const view = render(<ExecutionTraceAdmin token="synthetic" onExpired={expired} />)
  await user.click(await screen.findByRole('button', { name: 'Search LLM calls' }))
  await user.click(await screen.findByRole('button', { name: 'Inspect 1' }))
  await screen.findByRole('button', { name: 'Copy complete artifact' })
  expect(screen.getByText('Execution scope: APPLICATION. Conversation: Not bound.')).toBeInTheDocument()
  expect(screen.getByLabelText('Original artifact segment').textContent!.length).toBe(65536)
  await user.click(screen.getByRole('button', { name: 'Next segment' }))
  expect(screen.getByLabelText('Original artifact segment').textContent).toBe('complete-original-tail')
  await user.click(screen.getByRole('button', { name: 'Copy complete artifact' }))
  expect(copy).toHaveBeenCalledWith(original)
  view.rerender(<ExecutionTraceAdmin token="new-session" onExpired={expired} />)
  await waitFor(() => expect(view.container.querySelector('pre')).toBeNull())
})

it('shows whole-artifact withholding without offering a reconstructed download', async () => {
  const user = userEvent.setup(); status = 'WITHHELD_BY_POLICY'
  render(<ExecutionTraceAdmin token="synthetic" onExpired={expired} />)
  await user.click(await screen.findByRole('button', { name: 'Search LLM calls' }))
  await user.click(await screen.findByRole('button', { name: 'Inspect 1' }))
  await waitFor(() => expect(screen.getByRole('region', { name: 'Trace artifact' })).toHaveTextContent('WITHHELD_BY_POLICY'))
  expect(screen.queryByRole('button', { name: 'Download original bytes' })).not.toBeInTheDocument()
})

it('preserves a binary original download without offering lossy text as an exact copy', async () => {
  const user = userEvent.setup(); binary = true
  render(<ExecutionTraceAdmin token="synthetic" onExpired={expired} />)
  await user.click(await screen.findByRole('button', { name: 'Search LLM calls' }))
  await user.click(await screen.findByRole('button', { name: 'Inspect 1' }))
  expect(await screen.findByText('Non-UTF-8 body. Download original bytes for the exact artifact.')).toBeInTheDocument()
  expect(screen.getByRole('button', { name: 'Download original bytes' })).toBeInTheDocument()
  expect(screen.queryByRole('button', { name: 'Copy complete artifact' })).not.toBeInTheDocument()
})
