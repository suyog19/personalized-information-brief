import { openBuiltFixture, openAdministration } from './fixture-artifact'
import { test, expect } from '@playwright/test'
import { spawn, type ChildProcess } from 'node:child_process'
import { resolve } from 'node:path'

const base = 'http://127.0.0.1:18157'
let server: ChildProcess
test.skip(!process.env.PIB_TEST_POSTGRES_DSN, 'Explicit disposable PostgreSQL TEST database required')
test.describe.configure({ mode: 'serial' })
async function start() {
  const root = resolve('..')
  const env = { ...process.env, PIB_TEST_BROWSER_PORT: '18157' }
  for (const key of Object.keys(env)) if (/API_KEY|AWS_ACCESS|AWS_SECRET|AWS_SESSION/.test(key)) delete env[key as keyof typeof env]
  server = spawn(resolve(root, '.venv', process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python'),
    ['-m', 'tests.provider_admin_server'], { cwd: root, env, windowsHide: true, stdio: 'pipe' })
  server.stdout?.resume(); server.stderr?.resume()
  await expect.poll(async () => {
    try { return (await fetch(base)).status } catch { return 0 }
  }, { timeout: 30000 }).toBe(200)
}
async function stop() {
  if (!server || server.exitCode !== null || server.signalCode !== null) return
  const stopped = new Promise<void>(done => server.once('exit', () => done()))
  if (process.platform === 'win32') {
    const killer = spawn('taskkill', ['/PID', String(server.pid), '/T', '/F'], { windowsHide: true, stdio: 'ignore' })
    await new Promise<void>(done => killer.once('exit', () => done()))
  } else server.kill()
  await stopped
}
test.beforeAll(start)
test.afterAll(stop)

test('real UI/API/PostgreSQL: nine switches, restart, conflict, non-admin denial and expiry', async ({ page, request }) => {
  test.setTimeout(90000)
  const headers = { Authorization: 'Bearer synthetic-admin' }
  const endpoint = base + '/api/v1/admin/capabilities'
  expect((await request.get(endpoint)).status()).toBe(401)
  expect((await request.get(endpoint, { headers: { Authorization: 'Bearer synthetic-user', 'X-Roles': 'ADMIN' } })).status()).toBe(404)
  const before = await (await request.get(endpoint, { headers })).json()
  const flags = ['allow_fetch_all_public', 'allow_inspect_all_public', 'allow_store_all_public', 'enable_brief_composition', 'enable_recurring_monitoring', 'enable_world_knowledge', 'enable_attention_intelligence', 'enable_personalized_research', 'enable_feedback_adaptation']
  await request.patch(endpoint, { headers, data: { expected_version: before.version, ...Object.fromEntries(flags.map(flag => [flag, false])) } })
  await openBuiltFixture(page, base)
  await page.getByRole('button', { name: 'Sign in', exact: true }).click()
  await page.getByLabel('Email', { exact: true }).fill('admin@example.test')
  await page.getByRole('button', { name: 'Send code' }).click()
  await page.getByLabel('Email code').fill('123456')
  await page.getByRole('button', { name: 'Verify code' }).click()
  await openAdministration(page)
  await page.getByRole('link', { name: 'Capabilities', exact: true }).click()
  const section = page.getByRole('region', { name: 'Capability settings' })
  await expect(section.getByRole('checkbox')).toHaveCount(9)
  for (const toggle of await section.getByRole('checkbox').all()) { await expect(toggle).not.toBeChecked(); await toggle.check() }
  await section.getByRole('button', { name: 'Save capabilities' }).click()
  await expect(section.getByText('Capabilities saved.')).toBeVisible()
  const enabled = await (await request.get(endpoint, { headers })).json()
  for (const flag of flags) expect(enabled[flag]).toBe(true)
  await stop(); await start()
  await section.getByRole('button', { name: 'Refresh saved capabilities' }).click()
  await expect(section.getByText(/Saved capabilities refreshed/)).toBeVisible()
  for (const toggle of await section.getByRole('checkbox').all()) await expect(toggle).toBeChecked()
  await section.getByRole('checkbox', { name: /Enable recurring monitoring/ }).uncheck()
  const concurrent = await request.patch(endpoint, { headers, data: { expected_version: enabled.version, allow_store_all_public: false } })
  expect(concurrent.status()).toBe(200)
  await section.getByRole('button', { name: 'Save capabilities' }).click()
  await expect(section.getByText(/Settings changed/)).toBeVisible()
  await expect(section.getByRole('button', { name: 'Save capabilities' })).toBeDisabled()
  page.once('dialog', dialog => dialog.accept())
  await section.getByRole('button', { name: 'Refresh saved capabilities' }).click()
  await expect(section.getByRole('checkbox', { name: /Store all public sources/ })).not.toBeChecked()
  await expect(section.getByRole('checkbox', { name: /Enable recurring monitoring/ })).toBeChecked()
  await page.screenshot({ path: 'test-results/admin-capabilities.png', fullPage: true })
  await page.route('**/api/v1/admin/capabilities', route => route.fulfill({ status: 401, body: '{}' }))
  await section.getByRole('button', { name: 'Refresh saved capabilities' }).click()
  await expect(page.getByRole('heading', { name: 'Sign in', exact: true })).toBeVisible()
  await expect(page.getByRole('region', { name: 'Capability settings' })).toHaveCount(0)
  const final = await (await request.get(endpoint, { headers })).json()
  await request.patch(endpoint, { headers, data: { expected_version: final.version, ...Object.fromEntries(flags.map(flag => [flag, false])) } })
})
