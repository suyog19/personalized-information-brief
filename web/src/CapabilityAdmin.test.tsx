import { beforeEach, expect, it, vi } from 'vitest'
import { StrictMode } from 'react'
import { act, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { CapabilityAdmin } from './CapabilityAdmin'

let values: Record<string, number | boolean>
let status: number
let writes: unknown[]
const expired = vi.fn()
const navigation = vi.fn()
beforeEach(() => {
  values = { version: 0, allow_fetch_all_public: false, allow_inspect_all_public: false,
    allow_store_all_public: false, enable_brief_composition: false, enable_recurring_monitoring: false, enable_world_knowledge: false,
    enable_attention_intelligence: false, enable_personalized_research: false, enable_feedback_adaptation: false }
  status = 200; writes = []; expired.mockReset(); navigation.mockReset()
  vi.stubGlobal('fetch', vi.fn(async (_path: string, init: RequestInit) => {
    if (init.signal?.aborted) throw new DOMException('Request aborted', 'AbortError')
    if (status !== 200) return new Response('{}', { status })
    if (init.method === 'PATCH') {
      const { expected_version, ...patch } = JSON.parse(String(init.body))
      writes.push({ expected_version, ...patch })
      if (expected_version !== values.version) return new Response('{}', { status: 409 })
      values = { ...values, ...patch, version: Number(values.version) + 1 }
    }
    return new Response(JSON.stringify(values))
  }))
})
function open(token = 'synthetic-admin') {
  return render(<CapabilityAdmin token={token} onExpired={expired} onNavigationState={navigation} />)
}

it('saves and refreshes after Strict Mode replays effect setup and cleanup', async () => {
  const user = userEvent.setup()
  render(<StrictMode><CapabilityAdmin token="synthetic-admin" onExpired={expired} onNavigationState={navigation} /></StrictMode>)
  await user.click(await screen.findByRole('checkbox', { name: /Enable final brief composition/ }))
  await user.click(screen.getByRole('button', { name: 'Save capabilities' }))
  await screen.findByText('Capabilities saved.')
  expect(writes).toEqual([{ expected_version: 0, enable_brief_composition: true }])
  values = { ...values, version: 2, enable_world_knowledge: true }
  await user.click(screen.getByRole('button', { name: 'Refresh saved capabilities' }))
  await screen.findByText(/Saved capabilities refreshed/)
  expect(screen.getByRole('checkbox', { name: /Enable World Knowledge/ })).toBeChecked()
  expect(navigation).toHaveBeenLastCalledWith('clean')
})

it('shows nine default OFF settings and saves only edited fields with the persisted version', async () => {
  const user = userEvent.setup(); open()
  const toggle = await screen.findByRole('checkbox', { name: /Fetch all public sources/ })
  expect(screen.getAllByRole('checkbox')).toHaveLength(9)
  expect(screen.getAllByRole('checkbox').every(item => !(item as HTMLInputElement).checked)).toBe(true)
  await user.click(toggle)
  expect(navigation).toHaveBeenLastCalledWith('dirty')
  await user.click(screen.getByRole('button', { name: 'Save capabilities' }))
  await screen.findByText('Capabilities saved.')
  expect(writes).toEqual([{ expected_version: 0, allow_fetch_all_public: true }])
  expect(screen.getAllByText(/Saved: ON/)).toHaveLength(1)
  expect(navigation).toHaveBeenLastCalledWith('clean')
})

it('saves the opt-in review setting when the demo API offers it', async () => {
  values.continue_after_review_rejection = false
  const user = userEvent.setup(); open()
  await user.click(await screen.findByRole('checkbox', { name: /Continue after review rejection/ }))
  await user.click(screen.getByRole('button', { name: 'Save capabilities' }))
  await screen.findByText('Capabilities saved.')
  expect(writes).toEqual([{ expected_version: 0, continue_after_review_rejection: true }])
})

it('requires refresh after a stale edit, retaining server values and avoiding automatic retry', async () => {
  const user = userEvent.setup(); open()
  await user.click(await screen.findByRole('checkbox', { name: /Enable recurring monitoring/ }))
  values = { ...values, version: 1, enable_brief_composition: true }
  await user.click(screen.getByRole('button', { name: 'Save capabilities' }))
  await screen.findByText(/Settings changed/)
  expect(screen.getByRole('button', { name: 'Save capabilities' })).toBeDisabled()
  vi.spyOn(window, 'confirm').mockReturnValue(true)
  await user.click(screen.getByRole('button', { name: 'Refresh saved capabilities' }))
  await screen.findByText(/Saved capabilities refreshed/)
  expect(screen.getByRole('checkbox', { name: /Enable final brief composition/ })).toBeChecked()
  expect(screen.getByRole('checkbox', { name: /Enable recurring monitoring/ })).not.toBeChecked()
  expect(writes).toHaveLength(1)
})

it.each([401, 403, 404])('denies unauthorized access (%s) and clears controls', async code => {
  status = code; open()
  await screen.findByText(/not authorized/)
  expect(screen.queryAllByRole('checkbox')).toHaveLength(0)
  expect(expired).toHaveBeenCalledTimes(code === 401 ? 1 : 0)
})

it('discards the draft on a session change', async () => {
  const user = userEvent.setup(); const view = open()
  await user.click(await screen.findByRole('checkbox', { name: /Store all public sources/ }))
  view.rerender(<CapabilityAdmin token="synthetic-next-admin" onExpired={expired} onNavigationState={navigation} />)
  await waitFor(() => expect(screen.getByRole('checkbox', { name: /Store all public sources/ })).not.toBeChecked())
  expect(writes).toHaveLength(0)
})

it('aborts an in-flight save on session change and ignores its late response', async () => {
  const user = userEvent.setup(); const view = open()
  await user.click(await screen.findByRole('checkbox', { name: /Store all public sources/ }))
  let pendingSignal: AbortSignal | null | undefined
  let finish!: (response: Response) => void
  vi.mocked(fetch).mockImplementationOnce(async (_path, init) => {
    pendingSignal = init?.signal
    return new Promise<Response>(resolve => { finish = resolve })
  })
  await user.click(screen.getByRole('button', { name: 'Save capabilities' }))
  view.rerender(<CapabilityAdmin token="synthetic-next-admin" onExpired={expired} onNavigationState={navigation} />)
  await waitFor(() => expect(screen.getByRole('checkbox', { name: /Store all public sources/ })).not.toBeChecked())
  expect(pendingSignal?.aborted).toBe(true)
  await act(async () => { finish(new Response(JSON.stringify({ ...values, allow_store_all_public: true }))) })
  expect(screen.getByRole('checkbox', { name: /Store all public sources/ })).not.toBeChecked()
  expect(screen.queryByText('Capabilities saved.')).not.toBeInTheDocument()
})

it.each([
  ['Enable World Knowledge', 'enable_world_knowledge'],
  ['Enable Attention Intelligence', 'enable_attention_intelligence'],
  ['Enable personalized research', 'enable_personalized_research'],
  ['Enable feedback adaptation', 'enable_feedback_adaptation'],
])('saves %s independently', async (label, flag) => {
  const user = userEvent.setup(); open()
  await user.click(await screen.findByRole('checkbox', { name: new RegExp(label) }))
  await user.click(screen.getByRole('button', { name: 'Save capabilities' }))
  await screen.findByText('Capabilities saved.')
  expect(writes).toEqual([{ expected_version: 0, [flag]: true }])
  expect(screen.getAllByRole('checkbox').filter(item => (item as HTMLInputElement).checked)).toHaveLength(1)
})
