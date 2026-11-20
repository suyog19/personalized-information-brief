import { openBuiltFixture, openAdministration } from './fixture-artifact'
import { test, expect, type Page } from '@playwright/test'

async function journey(page: Page, base: string, built = false) {
  if (built) await openBuiltFixture(page, base)
  else await page.goto(base)
  await page.getByRole('button', { name: 'Sign in', exact: true }).click()
  await page.getByLabel('Email', { exact: true }).fill('admin@example.test')
  await page.getByRole('button', { name: 'Send code' }).click()
  await page.getByLabel('Email code').fill('123456')
  await page.getByRole('button', { name: 'Verify code' }).click()
  await openAdministration(page)
  await expect(page.getByRole('heading', { name: 'LLM Configuration' })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Provider Configuration' })).toBeVisible()
  await expect(page.getByRole('columnheader', { name: 'Model', exact: true })).toHaveCount(0)
  const row = page.getByRole('row').filter({ has: page.getByRole('rowheader', { name: /^openai/ }) })
  const save = page.getByRole('button', { name: 'Save Changes' })
  await expect(save).toBeDisabled()
  await page.getByRole('checkbox', { name: 'openai enabled' }).check()
  await page.getByRole('checkbox', { name: 'exa enabled' }).check()
  await page.getByRole('combobox', { name: 'OpenAI model' }).selectOption('gpt-6-sol')
  await page.getByLabel('openai budget USD').fill('1.5')
  await expect(save).toBeDisabled()
  await page.getByLabel('openai budget USD').fill('11')
  await row.getByRole('button', { name: 'Add credential' }).click()
  const input = row.getByLabel('openai new credential')
  await expect(input).toHaveAttribute('type', 'password')
  await expect(input).toHaveValue('')
  await input.fill('synthetic-browser-value')
  await save.click()
  await expect(page.getByText('All changes saved.', { exact: true })).toBeVisible()
  await expect(row.getByText('Credential configured', { exact: true })).toBeVisible()
  await expect(input).toHaveCount(0)
  await page.getByRole('button', { name: 'Refresh saved values' }).click()
  await row.getByRole('button', { name: 'Replace credential' }).click()
  await expect(input).toHaveValue('')
  await input.fill('synthetic-discarded')
  await page.getByRole('button', { name: 'Discard Changes' }).click()
  await row.getByRole('button', { name: 'Replace credential' }).click()
  await expect(input).toHaveValue('')
  await input.fill('synthetic-replacement')
  await save.click()
  await expect(page.getByText('All changes saved.', { exact: true })).toBeVisible()
  await row.getByRole('button', { name: 'Remove credential' }).click()
  await expect(row.getByText('Removal pending')).toBeVisible()
  await save.click()
  await expect(row.getByText('Credential not configured', { exact: true })).toBeVisible()
  await expect(page.getByRole('checkbox', { name: 'openai enabled' })).toBeChecked()
  await expect(page.getByLabel('openai budget USD')).toHaveValue('11')
  await expect(page.getByRole('combobox', { name: 'OpenAI model' })).toHaveValue('gpt-6-sol')
  expect(await page.evaluate(() => Object.values(localStorage).join('') + Object.values(sessionStorage).join('')))
    .not.toContain('synthetic-browser-value')
  await page.getByRole('checkbox', { name: 'openai enabled' }).uncheck()
  await page.getByRole('checkbox', { name: 'exa enabled' }).uncheck()
  await page.getByLabel('openai budget USD').fill('0')
  await page.getByRole('combobox', { name: 'OpenAI model' }).selectOption('')
  await save.click()
  await expect(page.getByText('All changes saved.', { exact: true })).toBeVisible()
}

test('staged page workflow with controlled responses', async ({ page }) => {
  const providers = ['openai', 'anthropic', 'exa', 'tavily', 'parallel', 'brave', 'perplexity', 'firecrawl']
  let values = providers.map(provider => ({ provider, enabled: false, budget_usd: '0', model_id: null, version: 0 }))
  let configured = false; let revision = '0'; let mutations = 0; let batches = 0
  await page.route('**/auth/**', route => route.fulfill({ json: { accessToken: 'synthetic-admin' } }))
  await page.route('**/me', route => route.fulfill({ json: { user: { status: 'ACTIVE', roles: ['USER', 'ADMIN'] } } }))
  await page.route('**/api/v1/tracking', route => route.fulfill({ json: { items: [] } }))
  await page.route('**/api/v1/capabilities', route => route.fulfill({ json: { provider_administration: true } }))
  await page.route('**/api/v1/knowledge', route => route.fulfill({ json: { status: 'UNAVAILABLE' } }))
  await page.route('**/api/v1/admin/providers', async route => {
    if (route.request().method() === 'PUT') {
      const { updates } = route.request().postDataJSON(); batches++
      values = values.map(value => { const patch = updates.find((u: { provider: string }) => u.provider === value.provider)
        return patch ? { ...value, ...patch, version: value.version + 1 } : value })
    }
    await route.fulfill({ json: { items: values, supported_models: { openai: ['gpt-6-sol'], anthropic: ['claude-sonnet-5-5', 'claude-opus-5-5'] }, active_llm: { provider: 'openai', version: 0 } } })
  })
  await page.route('**/api/v1/admin/providers/*/credential', async route => {
    const provider = route.request().url().split('/').at(-2)
    if (route.request().method() !== 'GET') {
      expect(route.request().postDataJSON().expected_revision).toBe(revision)
      configured = route.request().method() === 'PUT'; revision = String(++mutations).repeat(32)
    }
    await route.fulfill({ json: { provider, status: provider === 'openai' && configured ? 'configured' : 'not_configured', revision } })
  })
  await journey(page, '/')
  expect(mutations).toBe(3); expect(batches).toBe(2)
})

test('complete page with actual encrypted store and PostgreSQL in isolated TEST', async ({ page, request }) => {
  const base = process.env.PIB_TEST_CREDENTIAL_BROWSER_URL
  test.skip(!base, 'Explicit isolated encrypted-store TEST server required')
  await journey(page, base!, true)
  await page.screenshot({ path: 'test-results/provider-credentials-combined.png', fullPage: true })
  for (const method of ['GET', 'PUT', 'DELETE']) {
    const response = await request.fetch(base! + '/api/v1/admin/providers/openai/credential', {
      method, headers: { Authorization: 'Bearer synthetic-user', 'X-Roles': 'ADMIN' },
      ...(method === 'GET' ? {} : { data: { expected_revision: '0', credential: 'synthetic-denied' } }),
    })
    expect(response.status()).toBe(404)
  }
})
