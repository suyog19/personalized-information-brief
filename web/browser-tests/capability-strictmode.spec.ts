import { test, expect } from '@playwright/test'

test('development UI saves capability changes after Strict Mode effect replay', async ({ page }) => {
  let settings = { version: 0, allow_fetch_all_public: false, allow_inspect_all_public: false,
    allow_store_all_public: false, enable_brief_composition: false, enable_recurring_monitoring: false,
    enable_world_knowledge: false, enable_attention_intelligence: false,
    enable_personalized_research: false, enable_feedback_adaptation: false }
  const writes: unknown[] = []
  const mock = async (route: import('@playwright/test').Route) => {
    const path = new URL(route.request().url()).pathname
    let status = 200
    let body: unknown = {}
    if (path === '/auth/otp/request') status = 202
    else if (path === '/auth/otp/verify') body = { accessToken: 'test-only-admin' }
    else if (path === '/me') body = { user: { emailId: 'admin@example.test', status: 'ACTIVE', roles: ['USER', 'ADMIN'] } }
    else if (path === '/api/v1/capabilities') body = { provider_administration: true, research_workbench: false }
    else if (path === '/api/v1/admin/providers') body = { items: [], supported_models: {}, active_llm: { provider: 'openai', version: 0 } }
    else if (path === '/api/v1/admin/capabilities') {
      if (route.request().method() === 'PATCH') {
        const { expected_version, ...patch } = route.request().postDataJSON()
        expect(expected_version).toBe(settings.version)
        writes.push({ expected_version, ...patch })
        settings = { ...settings, ...patch, version: settings.version + 1 }
      }
      body = settings
    } else status = 404
    await route.fulfill({ status, json: body })
  }
  // Only synthetic HTTP boundaries; no real identity, database or providers.
  await page.route('**/auth/**', mock)
  await page.route('**/me', mock)
  await page.route('**/api/**', mock)
  await page.goto('/admin/capabilities')
  await page.getByRole('button', { name: 'Sign in', exact: true }).click()
  await page.getByLabel('Email', { exact: true }).fill('admin@example.test')
  await page.getByRole('button', { name: 'Send code', exact: true }).click()
  await page.getByLabel('Email code').fill('123456')
  await page.getByRole('button', { name: 'Verify code', exact: true }).click()
  const section = page.getByRole('region', { name: 'Capability settings' })
  await section.getByRole('checkbox', { name: /Enable final brief composition/ }).check()
  await section.getByRole('button', { name: 'Save capabilities' }).click()
  await expect(section.getByText('Capabilities saved.')).toBeVisible()
  expect(writes).toEqual([{ expected_version: 0, enable_brief_composition: true }])
  settings = { ...settings, enable_world_knowledge: true, version: settings.version + 1 }
  await section.getByRole('button', { name: 'Refresh saved capabilities' }).click()
  await expect(section.getByText(/Saved capabilities refreshed/)).toBeVisible()
  await expect(section.getByRole('checkbox', { name: /Enable World Knowledge/ })).toBeChecked()
})
