import { test, expect } from '@playwright/test'
import { spawn, type ChildProcess } from 'node:child_process'
import { existsSync } from 'node:fs'
import { readFile } from 'node:fs/promises'
import { resolve } from 'node:path'

const base = 'http://127.0.0.1:18158'
let server: ChildProcess
test.skip(!process.env.PIB_TEST_POSTGRES_DSN, 'Disposable PostgreSQL required; no real providers or IAM')
test.beforeAll(async () => {
  const root = resolve('..')
  const venv = resolve(root, '.venv', process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python')
  const env = { ...process.env }
  for (const key of Object.keys(env)) if (/^AWS_|_API_KEY$|_SECRET$|_TOKEN$/.test(key)) delete env[key]
  server = spawn(process.env.PIB_TEST_PYTHON || (existsSync(venv) ? venv : 'python'), ['-m', 'tests.execution_trace_server'], {
    cwd: root, env, windowsHide: true, stdio: 'pipe',
  })
  server.stdout?.resume(); server.stderr?.resume()
  await expect.poll(async () => { try { return (await fetch(base)).status } catch { return 0 } }, { timeout: 30000 }).toBe(200)
})
test.afterAll(async () => {
  if (!server || server.exitCode !== null) return
  const exited = new Promise<void>(resolveExit => server.once('exit', () => resolveExit()))
  if (process.platform === 'win32') {
    spawn('taskkill', ['/PID', String(server.pid), '/T', '/F'], { windowsHide: true, stdio: 'ignore' })
  } else server.kill()
  await exited
})

test('Admin inspects and downloads exact PostgreSQL artifacts; User is denied', async ({ page }) => {
  await page.goto(`${base}/admin/providers`)
  await page.getByRole('button', { name: 'Sign in', exact: true }).click()
  await page.getByLabel('Email', { exact: true }).fill('admin@example.test')
  await page.getByRole('button', { name: 'Send code', exact: true }).click()
  await page.getByLabel('Email code').fill('123456')
  await page.getByRole('button', { name: 'Verify code', exact: true }).click()
  const section = page.getByRole('region', { name: 'LLM Execution Trace' })
  await expect(section.getByText('ON', { exact: true })).toBeVisible()
  await section.getByRole('button', { name: 'Search LLM calls' }).click()
  const row = section.getByRole('row').filter({ hasText: 'synthetic:large-response' }).filter({ hasText: 'RESPONSE' }).last()
  await row.getByRole('button', { name: /Inspect/ }).click()
  await expect(section.getByRole('button', { name: 'Next segment' })).toBeEnabled()
  const download = page.waitForEvent('download')
  await section.getByRole('button', { name: 'Download original bytes' }).click()
  const file = await download
  expect(await readFile((await file.path())!, 'utf8')).toBe(JSON.stringify({ synthetic: 'x'.repeat(131072), tail: 'original-tail' }).replaceAll(':', ': ').replaceAll(',', ', '))
  const withheld = section.getByRole('row').filter({ hasText: 'synthetic:thinking-response' }).last()
  await withheld.getByRole('button', { name: /Inspect/ }).click()
  await expect(section.getByRole('region', { name: 'Trace artifact' }).getByText('COMPLETE', { exact: true })).toBeVisible()
  await expect(section.getByRole('button', { name: 'Download original bytes' })).toBeVisible()
  await expect(section.getByLabel('Original artifact segment')).toContainText('thinking')
  const response = await page.request.get(`${base}/api/v1/admin/llm-traces`, { headers: { Authorization: 'Bearer synthetic-user' } })
  expect(response.status()).toBe(404)
})
