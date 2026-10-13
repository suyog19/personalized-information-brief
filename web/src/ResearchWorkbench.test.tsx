import { cleanup, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import { ResearchWorkbench, type Workbench } from './ResearchWorkbench'

export const fixture: Workbench = {
  tracking_id: 'trk_' + '1'.repeat(32), research_status: 'NOT_RESEARCHED',
  canonical: { canonical_ref: 'intent:accepted', version: 7, provenance_refs: ['expression:original'],
    semantic_payload: {
      goal: { text: 'Compare energy storage options', authority: 'CURRENT_USER', evidence_refs: ['expression:original'] },
      subjects: [], requirements: [], source_requirements: [], lifecycle: 'ONE_SHOT', unresolved_items: [],
    } },
  conversation: { status: 'PARTIAL', limitations: ['Historical choice controls were not recorded.'], turns: [
    { role: 'user', text: 'Compare energy storage options\nKeep the original wording.', evidence_ref: 'expression:original', recorded_at: '2026-10-13T01:00:00Z' },
    { role: 'assistant', text: 'Which region?', evidence_ref: 'interaction:region' },
    { role: 'user', text: 'India; Europe', evidence_ref: 'response:region' },
  ] },
}
afterEach(() => { cleanup(); vi.restoreAllMocks() })
function show(onExpired = vi.fn()) {
  return render(<ResearchWorkbench token="test-only" id={fixture.tracking_id} etag="revision-token" onExpired={onExpired} onBack={vi.fn()} />)
}
test('faithful dialogue, exact canonical version, keyboard navigation and truthful empty views', async () => {
  const fetch = vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(JSON.stringify(fixture)))
  show()
  await screen.findByText('Accepted intent · version 7')
  await waitFor(() => expect(screen.getByRole('heading', { name: 'Conversation' })).toHaveFocus())
  const turns = screen.getAllByRole('listitem').slice(1)
  expect(turns.map(turn => turn.textContent)).toEqual([
    expect.stringContaining('Compare energy storage options\nKeep the original wording.'),
    expect.stringContaining('Which region?'), expect.stringContaining('India; Europe'),
  ])
  expect(fetch.mock.calls[0][1]?.headers).toMatchObject({ Authorization: 'Bearer test-only', 'If-Match': 'revision-token' })
  const user = userEvent.setup()
  screen.getByRole('button', { name: 'Finalized intent' }).focus()
  await user.keyboard('{Enter}')
  await waitFor(() => expect(screen.getByRole('heading', { name: 'Finalized intent' })).toHaveFocus())
  await user.click(screen.getByText('Accepted canonical JSON and provenance'))
  expect(screen.getByText(/"canonical_ref": "intent:accepted"/)).toBeVisible()
  for (const name of ['Research activity', 'Final result', 'Evaluation']) {
    await user.click(screen.getByRole('button', { name }))
    expect(screen.getByText('Not researched yet.')).toBeVisible()
  }
  expect(screen.getByText('No independent evaluation or publication decision is available.')).toBeVisible()
})
test.each([404, 409, 503])('clears content and shows safe error for %s', async status => {
  vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response('{}', { status }))
  show()
  await screen.findByRole('alert')
  expect(screen.queryByText(/Compare energy/)).not.toBeInTheDocument()
  expect(screen.queryByText('Not researched yet.')).not.toBeInTheDocument()
})
test('expired session invokes reauthentication', async () => {
  vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response('{}', { status: 401 }))
  const expired = vi.fn()
  show(expired)
  await waitFor(() => expect(expired).toHaveBeenCalledOnce())
})
test('history unavailable is explicit and source text renders as text', async () => {
  vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(JSON.stringify({ ...fixture,
    conversation: { status: 'UNAVAILABLE', turns: [], limitations: ['No retained history. <script>private()</script>'] },
  })))
  show()
  await screen.findByText('Historical conversation unavailable.')
  expect(screen.getByText('No retained history. <script>private()</script>')).toBeVisible()
  expect(document.querySelector('script')).toBeNull()
})
