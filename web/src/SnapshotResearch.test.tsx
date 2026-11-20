import { cleanup, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import { ResearchResult, SourceReferences } from './ResearchResult'
import { researchFixture } from './research-fixtures'
import { BriefContent, type FinalBrief } from './BriefInbox'

afterEach(() => { cleanup(); vi.restoreAllMocks(); vi.unstubAllEnvs() })

test('academic source selector sends only source mode and internal predecessor', async () => {
  vi.stubEnv('VITE_PIB_ACADEMIC_DEMO', '1')
  const running = { ...researchFixture, status: 'RUNNING', source_binding: { mode: 'SNAPSHOT', release_sha256: 'a'.repeat(64) } }
  const fetch = vi.spyOn(globalThis, 'fetch')
    .mockResolvedValueOnce(new Response(JSON.stringify({ available: true, run: null, source_selection: true })))
    .mockResolvedValueOnce(new Response(JSON.stringify(running), { status: 202 }))
    .mockResolvedValue(new Response(JSON.stringify({ available: true, run: running, source_selection: true })))
  render(<ResearchResult token="fixture" id="trk_fixture" etag='"version-7"' onExpired={vi.fn()} />)
  const selector = await screen.findByRole('combobox', { name: 'Research source' })
  expect(selector).toHaveValue('LIVE')
  expect(screen.getAllByRole('combobox')).toHaveLength(1)
  expect(screen.getAllByRole('option').map(o => o.textContent)).toEqual(['Live Internet', 'Snapshot Library'])
  await userEvent.selectOptions(selector, 'SNAPSHOT')
  expect(fetch).toHaveBeenCalledTimes(1)
  await userEvent.click(screen.getByRole('button', { name: 'Research now' }))
  await screen.findByText('Research in progress')
  const posted = fetch.mock.calls.find(call => call[1]?.method === 'POST')!
  expect(JSON.parse(posted[1]!.body as string)).toEqual({ source_mode: 'SNAPSHOT', previous_run: null })
  expect(selector).toBeDisabled()
})

test.each([['0', true], ['1', false]])('selector needs both academic composition and server availability %s/%s', async (flag, available) => {
  vi.stubEnv('VITE_PIB_ACADEMIC_DEMO', flag)
  vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(JSON.stringify({ available: true, run: null, source_selection: available })))
  render(<ResearchResult token="fixture" id="trk_fixture" onExpired={vi.fn()} />)
  await screen.findByText('Not researched yet.')
  expect(screen.queryByRole('combobox')).not.toBeInTheDocument()
})

test('ordinary Research again switches to live without restart or release input', async () => {
  vi.stubEnv('VITE_PIB_ACADEMIC_DEMO', '1')
  const before = { ...researchFixture, demo_again_eligible: true, source_binding: { mode: 'SNAPSHOT', release_sha256: 'a'.repeat(64) } }
  const fetch = vi.spyOn(globalThis, 'fetch')
    .mockResolvedValueOnce(new Response(JSON.stringify({ available: true, run: before, source_selection: true })))
    .mockResolvedValue(new Response(JSON.stringify({ ...before, status: 'RUNNING' }), { status: 202 }))
  render(<ResearchResult token="fixture" id="trk_fixture" etag='"version-7"' onExpired={vi.fn()} />)
  await screen.findByRole('combobox')
  await userEvent.click(screen.getByRole('button', { name: 'Research again' }))
  await waitFor(() => expect(fetch.mock.calls.some(c => c[1]?.method === 'POST')).toBe(true))
  const posted = fetch.mock.calls.find(call => call[1]?.method === 'POST')!
  expect(JSON.parse(posted[1]!.body as string)).toEqual({ source_mode: 'LIVE', previous_run: researchFixture.run_id })
})

test('academic Research now uses the manual predecessor after a scheduled run', async () => {
  vi.stubEnv('VITE_PIB_ACADEMIC_DEMO', '1')
  const scheduled = { ...researchFixture, scheduled: true, status: 'COMPLETED' }
  const previous = 'res_' + 'a'.repeat(32)
  const fetch = vi.spyOn(globalThis, 'fetch')
    .mockResolvedValueOnce(new Response(JSON.stringify({ available: true, run: scheduled, source_selection: true, on_demand_run_id: previous })))
    .mockResolvedValue(new Response(JSON.stringify({ ...scheduled, scheduled: false, status: 'RUNNING' }), { status: 202 }))
  render(<ResearchResult token="fixture" id="trk_fixture" etag='"version-7"' onExpired={vi.fn()} />)
  await userEvent.click(await screen.findByRole('button', { name: 'Research now' }))
  const posted = fetch.mock.calls.find(call => call[1]?.method === 'POST')!
  expect(JSON.parse(posted[1]!.body as string)).toEqual({ source_mode: 'LIVE', previous_run: previous })
})

test('replay citations disclose fixture provenance without navigating to replay identifiers', () => {
  const source = { ...researchFixture.observations[0], source_url: 'https://pib-snapshot.invalid/releases/a/documents/b', snapshot: { kind: 'synthetic_fixture', release_sha256: 'a'.repeat(64), version_id: 'b' } }
  render(<SourceReferences run={{ ...researchFixture, observations: [source] }} refs={[source.observation_ref]} />)
  expect(screen.getByText(/local synthetic_fixture replay/)).toBeVisible()
  expect(screen.queryByRole('link', { name: source.source_title! })).not.toBeInTheDocument()
})

test('captured snapshot attribution cannot navigate to changed original pages', () => {
  const source = { ...researchFixture.observations[0], source_url: 'https://pib-snapshot.invalid/releases/a/documents/b',
    source_mapping_url: 'https://docs.python.org/3.14/howto/free-threading-python.html',
    snapshot: { kind: 'authorized_excerpt', release_sha256: 'a'.repeat(64), version_id: 'b' } }
  render(<SourceReferences run={{ ...researchFixture, observations: [source] }} refs={[source.observation_ref]} />)
  expect(screen.getByText(`Original source (attribution only): ${source.source_mapping_url}`)).toBeVisible()
  expect(screen.queryByRole('link')).not.toBeInTheDocument()
  cleanup()
  const brief = { brief_id: 'fixture', title: 'Fixture', published_at: source.retrieved_at,
    evidence_cutoff: source.retrieved_at, retention_until: source.retrieved_at, need_version: 1,
    current_need: true, assessment: 'SUFFICIENT', sources: [source],
    content: { title: 'Fixture', summary: { text: 'Test only', finding_refs: [] }, findings: [],
      explanation: [], uncertainties: [], limitations: [], unresolved_requirements: [] } } as FinalBrief
  render(<BriefContent brief={brief} />)
  expect(screen.getByText(`Original source (attribution only): ${source.source_mapping_url}`)).toBeVisible()
  expect(screen.queryByRole('link')).not.toBeInTheDocument()
})
