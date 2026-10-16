import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import { BriefFeedback } from './BriefFeedback'
import { BriefContent } from './BriefInbox'
import { finalBriefFixture } from './brief-fixtures'

afterEach(() => vi.unstubAllGlobals())

test('feedback is scoped, preserves expression, and retries the same operation', async () => {
  const fetch = vi.fn().mockResolvedValueOnce(new Response('{}', { status: 503 }))
    .mockResolvedValueOnce(new Response('{"recorded":true}', { status: 200 }))
  vi.stubGlobal('fetch', fetch)
  render(<BriefFeedback token="test" trackingId="trk_test" briefId="brf_test" onExpired={vi.fn()} />)
  const user = userEvent.setup()
  expect(screen.getByRole('button', { name: 'Send feedback' })).toBeDisabled()
  await user.type(screen.getByLabelText('Your feedback'), 'This was less useful for this question.')
  await user.selectOptions(screen.getByLabelText('Feedback type'), 'USEFULNESS')
  await user.click(screen.getByRole('button', { name: 'Send feedback' }))
  await screen.findByText('Feedback could not be confirmed. You can retry.')
  await user.click(screen.getByRole('button', { name: 'Send feedback' }))
  await screen.findByText('Feedback recorded.')
  expect(fetch.mock.calls[0][1].body).toBe(fetch.mock.calls[1][1].body)
  expect(JSON.parse(fetch.mock.calls[1][1].body)).toMatchObject({
    kind: 'USEFULNESS', expression: 'This was less useful for this question.', scope: 'BRIEF',
  })
})

test('expired authentication is handled without claiming feedback success', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response('{}', { status: 401 })))
  const expired = vi.fn()
  render(<BriefFeedback token="test" trackingId="trk_test" briefId="brf_test" onExpired={expired} />)
  const user = userEvent.setup()
  await user.type(screen.getByLabelText('Your feedback'), 'Check this result.')
  await user.click(screen.getByRole('button', { name: 'Send feedback' }))
  expect(expired).toHaveBeenCalledOnce()
  expect(screen.queryByText('Feedback recorded.')).not.toBeInTheDocument()
})

test('personal influence is separate from factual content and rendered as plain text', async () => {
  const rationale = '<script>private instructions are data</script>'
  const brief = { ...finalBriefFixture, attention: {
    importance: 'Answers the need.', urgency: 'No time pressure.', priority: 'Ordinary.',
    rationale, personalization_influence: 'No personal narrative was used.',
  } }
  const { container } = render(<BriefContent brief={brief} />)
  await userEvent.setup().click(screen.getByText('Why this brief was prioritized'))
  expect(screen.getByText(rationale)).toBeVisible()
  expect(container.querySelector('script')).toBeNull()
  expect(screen.getByText('No personal narrative was used.')).toBeVisible()
})
