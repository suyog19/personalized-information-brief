// Real browser, built UI, localhost API. No route interception or canned responses.
import { createRequire } from 'node:module'
import { readFileSync, writeFileSync } from 'node:fs'
import { resolve } from 'node:path'
const require = createRequire(resolve('pib-app/package.json'))
const { chromium, expect } = require('@playwright/test')
const [port, output] = process.argv.slice(2)
const sample = JSON.parse(readFileSync('evals/user-understanding/phase8/scenarios.json', 'utf8'))
const base = `http://127.0.0.1:${port}`
const browser = await chromium.launch({ channel: 'chrome', headless: true })
const page = await browser.newPage({ viewport: { width: 1280, height: 900 } })
const evidence = { surface: base, route_interception: false, checks: {}, snapshots: {} }
let token
const save = () => writeFileSync(resolve(output, 'browser.json'), JSON.stringify(evidence, null, 2) + '\n')
const snapshot = async name => {
  evidence.snapshots[name] = await view()
  await page.screenshot({ path: resolve(output, `${name}.png`), fullPage: true })
  save()
}
async function api(path, body, readAttempt = 0) {
  const response = body === undefined
    ? await page.request.get(base + path, { headers: { Authorization: `Bearer ${token}` } })
    : await page.request.post(base + path, { headers: { Authorization: `Bearer ${token}` }, data: body })
  if (response.status() === 409 && body === undefined && readAttempt < 3) {
    evidence.checks.read_conflicts_observed = (evidence.checks.read_conflicts_observed || 0) + 1
    await new Promise(resolve => setTimeout(resolve, 150))
    return api(path, body, readAttempt + 1)
  }
  if (!response.ok()) throw new Error(`${path}: HTTP ${response.status()}`)
  return response.json()
}
const view = () => api('/api/v1/knowledge')
try {
  await page.goto(base)
  await page.getByRole('button', { name: 'Sign in', exact: true }).click()
  await page.getByLabel('Email', { exact: true }).fill('phase8@example.invalid')
  await page.getByRole('button', { name: 'Send code', exact: true }).click()
  await page.getByLabel('Email code', { exact: true }).fill('888888')
  const verified = page.waitForResponse(r => r.url().endsWith('/auth/otp/verify'))
  await page.getByRole('button', { name: 'Verify code', exact: true }).click()
  token = (await (await verified).json()).accessToken
  await page.getByRole('button', { name: 'What I know about you', exact: true }).click()
  await page.getByLabel('Learn from eligible conversations', { exact: true }).click()
  await expect.poll(async () => (await view()).controls.learning_enabled).toBe(true)
  await page.getByLabel('Use knowledge to personalize conversations', { exact: true }).click()
  await expect.poll(async () => (await view()).controls.personalization_enabled).toBe(true)
  await snapshot('controls-on')
  await page.getByRole('link', { name: /Things I follow/ }).first().click()
  await page.getByLabel('Tell me what you’re interested in', { exact: true }).fill(sample.journey.message)
  await page.getByLabel('Learn useful personal context from this conversation', { exact: true }).click()
  await page.getByRole('button', { name: 'Continue', exact: true }).click()
  evidence.initial_task = page.url().split('/').at(-1)
  await expect(page.getByRole('heading', { name: 'Saved.', exact: true })).toBeVisible({ timeout: 150000 })
  evidence.initial_task = page.url().split('/').at(-1)
  await expect.poll(async () => (await view()).narratives.length, { timeout: 150000 }).toBeGreaterThan(0)
  evidence.checks.consented_background_learning = true
  await page.getByRole('button', { name: 'What I know about you', exact: true }).click()
  await snapshot('learned')
  evidence.reflection = await api('/acceptance/reflection', {})
  if (evidence.reflection.status.status !== 'COMPLETED') throw new Error('Reflection did not complete')
  await page.getByRole('button', { name: 'Refresh knowledge', exact: true }).click()
  await snapshot('reflected')
  await page.getByRole('button', { name: 'Correct', exact: true }).first().click()
  await page.getByLabel('What should I understand instead?', { exact: true }).fill(sample.journey.correction)
  await page.getByRole('button', { name: 'Review correction', exact: true }).click()
  await expect.poll(async () => JSON.stringify((await view()).narratives), { timeout: 150000 }).toMatch(/step.by.step/i)
  await expect(page.getByRole('button', { name: 'Correct', exact: true }).first()).toBeEnabled({ timeout: 150000 })
  await snapshot('corrected')
  evidence.checks.correction_review_completed = true
  await page.getByRole('link', { name: /Things I follow/ }).first().click()
  await page.getByLabel('Tell me what you’re interested in', { exact: true }).fill(sample.journey.personalized_task)
  await page.getByRole('button', { name: 'Continue', exact: true }).click()
  await expect.poll(async () => {
    const id = page.url().split('/').at(-1)
    if (!id?.startsWith('trk_')) return 'working'
    const current = await api(`/api/v1/tracking/${id}`)
    evidence.personalized_initial_view = current
    return current.state
  }, { timeout: 150000 }).not.toBe('working')
  if (evidence.personalized_initial_view.state === 'needs_input') {
    // An explicit answer supplies authority; knowledge itself cannot impersonate it.
    evidence.personalized_confirmation = 'My home is Indore. Find public birdwatching walks near it in November 2026, once.'
    await page.getByLabel(/Your answer|Or answer in your own words/).fill(evidence.personalized_confirmation)
    await page.getByRole('button', { name: 'Continue', exact: true }).click()
  }
  await expect(page.getByRole('heading', { name: 'Saved.', exact: true })).toBeVisible({ timeout: 150000 })
  evidence.personalized_task = page.url().split('/').at(-1)
  evidence.personalized_view = await api(`/api/v1/tracking/${evidence.personalized_task}`)
  await snapshot('personalized')
  evidence.checks.personalized_saved = true
  await page.getByRole('button', { name: 'What I know about you', exact: true }).click()
  await page.getByLabel('Use knowledge to personalize conversations', { exact: true }).click()
  await expect.poll(async () => (await view()).controls.personalization_enabled).toBe(false)
  await snapshot('use-off')
  await page.getByLabel('Learn from eligible conversations', { exact: true }).click()
  await expect.poll(async () => (await view()).controls.learning_enabled).toBe(false)
  await page.getByLabel('Use knowledge to personalize conversations', { exact: true }).click()
  await expect.poll(async () => (await view()).controls.personalization_enabled).toBe(true)
  await snapshot('learning-off')
  evidence.checks.independent_opt_outs_preserve_knowledge = true
  const before = (await view()).narratives.length
  await page.getByRole('button', { name: 'Delete', exact: true }).first().click()
  await page.getByRole('button', { name: 'Confirm deletion', exact: true }).click()
  await expect.poll(async () => (await view()).narratives.length).toBe(before - 1)
  await snapshot('deleted-one')
  if ((await view()).narratives.length) {
    await page.getByRole('button', { name: 'Clear all knowledge', exact: true }).click()
    await page.getByRole('button', { name: 'Confirm deletion', exact: true }).click()
  } else {
    // Clear remains a valid owner API command even if the model used one narrative.
    const current = await view()
    await api('/api/v1/knowledge/clear', { expected_generation: current.generation, idempotency_key: 'phase8-clear' })
    evidence.clear_via = 'API: list already empty after individual deletion'
  }
  await expect.poll(async () => (await view()).narratives.length).toBe(0)
  await snapshot('cleared')
  evidence.checks.delete_and_clear = true
  evidence.status = 'COMPLETED'
} catch (error) {
  evidence.status = 'FAILED'
  evidence.failure = String(error)
  await page.screenshot({ path: resolve(output, 'failure.png'), fullPage: true })
  process.exitCode = 1
} finally {
  save()
  await browser.close()
}
