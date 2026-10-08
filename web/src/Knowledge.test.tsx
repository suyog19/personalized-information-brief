import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import { Knowledge } from './Knowledge'

afterEach(() => vi.restoreAllMocks())
const view = { status: 'AVAILABLE', generation: 4, controls: { learning_enabled: false, personalization_enabled: true, revision: 1 },
  narratives: [{ id: 'n', version: 1, prose: '<script>alert(1)</script> May prefer concise explanations.', basis: 'INFERRED', applicability: 'Earlier conversations; uncertain.' }] }
function setup(handler: (url: string, init?: RequestInit) => unknown = () => view) {
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (url, init) => new Response(JSON.stringify(handler(String(url), init)),
    { status: 200, headers: { 'Content-Type': 'application/json' } }))
  return render(<Knowledge token="test" onExpired={vi.fn()} />)
}

test('renders advisory uncertainty safely and sends independent fenced controls', async () => {
  const user = userEvent.setup()
  setup((url, init) => {
    if (init?.method === 'POST') {
      const command = JSON.parse(init.body as string)
      expect(command.expected_generation).toBe(4)
      expect(command.idempotency_key).toBeTruthy()
      expect(command.learning_enabled).toBe(true)
      expect(command.personalization_enabled).toBe(true)
      return { ...view, generation: 5, controls: { ...view.controls, learning_enabled: true } }
    }
    return view
  })
  expect(await screen.findByText(view.narratives[0].prose)).toBeVisible()
  expect(document.querySelector('script')).toBeNull()
  expect(screen.getByText(/An interpretation, which may be uncertain/)).toBeVisible()
  await user.click(screen.getByRole('checkbox', { name: 'Learn from eligible conversations' }))
  await waitFor(() => expect(screen.getByRole('checkbox', { name: 'Learn from eligible conversations' })).toBeChecked())
})

test('deletion requires confirmation and never claims total erasure', async () => {
  const user = userEvent.setup()
  const post = vi.fn()
  setup((url, init) => {
    if (init?.method === 'POST') { post(url); return { deletion: { backup_purge: 'UNVERIFIED' }, knowledge: { ...view, narratives: [], status: 'EMPTY' } } }
    return view
  })
  await user.click(await screen.findByRole('button', { name: 'Delete' }))
  expect(post).not.toHaveBeenCalled()
  expect(screen.getByText(/backups may remain/)).toBeVisible()
  await user.click(screen.getByRole('button', { name: 'Confirm deletion' }))
  expect(await screen.findByText(/backup erasure has not been verified/)).toBeVisible()
  expect(post).toHaveBeenCalledWith('/api/v1/knowledge/delete')
})

test('correction waits for durable review and reloads saved understanding', async () => {
  const user = userEvent.setup()
  let corrected = false
  setup((url, init) => {
    if (init?.method === 'POST') {
      expect(JSON.parse(init.body as string).statement).toContain('I prefer detail.')
      return { id: 'knowledge-correction:' + 'a'.repeat(64), status: 'CREATED' }
    }
    if (url.includes('/corrections/')) { corrected = true; return { status: 'COMPLETED', outcome: 'COMMITTED' } }
    return corrected ? { ...view, narratives: [{ ...view.narratives[0], prose: 'Prefers detailed explanations.' }] } : view
  })
  await user.click(await screen.findByRole('button', { name: 'Correct' }))
  await user.type(screen.getByLabelText('What should I understand instead?'), 'I prefer detail.')
  await user.click(screen.getByRole('button', { name: 'Review correction' }))
  expect(await screen.findByText('Your correction has been reviewed and saved.')).toBeVisible()
  expect(await screen.findByText('Prefers detailed explanations.')).toBeVisible()
})

test('unavailable has no active controls or destructive actions', async () => {
  setup(() => ({ status: 'UNAVAILABLE' }))
  expect(await screen.findByText(/Knowledge is unavailable in this environment/)).toBeVisible()
  expect(screen.queryByRole('checkbox')).toBeNull()
  expect(screen.queryByRole('button', { name: 'Clear all knowledge' })).toBeNull()
})
