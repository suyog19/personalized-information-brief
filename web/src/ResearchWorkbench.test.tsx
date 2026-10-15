import { cleanup, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import { ResearchWorkbench, type Workbench } from './ResearchWorkbench'
import { researchFixture } from './research-fixtures'
import { finalBriefFixture } from './brief-fixtures'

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
afterEach(() => { cleanup(); vi.restoreAllMocks(); vi.unstubAllGlobals() })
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

test('historical final publication remains inspectable without invented research activity', async () => {
  vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(JSON.stringify({ ...fixture,
    brief_history: [{ ...finalBriefFixture, current_need: false, run_ref: 'original-run',
      outcome_ref: 'original-outcome', research_review_ref: 'original-review',
      research_eligibility: 'QUALIFIED', composition: { composer_version: 'brief-composer-v0.1',
        prompt_version: 'brief-composition-v0.1', fidelity_version: 'brief-fidelity-v0.2' } }],
  })))
  show(); await screen.findByText('Accepted intent · version 7')
  await userEvent.setup().click(screen.getByRole('button', { name: 'Final result' }))
  expect(screen.getByRole('heading', { name: 'Persisted final briefs' })).toBeVisible()
  await userEvent.setup().click(screen.getByText(/Study result ·/))
  expect(screen.getByText('original-run / original-outcome')).toBeVisible()
  expect(screen.getByText('This brief answers an earlier version of this information need.')).toBeVisible()
  expect(screen.queryByText('Final composition admitted')).not.toBeInTheDocument()
})

test('selected saved run uses a protected read without any research command', async () => {
  const selected = researchFixture.run_id
  const fetch = vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(JSON.stringify({ ...fixture, research: researchFixture })))
  show()
  await screen.findByText('Accepted intent · version 7')
  const user = userEvent.setup()
  await user.type(screen.getByLabelText('Saved research run ID'), selected)
  await user.click(screen.getByRole('button', { name: 'Open saved run' }))
  await screen.findByText('Viewing a selected saved run. The latest attempt and its status are unchanged.')
  await waitFor(() => expect(fetch.mock.calls.some(([path]) => path === `/api/v1/tracking/${fixture.tracking_id}/workbench?run_id=${selected}`)).toBe(true))
  expect(fetch.mock.calls.every(([, options]) => options?.method === 'GET')).toBe(true)
  await user.click(screen.getByRole('button', { name: 'Show latest attempt' }))
  await waitFor(() => expect(location.search).toBe(''))
})

test('a latest-attempt response cannot masquerade as the requested saved run', async () => {
  history.replaceState(null, '', '/?run_id=res_' + '9'.repeat(32))
  vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(JSON.stringify({ ...fixture, research: researchFixture })))
  show()
  await screen.findByRole('alert')
  expect(screen.queryByText('Fixture briefing')).not.toBeInTheDocument()
  expect(screen.getByText('The requested saved run is unavailable. No other attempt was substituted.')).toBeVisible()
  history.replaceState(null, '', '/')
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
test('real research projection fills activity, result and independent evaluation views', async () => {
  vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(JSON.stringify({ ...fixture, research: researchFixture, research_status: 'COMPLETED' })))
  show(); await screen.findByText('Accepted intent · version 7')
  const user = userEvent.setup()
  await user.click(screen.getByRole('button', { name: 'Research activity' }))
  expect(screen.getByText('Inspected authorized passage')).toBeVisible()
  expect(screen.getByText(/0.0300 recorded cost/)).toBeVisible()
  await user.click(screen.getByText('Authorized source passage'))
  expect(screen.getByText('Authorized fixture passage')).toBeVisible()
  await user.click(screen.getByRole('button', { name: 'Final result' }))
  expect(screen.getByText('Fixture briefing')).toBeVisible()
  await user.click(screen.getByRole('button', { name: 'Evaluation' }))
  expect(screen.getByText('Verdict: PARTIAL')).toBeVisible()
  expect(screen.getByText('Coverage incomplete')).toBeVisible()
  expect(screen.getByText('Actual inspected passage')).toBeVisible()
  expect(screen.getByText('published · Eligible')).toBeVisible()
})
test('missing evaluator record never looks approved', async () => {
  vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(JSON.stringify({ ...fixture,
    research: { ...researchFixture, evaluation: null, publication: { eligible: false, disposition: 'NOT_EVALUATED', reason: 'Waiting for independent review' } },
  })))
  show(); await screen.findByText('Accepted intent · version 7')
  await userEvent.setup().click(screen.getByRole('button', { name: 'Evaluation' }))
  expect(screen.getByText('Not evaluated. No independent assessment has been recorded.')).toBeVisible()
  expect(screen.getByText('not evaluated · Not eligible')).toBeVisible()
})
test('diagnostics identify independently acquired original source and operator-recorded attribution', async () => {
  vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(JSON.stringify({ ...fixture, research: { ...researchFixture, observations: [{ ...researchFixture.observations[0], acquisition_origin: 'INDEPENDENT_ORIGINAL', attribution_notice: 'Original author; licensed excerpt, unchanged', license_url: 'https://creativecommons.org/licenses/by/4.0/' }] } })))
  show(); await screen.findByText('Accepted intent · version 7')
  await userEvent.setup().click(screen.getByRole('button', { name: 'Research activity' }))
  expect(screen.getByText('Acquisition: Independently acquired original source')).toBeVisible()
  expect(screen.getByText('Original author; licensed excerpt, unchanged')).toBeVisible()
  expect(screen.getByRole('link', { name: 'Source licence' })).toBeVisible()
})
test('financial diagnostics distinguish runtime reservations from programme unknown-charge exposure', async () => {
  vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(JSON.stringify({ ...fixture, research: { ...researchFixture, usage: { ...researchFixture.usage, reserved_cost_usd: 0, programme_actual_cost_usd: 0.08, programme_unresolved_cost_usd: 0.4, programme_unsettled_operation_count: 1 } } })))
  show(); await screen.findByText('Accepted intent · version 7')
  await userEvent.setup().click(screen.getByRole('button', { name: 'Research activity' }))
  expect(screen.getByText(/0.0000 runtime reserved/)).toBeVisible()
  expect(screen.getByText(/0.0800 known committed cost/)).toBeVisible()
  expect(screen.getByText(/0.4000 unresolved-charge exposure/)).toBeVisible()
  expect(screen.getByText(/1 unsettled operations/)).toBeVisible()
  expect(screen.getByText(/Some charges are unresolved/)).toBeVisible()
  expect(screen.getByText(/not settled spend/)).toBeVisible()
})
function downloads() {
  const create = vi.fn().mockReturnValue('blob:private-owner-record')
  class DownloadURL extends URL {}
  Object.assign(DownloadURL, { createObjectURL: create, revokeObjectURL: vi.fn() })
  vi.stubGlobal('URL', DownloadURL)
  const click = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {})
  return { create, click }
}
test('export revalidates exact owner/version and downloads authorized fresh record without credentials', async () => {
  const initial = { ...fixture, research: researchFixture }
  const fresh = { ...initial, research: { ...researchFixture, events: [{ ...researchFixture.events[0], summary: 'Fresh authorized inspection event' }] } }
  const fetch = vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(new Response(JSON.stringify(initial)))
    .mockResolvedValueOnce(new Response(JSON.stringify(fresh)))
  const download = downloads()
  show()
  await userEvent.setup().click(await screen.findByRole('button', { name: 'Export research record' }))
  expect(fetch.mock.calls).toHaveLength(2)
  expect(fetch.mock.calls[1][1]?.headers).toMatchObject({ Authorization: 'Bearer test-only', 'If-Match': 'revision-token' })
  expect(download.create).toHaveBeenCalledOnce()
  expect(download.click).toHaveBeenCalledOnce()
  expect(download.click.mock.instances[0]).toHaveAttribute('download', `research-${researchFixture.run_id}.json`)
  const blob = download.create.mock.calls[0][0] as Blob
  const body = await new Promise<string>(resolve => { const reader = new FileReader(); reader.onload = () => resolve(String(reader.result)); reader.readAsText(blob) })
  expect(JSON.parse(body)).toEqual(fresh)
  expect(body).not.toContain('Bearer')
  expect(body).not.toContain('test-only')
  expect(screen.getByText(/Authorized research record downloaded/)).toBeVisible()
})
test.each([401, 403, 404, 409, 503])('denied export %s never downloads cached data', async status => {
  vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(new Response(JSON.stringify({ ...fixture, research: researchFixture })))
    .mockResolvedValueOnce(new Response('{}', { status }))
  const download = downloads(); const expired = vi.fn()
  show(expired)
  await userEvent.setup().click(await screen.findByRole('button', { name: 'Export research record' }))
  if (status === 401) expect(expired).toHaveBeenCalledOnce()
  else await screen.findByRole('alert')
  expect(download.create).not.toHaveBeenCalled()
  expect(download.click).not.toHaveBeenCalled()
  expect(screen.queryByText('Compare energy storage options')).not.toBeInTheDocument()
})
test.each([null, '2000-01-01T00:00:00Z', 'invalid'])('source-bearing export requires current authoritative future retention (%s)', async retention_until => {
  vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(new Response(JSON.stringify({ ...fixture, research: researchFixture })))
    .mockResolvedValueOnce(new Response(JSON.stringify({ ...fixture, research: { ...researchFixture, retention_until } })))
  const download = downloads(); show()
  await userEvent.setup().click(await screen.findByRole('button', { name: 'Export research record' }))
  expect(screen.getByRole('alert')).toHaveTextContent('Source retention is unavailable or expired')
  expect(download.create).not.toHaveBeenCalled()
})

test('monitoring workbench shows actual plans, lifecycle and run associations', async () => {
  const monitoring = { status: 'ACTIVE', reason: 'Monitoring is active.',
    schedule: { schedule_ref: 'sch_test', version: 'fulfilment-v0.1', canonical_version: 7 },
    plans: [{ run_ref: 'res_plan', data: { version: 'accepted-fulfilment-plan-v0.1', accepted_plan: {
      plan_ref: 'pln_test', valid_until: '2030-01-01T00:00:00Z', required_capabilities: ['research'],
      recurrence: {kind: 'INTERVAL', timezone: 'UTC', interval_minutes: 60, starts_at:'2026-10-15T03:00:00Z', expires_at:null} } } }],
    history: [{ occurrence_ref: 'occ_test', due_at: '2026-10-15T03:30:00Z', status: 'COMPLETED', decision: 'Completed with a final brief.', run_ref: researchFixture.run_id }],
    transitions: [{ status: 'ACTIVE', reason: 'Plan admitted', occurred_at: '2026-10-15T03:00:00Z' }], executions: [researchFixture] }
  vi.spyOn(globalThis, 'fetch').mockImplementation(async () => new Response(JSON.stringify({ ...fixture, monitoring })))
  show()
  await screen.findByText('Accepted intent · version 7')
  await userEvent.click(screen.getByRole('button', { name: 'Monitoring' }))
  expect(screen.getByText('pln_test')).toBeVisible()
  expect(screen.getByText(/Planning execution details have separate authorization and retention/)).toBeVisible()
  expect(screen.getByText('Completed with a final brief.')).toBeVisible()
  expect(screen.getByRole('button', { name: 'Inspect investigation' })).toBeVisible()
})
