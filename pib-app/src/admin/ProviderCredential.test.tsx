import { expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { ProviderCredential } from './ProviderCredential'

it('shows metadata and an empty password entry, with cancel but no row save', async () => {
  const change = vi.fn(); const user = userEvent.setup()
  const { rerender } = render(<ProviderCredential provider="openai" status={{ status: 'configured', revision: '1' }} disabled={false} onChange={change} />)
  await user.click(screen.getByRole('button', { name: 'Replace credential' }))
  expect(change).toHaveBeenCalledWith({ action: 'put', value: '', revision: '1' })
  rerender(<ProviderCredential provider="openai" status={{ status: 'configured', revision: '1' }}
    draft={{ action: 'put', value: '', revision: '1' }} disabled={false} onChange={change} />)
  expect(screen.getByLabelText('openai new credential')).toHaveAttribute('type', 'password')
  expect(screen.getByLabelText('openai new credential')).toHaveValue('')
  expect(screen.queryByRole('button', { name: /save/i })).toBeNull()
  await user.click(screen.getByRole('button', { name: 'Cancel credential edit' }))
  expect(change).toHaveBeenLastCalledWith()
})
