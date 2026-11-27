import { cleanup, render, screen, within } from '@testing-library/react'
import { afterEach, expect, test } from 'vitest'
import { ResearchSummary } from './ResearchFindings'
import { researchFixture } from '../test/research-fixtures'
import type { Development } from '../types'

afterEach(cleanup)
export const correction: Development = {
  title: 'The original study was corrected', explanation: 'The publisher amended the sample size.',
  current: 'The pilot result remains uncertain.', previous: 'The original estimate was higher.',
  uncertainty: 'No causal conclusion.', applicability: 'Adults in this pilot only.',
  changes: ['KNOWLEDGE_CHANGE', 'SOURCE_CORRECTION'], observed_at: '2026-10-15T06:00:00Z',
  time: { state: 'UNKNOWN', qualification: 'Publication correction, not a new experiment.' },
  evidence_refs: [researchFixture.observations[0].observation_ref],
}

test('qualified corrections preserve prior understanding, uncertainty and source attribution', () => {
  render(<ResearchSummary run={{ ...researchFixture, developments: [correction], knowledge_commit: 'COMMITTED' }} />)
  const changes = within(screen.getByRole('region', { name: 'What changed' }))
  expect(changes.getByText(/Our understanding changed/)).toBeVisible()
  expect(changes.queryByText(/A real-world development/)).not.toBeInTheDocument()
  expect(changes.getByText(correction.previous!)).toBeVisible()
  expect(changes.getByText(correction.current!)).toBeVisible()
  expect(changes.getByText(correction.uncertainty)).toBeVisible()
  expect(changes.getByRole('link', { name: 'Inspected source' })).toHaveAttribute('href', 'https://example.org/source')
})

test.each(['REVOKED', 'RUNNING', 'FAILED'] as const)('withholds change narratives when %s', status => {
  render(<ResearchSummary run={{ ...researchFixture, status, developments: [correction] }} />)
  expect(screen.queryByText(correction.current!)).not.toBeInTheDocument()
})

test('no-change and insufficient investigation remain distinguishable', () => {
  render(<ResearchSummary run={{ ...researchFixture, developments: [
    { ...correction, title: 'Bounded no-change assessment', changes: ['NO_CHANGE'] },
    { ...correction, title: 'Unresolved assessment', changes: ['INDETERMINATE'] },
  ], knowledge_commit: 'COMMITTED' }} />)
  expect(screen.getByText('No change substantiated')).toBeVisible()
  expect(screen.getByText('Insufficient evidence to determine change')).toBeVisible()
})

test('a conflict blocks rejected narratives and briefing even with a stale eligible response', () => {
  render(<ResearchSummary run={{ ...researchFixture, developments: [correction], knowledge_commit: 'CONFLICT' }} />)
  expect(screen.getByText(/needs reconciliation/)).toBeVisible()
  expect(screen.queryByText(correction.current!)).not.toBeInTheDocument()
  expect(screen.queryByText('Current understanding')).not.toBeInTheDocument()
  expect(screen.queryByText(researchFixture.briefing!.summary)).not.toBeInTheDocument()
})

test('a cancelled planned state never displays an effective date', () => {
  render(<ResearchSummary run={{ ...researchFixture, developments: [{ ...correction,
    time: { state: 'CANCELLED', planned_for: '2026-11-01T00:00:00Z', qualification: 'Cancelled before effect.' },
  }], knowledge_commit: 'COMMITTED' }} />)
  expect(screen.getByText(/Cancelled plan for/)).toBeVisible()
  expect(screen.queryByText(/Effective from/)).not.toBeInTheDocument()
})
