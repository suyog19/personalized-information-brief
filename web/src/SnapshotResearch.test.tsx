import { cleanup, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import { ResearchResult, SourceReferences } from './ResearchResult'
import { researchFixture } from './research-fixtures'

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

test('replay citations disclose fixture provenance without navigating to replay identifiers', () => {
  const source = { ...researchFixture.observations[0], source_url: 'https://pib-snapshot.invalid/releases/a/documents/b', snapshot: { kind: 'synthetic_fixture', release_sha256: 'a'.repeat(64), version_id: 'b' } }
  render(<SourceReferences run={{ ...researchFixture, observations: [source] }} refs={[source.observation_ref]} />)
  expect(screen.getByText(/local synthetic_fixture replay/)).toBeVisible()
  expect(screen.queryByRole('link', { name: source.source_title! })).not.toBeInTheDocument()
})
