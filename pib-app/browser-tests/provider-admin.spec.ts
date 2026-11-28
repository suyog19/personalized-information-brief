import { test, expect } from '@playwright/test'
import { spawn, type ChildProcess } from 'node:child_process'
import { existsSync } from 'node:fs'
import { readFile } from 'node:fs/promises'
import { resolve } from 'node:path'

const base = 'http://127.0.0.1:18148'
let server: ChildProcess
test.skip(!process.env.PIB_TEST_POSTGRES_DSN, 'Explicit isolated PostgreSQL TEST fixture required')
test.describe.configure({ mode: 'serial' })

async function start() {
  const root = resolve('..')
  const venv = resolve(root, '.venv', process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python')
  const env = { ...process.env }
  for (const key of ['OPENAI_API_KEY', 'ANTHROPIC_API_KEY', 'EXA_API_KEY', 'TAVILY_API_KEY', 'PARALLEL_API_KEY',
    'BRAVE_API_KEY', 'PERPLEXITY_API_KEY', 'FIRECRAWL_API_KEY', 'AWS_ACCESS_KEY_ID',
    'AWS_SECRET_ACCESS_KEY', 'AWS_SESSION_TOKEN']) delete env[key]
  server = spawn(process.env.PIB_TEST_PYTHON || (existsSync(venv) ? venv : 'python'), ['-m', 'tests.provider_admin_server'], {
    cwd: root, env, windowsHide: true, stdio: 'pipe',
  })
  server.stdout?.resume(); server.stderr?.resume()
  await expect.poll(async () => {
    try { return (await fetch(base)).status } catch { return 0 }
  }, { timeout: 30000 }).toBe(200)
}
async function stop() {
  if (server && server.exitCode === null && server.signalCode === null) {
    const exited = new Promise<void>(resolveExit => server.once('exit', () => resolveExit()))
    if (process.platform === 'win32') {
      const killer = spawn('taskkill', ['/PID', String(server.pid), '/T', '/F'], {
        windowsHide: true, stdio: 'ignore',
      })
      await new Promise<void>(resolveKill => killer.once('exit', () => resolveKill()))
    } else server.kill()
    await exited
  }
}
test.beforeAll(start)
test.afterAll(stop)

test('ADMIN configuration persists across actual application restart; regular users are denied', async ({ page, request }) => {
  test.setTimeout(90000)
  async function login(email: string) {
    await page.getByLabel('Email', { exact: true }).fill(email)
    await page.getByRole('button', { name: 'Send code' }).click()
    await page.getByLabel('Email code').fill('123456')
    await page.getByRole('button', { name: 'Verify code' }).click()
  }
  async function openAdministration() {
    const navigation = page.getByRole('navigation', { name: 'Administration', exact: true })
    if (!await navigation.count()) await page.getByRole('link', { name: 'Administration', exact: true }).click()
    await navigation.getByRole('link', { name: 'LLM Providers', exact: true }).click()
  }
  const document = await page.goto(base + '/admin/providers')
  expect(document?.status()).toBe(200)
  expect(await document?.text()).toBe(await readFile(resolve('dist/index.html'), 'utf8'))
  await login('user@example.test')
  await expect(page.getByText('Administration is available only to administrators with access.')).toBeVisible()
  await expect(page.getByRole('link', { name: 'Administration' })).toHaveCount(0)
  await expect(page.getByRole('heading', { name: 'LLM Providers' })).toHaveCount(0)
  expect((await request.get(base + '/api/v1/admin/providers')).status()).toBe(401)
  expect((await request.get(base + '/api/v1/admin/providers', {
    headers: { Authorization: 'Bearer synthetic-user', 'X-Roles': 'ADMIN' },
  })).status()).toBe(404)
  await page.getByRole('button', { name: 'Sign out' }).click()
  await login('admin@example.test')
  await openAdministration()
  await expect(page.getByRole('heading', { name: 'LLM Providers' })).toBeVisible()
  await expect(page.getByRole('checkbox', { name: / enabled$/ })).toHaveCount(12)
  for (const toggle of await page.getByRole('checkbox').all()) await expect(toggle).not.toBeChecked()
  await expect(page.getByRole('combobox', { name: 'OpenAI model' })).toHaveValue('')
  await expect(page.getByRole('columnheader', { name: 'Budget — not yet enforced (USD)' })).toBeVisible()
  await page.getByRole('checkbox', { name: 'openai enabled' }).check()
  await page.getByRole('combobox', { name: 'OpenAI model' }).selectOption('gpt-6-sol')
  await page.getByRole('spinbutton', { name: 'openai budget USD' }).fill('10')
  await page.getByRole('button', { name: 'Save Changes' }).click()
  await expect(page.getByText('All changes saved.')).toBeVisible()
  // Real API/PostgreSQL round trip for every advertised OpenAI model, including switching back.
  for (const model of ['gpt-6.1-sol', 'gpt-6.2-sol', 'gpt-6-sol']) {
    await page.getByRole('combobox', { name: 'OpenAI model' }).selectOption(model)
    await page.getByRole('button', { name: 'Save Changes', exact: true }).click()
    await expect(page.getByText('All changes saved.')).toBeVisible()
    await page.reload()
    await login('admin@example.test')
    await openAdministration()
    await expect(page.getByRole('combobox', { name: 'OpenAI model' })).toHaveValue(model)
    await expect(page.getByRole('checkbox', { name: 'openai enabled' })).toBeChecked()
    await expect(page.getByRole('spinbutton', { name: 'openai budget USD' })).toHaveValue('10')
    await expect(page.getByRole('button', { name: 'Save Changes', exact: true })).toBeDisabled()
  }
  await page.getByLabel('Active LLM provider', { exact: true }).selectOption('anthropic')
  await page.getByLabel('Anthropic model', { exact: true }).selectOption('claude-sonnet-5-5')
  await page.getByLabel('anthropic enabled', { exact: true }).check()
  await page.getByLabel('anthropic budget USD', { exact: true }).fill('20')
  await page.getByRole('button', { name: 'Save Changes', exact: true }).click()
  await expect(page.getByText('All changes saved.')).toBeVisible()
  await stop(); await start()
  await page.getByRole('button', { name: 'Refresh saved values', exact: true }).click()
  await expect(page.getByRole('checkbox', { name: 'openai enabled' })).toBeChecked()
  await expect(page.getByRole('spinbutton', { name: 'openai budget USD' })).toHaveValue('10')
  await expect(page.getByLabel('Active LLM provider', { exact: true })).toHaveValue('anthropic')
  await expect(page.getByLabel('Anthropic model', { exact: true })).toHaveValue('claude-sonnet-5-5')
  await expect(page.getByLabel('anthropic budget USD', { exact: true })).toHaveValue('20')
  await page.screenshot({ path: 'test-results/provider-administration.png', fullPage: true })
  await page.getByLabel('anthropic enabled', { exact: true }).uncheck()
  await page.getByLabel('anthropic budget USD', { exact: true }).fill('0')
  await page.getByLabel('Anthropic model', { exact: true }).selectOption('')
  await page.getByLabel('Active LLM provider', { exact: true }).selectOption('openai')
  await expect(page.getByLabel('OpenAI model', { exact: true })).toHaveValue('gpt-6-sol')
  await page.getByRole('checkbox', { name: 'openai enabled' }).uncheck()
  await page.getByRole('spinbutton', { name: 'openai budget USD' }).fill('0')
  await page.getByRole('combobox', { name: 'OpenAI model' }).selectOption('')
  await page.getByRole('button', { name: 'Save Changes' }).click()
  await expect(page.getByText('All changes saved.')).toBeVisible()
  await page.getByRole('button', { name: 'Refresh saved values', exact: true }).click()
  await expect(page.getByRole('checkbox', { name: 'openai enabled' })).not.toBeChecked()
})
