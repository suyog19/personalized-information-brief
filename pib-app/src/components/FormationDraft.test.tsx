import { render, screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import type { Tracking } from './product-api'
import { FormationDraft, canRecover } from './FormationDraft'

const value: Tracking = {
  id: 'trk_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', state: 'error',
  message: 'I could not finish saving.', recovery: {
    version: 'formation-recovery-v0.1', phase: 'interrupted', reason: 'needs_revision',
    run_id: 'run:synthetic', revision: 4, actions: ['refresh', 'edit_request'],
    draft: { kind: 'user_input', text: 'Compare local cycling routes', run_id: 'run:synthetic', revision: 4 }
  }
}
test('shows retained wording explicitly as draft input and never a saved interpretation', () => {
  render(<FormationDraft value={value} />)
  expect(screen.getByText('Compare local cycling routes')).toBeVisible()
  expect(screen.getByText(/not yet saved/)).toBeVisible()
  expect(canRecover(value, 'edit_request')).toBe(true)
})
test.each(['unsupported-version', 'stale-revision', 'other-run'])('hides an ineligible draft: %s', reason => {
  const recovery = { ...value.recovery!,
    ...(reason === 'unsupported-version' ? { version: 'future-version' } : {}),
    ...(reason === 'stale-revision' ? { revision: 5 } : {}),
    ...(reason === 'other-run' ? { run_id: 'run:other' } : {})
  }
  render(<FormationDraft value={{ ...value, recovery }} />)
  expect(screen.queryByText('Compare local cycling routes')).toBeNull()
  expect(screen.getByText(/understanding is not available/)).toBeVisible()
  if (reason === 'unsupported-version') expect(canRecover({ ...value, recovery }, 'edit_request')).toBe(false)
})
