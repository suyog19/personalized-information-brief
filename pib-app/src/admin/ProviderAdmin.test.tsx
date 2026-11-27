import { beforeEach, expect, it, vi } from 'vitest'
import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { ProviderAdmin } from './ProviderAdmin'

const names = ['openai', 'anthropic', 'exa', 'tavily', 'parallel', 'brave', 'perplexity', 'firecrawl']
type Row = { provider: string; enabled: boolean; budget_usd: string; model_id: string | null; version: number }
let active: { provider: string; version: number }
let values: Row[]
let batches: Record<string, unknown>[][]
let selections: Record<string, unknown>[]
let credentialCalls: { provider: string; method: string; body: Record<string, unknown> }[]
let credentials: Record<string, { status: string; revision: string }>
let configStatus: number
let readStatus: number
let failedCredential: string
const expired = vi.fn()
const back = vi.fn()
beforeEach(() => {
  active = { provider: 'openai', version: 0 }; configStatus = 200; readStatus = 200; failedCredential = ''; batches = []; selections = []; credentialCalls = []
  expired.mockReset(); back.mockReset()
  values = names.map(provider => ({ provider, enabled: false, budget_usd: '0', model_id: null, version: 0 }))
  credentials = Object.fromEntries(names.map(provider => [provider, { status: 'not_configured', revision: '0' }]))
  vi.stubGlobal('fetch', vi.fn(async (path: string, init: RequestInit) => {
    if (path === '/api/v1/admin/capabilities') return new Response(JSON.stringify({ version: 0, allow_fetch_all_public: false, allow_inspect_all_public: false, allow_store_all_public: false, enable_brief_composition: false, enable_recurring_monitoring: false }), { status: readStatus })
    if (path.endsWith('/credential')) {
      const provider = path.split('/').at(-2)!
      if (init.method !== 'GET') {
        const body = JSON.parse(String(init.body))
        credentialCalls.push({ provider, method: init.method!, body })
        credentials[provider] = { status: init.method === 'PUT' ? 'configured' : 'not_configured',
          revision: String(credentialCalls.length).repeat(32) }
        if (provider === failedCredential) return new Response('{}', { status: 503 })
      }
      return new Response(JSON.stringify(credentials[provider]), { status: readStatus })
    }
    if (init.method === 'PUT') {
      const { updates, active_llm } = JSON.parse(String(init.body))
      batches.push(updates)
      if (configStatus !== 200) return new Response('{}', { status: configStatus })
      if (active_llm) { selections.push(active_llm); active = { provider: active_llm.provider, version: active.version + 1 } }
      values = values.map(row => {
        const update = updates.find((item: Record<string, unknown>) => item.provider === row.provider)
        return update ? { ...row, ...update, version: row.version + 1 } : row
      })
      return new Response(JSON.stringify({ items: values.filter(row => updates.some((u: Row) => u.provider === row.provider)), active_llm: active }))
    }
    return new Response(JSON.stringify({ items: values, supported_models: { openai: ['gpt-6-sol', 'gpt-6.1-sol', 'gpt-6.2-sol'], anthropic: ['claude-sonnet-5-5', 'claude-opus-5-5'] }, active_llm: active }), { status: readStatus })
  }))
})
function open() { render(<ProviderAdmin token="synthetic-session" onBack={back} onExpired={expired} />) }
async function loaded() { open(); return await screen.findByRole('button', { name: 'Save Changes' }) }
const row = (name: string) => screen.getByRole('rowheader', { name: new RegExp(`^${name}`) }).closest('tr')!

it('cycles all advertised OpenAI models through save and remount without resubmitting credentials', async () => {
  values = values.map(value => value.provider === 'openai' ? { ...value, enabled: true, model_id: 'gpt-6-sol', version: 2 } : value)
  const user = userEvent.setup(); let view = render(<ProviderAdmin token="synthetic-session" onBack={back} onExpired={expired} />)
  await screen.findByRole('button', { name: 'Save Changes' })
  for (const [index, model] of ['gpt-6.1-sol', 'gpt-6.2-sol', 'gpt-6-sol'].entries()) {
    await user.selectOptions(screen.getByLabelText('OpenAI model'), model)
    await user.click(screen.getByRole('button', { name: 'Save Changes' }))
    await screen.findByText('All changes saved.')
    expect(batches.at(-1)).toEqual([{ provider: 'openai', expected_version: index + 2, model_id: model }])
    expect(values.find(value => value.provider === 'openai')).toMatchObject({ enabled: true, budget_usd: '0', model_id: model, version: index + 3 })
    view.unmount(); view = render(<ProviderAdmin token="synthetic-session" onBack={back} onExpired={expired} />)
    await screen.findByRole('button', { name: 'Save Changes' })
    expect(screen.getByLabelText('OpenAI model')).toHaveValue(model)
    expect(screen.getByRole('button', { name: 'Save Changes' })).toBeDisabled()
  }
  expect(batches).toHaveLength(3)
  expect(credentialCalls).toEqual([]); expect(selections).toEqual([])
})

it('preserves provider-specific models while switching and durably saves active selection', async () => {
  const user = userEvent.setup(); await loaded()
  await user.selectOptions(screen.getByLabelText('OpenAI model'), 'gpt-6-sol')
  await user.selectOptions(screen.getByLabelText('Active LLM provider'), 'anthropic')
  expect(screen.queryByRole('option', { name: 'gpt-6-sol' })).toBeNull()
  await user.selectOptions(screen.getByLabelText('Anthropic model'), 'claude-opus-5-5')
  await user.click(screen.getByLabelText('anthropic enabled'))
  await user.selectOptions(screen.getByLabelText('Active LLM provider'), 'openai')
  expect(screen.getByLabelText('OpenAI model')).toHaveValue('gpt-6-sol')
  await user.selectOptions(screen.getByLabelText('Active LLM provider'), 'anthropic')
  expect(screen.getByLabelText('Anthropic model')).toHaveValue('claude-opus-5-5')
  await user.click(screen.getByRole('button', { name: 'Save Changes' }))
  await screen.findByText('All changes saved.')
  expect(active.provider).toBe('anthropic')
  expect(selections).toEqual([{ provider: 'anthropic', expected_version: 0, expected_provider_version: 0 }])
  expect(values.find(value => value.provider === 'openai')?.model_id).toBe('gpt-6-sol')
  expect(screen.getByText(/Saved active provider: anthropic/)).toBeVisible()
})

it('separates LLM controls, has no Model column or row saves, uses whole-dollar zero defaults', async () => {
  const save = await loaded()
  expect(screen.getByRole('heading', { name: 'LLM Configuration' })).toBeVisible()
  expect(screen.getByRole('heading', { name: 'Provider Configuration' })).toBeVisible()
  expect(screen.getByRole('combobox', { name: 'OpenAI model' })).toHaveValue('')
  expect(within(screen.getByRole('table')).queryByRole('combobox')).toBeNull()
  expect(within(screen.getByRole('table')).getAllByRole('columnheader')).toHaveLength(4)
  expect(screen.queryByRole('columnheader', { name: 'Model' })).toBeNull()
  expect(screen.queryByRole('button', { name: /^Save$/ })).toBeNull()
  expect(screen.getAllByRole('button', { name: 'Save Changes' })).toHaveLength(1)
  expect(screen.getAllByRole('checkbox', { name: / enabled$/ })).toHaveLength(8)
  for (const input of screen.getAllByRole('spinbutton')) {
    expect(input).toHaveAttribute('step', '1'); expect(input).toHaveAttribute('min', '0'); expect(input).toHaveValue(0)
  }
  expect(save).toBeDisabled()
})

it('stages multiple edited providers and model together; leaves unedited fields out', async () => {
  const user = userEvent.setup(); const save = await loaded()
  await user.click(screen.getByRole('checkbox', { name: 'openai enabled' }))
  await user.selectOptions(screen.getByRole('combobox', { name: 'OpenAI model' }), 'gpt-6-sol')
  await user.clear(screen.getByLabelText('openai budget USD')); await user.type(screen.getByLabelText('openai budget USD'), '10')
  await user.click(screen.getByRole('checkbox', { name: 'brave enabled' }))
  expect(batches).toEqual([])
  await user.click(save)
  await screen.findByText('All changes saved.')
  expect(batches).toEqual([[{ provider: 'openai', expected_version: 0, enabled: true, budget_usd: '10', model_id: 'gpt-6-sol' },
    { provider: 'brave', expected_version: 0, enabled: true }]])
  expect(save).toBeDisabled(); expect(credentialCalls).toEqual([])
})

it('rejects negative/fractional/empty budgets without rounding and accepts zero', async () => {
  const user = userEvent.setup(); const save = await loaded()
  const budget = screen.getByLabelText('brave budget USD')
  for (const invalid of ['1.5', '-1', '']) {
    await user.clear(budget); if (invalid) await user.type(budget, invalid)
    expect(save).toBeDisabled()
  }
  await user.type(budget, '0'); await user.click(screen.getByLabelText('brave enabled'))
  expect(save).toBeEnabled()
})

it('discards settings and credential drafts without mutating either store', async () => {
  const user = userEvent.setup(); await loaded()
  await user.selectOptions(screen.getByRole('combobox', { name: 'OpenAI model' }), 'gpt-6-sol')
  await user.click(screen.getByLabelText('exa enabled'))
  await user.click(within(row('exa')).getByRole('button', { name: 'Add credential' }))
  await user.type(screen.getByLabelText('exa new credential'), 'synthetic-unsaved')
  await user.click(screen.getByRole('button', { name: 'Discard Changes' }))
  expect(screen.getByRole('combobox', { name: 'OpenAI model' })).toHaveValue('')
  expect(screen.getByLabelText('exa enabled')).not.toBeChecked()
  expect(screen.queryByLabelText('exa new credential')).toBeNull()
  expect(batches).toEqual([]); expect(credentialCalls).toEqual([])
})

it.each([409, 503])('preserves draft after failed configuration %s and reconciles before retry', async status => {
  const user = userEvent.setup(); await loaded()
  await user.click(screen.getByLabelText('brave enabled'))
  await user.click(within(row('exa')).getByRole('button', { name: 'Add credential' }))
  await user.type(screen.getByLabelText('exa new credential'), 'synthetic-unsent')
  configStatus = status
  await user.click(screen.getByRole('button', { name: 'Save Changes' }))
  await screen.findByText(/No credentials were submitted|no credentials were submitted/)
  expect(screen.getByLabelText('brave enabled')).toBeChecked()
  expect(screen.getByLabelText('exa new credential')).toHaveValue('synthetic-unsent')
  expect(credentialCalls).toEqual([])
  expect(screen.getByRole('button', { name: 'Save Changes' })).toBeDisabled()
  values = values.map(value => value.provider === 'brave' ? { ...value, budget_usd: '9', version: 3 } : value)
  configStatus = 200
  await user.click(screen.getByRole('button', { name: 'Refresh saved values' }))
  await waitFor(() => expect(screen.getByLabelText('brave budget USD')).toHaveValue(9))
  expect(screen.getByLabelText('brave enabled')).toBeChecked()
  await user.click(screen.getByRole('button', { name: 'Save Changes' }))
  await screen.findByText('All changes saved.')
  expect(batches.at(-1)).toEqual([{ provider: 'brave', expected_version: 3, enabled: true }])
})

it('records partial outcomes, clears submitted secrets and never blindly replays a completed rotation', async () => {
  const user = userEvent.setup(); await loaded()
  await user.click(screen.getByLabelText('brave enabled'))
  for (const provider of ['openai', 'anthropic', 'exa', 'tavily']) {
    await user.click(within(row(provider)).getByRole('button', { name: 'Add credential' }))
    await user.type(screen.getByLabelText(`${provider} new credential`), 'synthetic-' + provider)
  }
  failedCredential = 'exa'
  await user.click(screen.getByRole('button', { name: 'Save Changes' }))
  await screen.findByText(/Partially saved:/)
  expect(credentialCalls.map(value => value.provider)).toEqual(['openai', 'anthropic', 'exa'])
  expect(screen.queryByLabelText('openai new credential')).toBeNull()
  expect(screen.queryByLabelText('exa new credential')).toBeNull()
  expect(screen.getByLabelText('tavily new credential')).toHaveValue('synthetic-tavily')
  expect(screen.getByRole('button', { name: 'Save Changes' })).toBeDisabled()
  await user.click(screen.getByRole('button', { name: 'Accept current credential status' }))
  failedCredential = ''
  await user.click(screen.getByRole('button', { name: 'Save Changes' }))
  await screen.findByText('All changes saved.')
  expect(credentialCalls.map(value => value.provider)).toEqual(['openai', 'anthropic', 'exa', 'tavily'])
  expect(batches).toHaveLength(1)
  expect(localStorage.length).toBe(0); expect(sessionStorage.length).toBe(0)
})

it('denies revoked administration and expires authentication', async () => {
  const user = userEvent.setup(); await loaded()
  await user.click(screen.getByLabelText('openai enabled')); configStatus = 404
  await user.click(screen.getByRole('button', { name: 'Save Changes' }))
  await screen.findByText(/not authorized/)
  expect(screen.queryByRole('checkbox')).toBeNull()
})
it('requires a warning before leaving an unsaved draft', async () => {
  const user = userEvent.setup(); await loaded()
  const confirm = vi.spyOn(window, 'confirm').mockReturnValue(false)
  await user.click(screen.getByLabelText('exa enabled'))
  await user.click(screen.getByRole('button', { name: '‹ Back' })); expect(back).not.toHaveBeenCalled()
  confirm.mockReturnValue(true)
  await user.click(screen.getByRole('button', { name: '‹ Back' })); expect(back).toHaveBeenCalledOnce()
  confirm.mockRestore()
})

it('preserves a legacy fractional budget when only another field is edited', async () => {
  values = values.map(value => value.provider === 'brave' ? { ...value, budget_usd: '2.5' } : value)
  const user = userEvent.setup(); await loaded()
  await user.click(screen.getByLabelText('exa enabled'))
  await user.click(screen.getByRole('button', { name: 'Save Changes' }))
  await screen.findByText('All changes saved.')
  expect(batches).toEqual([[{ provider: 'exa', expected_version: 0, enabled: true }]])
  expect(screen.getByLabelText('brave budget USD')).toHaveValue(2.5)
})

it('clears plaintext drafts when the session token changes', async () => {
  const user = userEvent.setup()
  const view = render(<ProviderAdmin token="synthetic-first-session" onBack={back} onExpired={expired} />)
  await screen.findByRole('button', { name: 'Save Changes' })
  await user.click(within(row('exa')).getByRole('button', { name: 'Add credential' }))
  await user.type(screen.getByLabelText('exa new credential'), 'synthetic-private-draft')
  view.rerender(<ProviderAdmin token="synthetic-next-session" onBack={back} onExpired={expired} />)
  await screen.findByRole('button', { name: 'Save Changes' })
  expect(screen.queryByLabelText('exa new credential')).toBeNull()
  expect(credentialCalls).toEqual([])
})
