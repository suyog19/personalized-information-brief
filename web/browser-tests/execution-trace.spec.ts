import { openBuiltFixture } from './fixture-artifact'
import { test, expect } from '@playwright/test'
import { spawn, type ChildProcess } from 'node:child_process'
import { existsSync } from 'node:fs'
import { readFile } from 'node:fs/promises'
import { resolve } from 'node:path'

const base = 'http://127.0.0.1:18158'
let server: ChildProcess
let fixtureRun: string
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
  await expect.poll(async () => {
    if (server.exitCode !== null || server.signalCode !== null) {
      throw new Error(`Trace fixture exited before readiness (code=${server.exitCode}, signal=${server.signalCode})`)
    }
    try { return (await fetch(base)).status } catch { return 0 }
  }, { timeout: 30000 }).toBe(200)
  const identity = await (await fetch(base + '/__test/trace-identity')).json()
  expect(identity.run_id).toEqual(expect.stringMatching(/^run:/))
  fixtureRun = identity.run_id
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
  await openBuiltFixture(page, `${base}/admin/executions`)
  await page.getByRole('button', { name: 'Sign in', exact: true }).click()
  await page.getByLabel('Email', { exact: true }).fill('admin@example.test')
  await page.getByRole('button', { name: 'Send code', exact: true }).click()
  await page.getByLabel('Email code').fill('123456')
  await page.getByRole('button', { name: 'Verify code', exact: true }).click()
  const section = page.getByRole('region', { name: 'LLM Execution Explorer' })
  const index = await (await page.request.get(`${base}/api/v1/admin/llm-traces?run=${encodeURIComponent(fixtureRun)}`, { headers: { Authorization: 'Bearer synthetic-admin' } })).json()
  async function inspect(operation: string) {
    const item = index.items.find((e: any) => e.runtime_run_ref === fixtureRun && e.operation_ref === operation && e.event.event === 'RESPONSE')
    expect(item, `Current fixture run must contain ${operation}`).toBeDefined()
    const params = new URLSearchParams({ run: item.runtime_run_ref,
      call: JSON.stringify([item.execution_kind || 'RUNTIME', item.runtime_run_ref, item.operation_ref]),
      attempt: JSON.stringify([item.trace_id, item.attempt]) })
    await page.evaluate(url => { history.pushState(null, '', url); dispatchEvent(new PopStateEvent('popstate')) }, '/admin/executions?' + params)
    await section.getByRole('button', { name: 'Load request and response originals' }).click()
    await expect(section.getByRole('button', { name: 'Download response original' })).toBeVisible()
  }
  await inspect('synthetic:large-response')
  await page.getByLabel('Presentation mode').selectOption('raw')
  await expect(section.getByRole('button', { name: 'Next response segment' })).toBeEnabled()
  const download = page.waitForEvent('download')
  await section.getByRole('button', { name: 'Download response original' }).click()
  const file = await download
  expect(await readFile((await file.path())!, 'utf8')).toBe(JSON.stringify({ synthetic: 'x'.repeat(131072), tail: 'original-tail' }).replaceAll(':', ': ').replaceAll(',', ', '))
  await inspect('synthetic:thinking-response')
  await page.getByLabel('Presentation mode').selectOption('raw')
  await expect(section.getByLabel('Response original segment')).toContainText('thinking')
  const response = await page.request.get(`${base}/api/v1/admin/llm-traces`, { headers: { Authorization: 'Bearer synthetic-user' } })
  expect(response.status()).toBe(404)
})

test('Admin discovers another user and keeps filters through originals, history and refresh', async ({ page }) => {
  await openBuiltFixture(page, `${base}/admin/executions`)
  await page.getByRole('button', { name: 'Sign in', exact: true }).click()
  await page.getByLabel('Email', { exact: true }).fill('admin@example.test')
  await page.getByRole('button', { name: 'Send code', exact: true }).click()
  await page.getByLabel('Email code').fill('123456')
  await page.getByRole('button', { name: 'Verify code', exact: true }).click()
  const section = page.getByRole('region', { name: 'LLM Execution Explorer' })
  await expect(section.getByRole('link', { name: "Other user's failed diagnostic attempt" }).first()).toBeVisible()
  await section.getByLabel('User ID').fill('synthetic-user')
  await section.getByRole('searchbox').fill('failed diagnostic')
  const card = section.locator('.need-card').first()
  await expect(card).toContainText('User ID: synthetic-user')
  await card.getByRole('link', { name: 'Choose journeys' }).click()
  await expect(section.getByRole('button', { name: 'Clear User ID' })).toBeEnabled()
  await section.getByRole('link', { name: /^Journey - / }).first().click()
  await section.getByRole('link', { name: /Unclassified call/ }).click()
  await section.getByRole('button', { name: 'Load request and response originals' }).click()
  await expect(section.getByRole('region', { name: 'Response original' })).toContainText('other-owner response')
  expect(new URL(page.url()).searchParams.get('user')).toBe('synthetic-user')
  expect(new URL(page.url()).searchParams.get('q')).toBe('failed diagnostic')
  await page.goBack()
  await expect(section.getByRole('region', { name: 'Response original' })).toHaveCount(0)
  await page.goForward()
  await expect(section.getByRole('button', { name: 'Load request and response originals' })).toBeVisible()
  const deep = page.url()
  await page.reload()
  await page.getByRole('button', { name: 'Sign in', exact: true }).click()
  await page.getByLabel('Email', { exact: true }).fill('admin@example.test')
  await page.getByRole('button', { name: 'Send code', exact: true }).click()
  await page.getByLabel('Email code').fill('123456')
  await page.getByRole('button', { name: 'Verify code', exact: true }).click()
  await expect(section.getByRole('button', { name: 'Load request and response originals' })).toBeVisible()
  expect(page.url()).toBe(deep)
  await section.getByRole('navigation', { name: 'Explorer breadcrumbs' }).getByRole('link', { name: 'Information needs', exact: true }).click()
  await section.getByLabel('User ID').fill('nobody-matches')
  await expect(section.getByText(/No matching execution events/)).toBeVisible()
  await section.getByLabel('User ID').fill('invalid@example.test')
  await expect(section.getByRole('alert')).toContainText('Invalid filter')
  await expect(section.getByRole('region', { name: 'Response original' })).toHaveCount(0)
})
