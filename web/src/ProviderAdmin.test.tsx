import { beforeEach, expect, it, vi } from 'vitest'
import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { ProviderAdmin } from './ProviderAdmin'

const names = ['openai', 'exa', 'tavily', 'parallel', 'brave', 'perplexity', 'firecrawl']
let values: Record<string, unknown>[]
let updates: Record<string, unknown>[]
let status: number
const expired = vi.fn()
beforeEach(() => {
  status = 200; updates = []; expired.mockReset()
  values = names.map(provider => ({ provider, enabled: false, budget_usd: '0', model_id: null,
    spent_usd: '0', reserved_usd: '0', unresolved_usd: '0', remaining_usd: '0', version: 0 }))
  vi.stubGlobal('fetch', vi.fn(async (path: string, init: RequestInit) => {
    let value: unknown = { items: values, supported_models: ['gpt-6-sol'] }
    if (init.method === 'PUT') {
      const update = JSON.parse(String(init.body))
      updates.push(update)
      const provider = path.split('/').at(-1)
      values = values.map(row => row.provider === provider ? {
        ...row, ...update, version: Number(row.version) + 1,
      } : row)
      value = values.find(row => row.provider === provider)
    }
    return new Response(JSON.stringify(value), { status })
  }))
})

function open() {
  render(<ProviderAdmin token="synthetic-session" onBack={vi.fn()} onExpired={expired} />)
}

it('shows exactly seven providers and only the approved settings', async () => {
  open()
  await screen.findByRole('checkbox', { name: 'brave enabled' })
  expect(screen.getAllByRole('checkbox')).toHaveLength(7)
  expect(screen.getAllByRole('spinbutton')).toHaveLength(7)
  expect(screen.getAllByRole('combobox')).toHaveLength(1)
  expect(screen.getByRole('combobox')).toHaveValue('')
  expect(screen.queryByText(/secret reference/i)).toBeNull()
  expect(screen.queryByText(/automatic paid execution/i)).toBeNull()
  expect(screen.getByRole('columnheader', { name: 'Budget — not yet enforced (USD)' })).toBeVisible()
})

it('saves one provider policy with its expected version', async () => {
  const user = userEvent.setup()
  open()
  await user.click(await screen.findByRole('checkbox', { name: 'openai enabled' }))
  await user.selectOptions(screen.getByRole('combobox', { name: 'OpenAI model' }), 'gpt-6-sol')
  const budget = screen.getByRole('spinbutton', { name: 'openai budget USD' })
  await user.clear(budget); await user.type(budget, '10')
  await user.click(within(screen.getByRole('form', { name: 'openai settings' })).getByRole('button'))
  await waitFor(() => expect(updates).toEqual([{
    expected_version: 0, enabled: true, budget_usd: '10', model_id: 'gpt-6-sol',
  }]))
})

it('reports stale writes and refreshes current persisted settings', async () => {
  const user = userEvent.setup()
  open()
  await screen.findByRole('checkbox', { name: 'brave enabled' })
  status = 409
  await user.click(within(screen.getByRole('form', { name: 'brave settings' })).getByRole('button'))
  expect(await screen.findByRole('alert')).toHaveTextContent('Configuration changed')
  status = 200
  values = values.map(row => row.provider === 'brave' ? { ...row, enabled: true, budget_usd: '5' } : row)
  await user.click(screen.getByRole('button', { name: 'Refresh' }))
  await waitFor(() => expect(screen.getByRole('checkbox', { name: 'brave enabled' })).toBeChecked())
  expect(screen.getByRole('spinbutton', { name: 'brave budget USD' })).toHaveValue(5)
})

it('renders no settings when administrator access is denied', async () => {
  status = 404; open()
  expect(await screen.findByRole('alert')).toHaveTextContent('not authorized')
  expect(screen.queryByRole('checkbox')).toBeNull()
})

it('ends the UI session on authentication expiry', async () => {
  status = 401; open()
  await waitFor(() => expect(expired).toHaveBeenCalledOnce())
})

it('removes loaded controls when administrator access is revoked during save', async () => {
  const user = userEvent.setup()
  open()
  await screen.findByRole('checkbox', { name: 'openai enabled' })
  status = 404
  await user.click(within(screen.getByRole('form', { name: 'openai settings' })).getByRole('button'))
  expect(await screen.findByRole('alert')).toHaveTextContent('not authorized')
  expect(screen.queryByRole('checkbox')).toBeNull()
})
