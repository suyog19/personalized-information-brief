// Real browser/API/DB workflow with scripted transports. Only run against the isolated Academic Demo fixture.
import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { randomUUID } from 'node:crypto'
import { chromium, expect } from '@playwright/test'

function loopback(name) {
  const url = new URL(process.env[name])
  assert.equal(url.protocol, 'http:', name)
  assert.equal(url.hostname, '127.0.0.1', name)
  assert.equal(url.pathname, '/', name)
  assert.equal(url.username + url.password + url.search + url.hash, '', name)
  return url.origin
}

const backend = loopback('PIB_TEST_ACADEMIC_DEMO_URL')
const demo = loopback('DEMO_UI_URL')
const classic = loopback('PIB_TEST_DEMO_BROWSER_URL')
const container = process.env.PIB_TEST_DEMO_RESTART_CONTAINER
assert.match(container, /^pib-snapshot-test-[a-f0-9]{12}-pii-runtime-1$/)
const fixture = '/__academic_demo_fixture'
const knowledge = '/api/v1/knowledge'
const credentials = '/api/v1/admin/providers/openai/credential'
const identity = randomUUID()
const alice = `fixture-alice-${identity}@example.test`
const bob = `fixture-bob-${identity}@example.test`
const empty = "You haven't saved any personal knowledge yet."
const invitation = 'Make your experience more personal'
const prefs = 'I prefer short transit summaries.'
const corrected = 'I prefer detailed transit summaries.'
const bobPref = 'I prefer tables for train schedules.'
const revised = 'Focus on public transit from the airport.'
const ready = async () => {
  const result = await fetch(backend + fixture, { signal: AbortSignal.timeout(3000) })
  return result.ok && (await result.json()).fixture === true
}

// The runtime marker, container entrypoint and bound API port must all agree
// before this test writes anything, including the fake provider credential.
assert.ok(await ready(), 'Use the test-only Academic Demo server.')
const info = JSON.parse(execFileSync('docker', ['inspect', container], { encoding: 'utf8' }))[0]
assert.deepEqual(info.Config.Entrypoint, ['python', '-m', 'tests.academic_demo_fixture'])
assert.ok(info.Config.Env.includes('PIB_ACADEMIC_DEMO=1'))
assert.ok(info.NetworkSettings.Ports['8000/tcp'].some(
  binding => binding.HostIp === '127.0.0.1' && binding.HostPort === new URL(backend).port,
))

const browser = await chromium.launch()
const view = await browser.newPage()
const legacy = await browser.newPage()
const writes = []
view.on('request', request => {
  const path = new URL(request.url()).pathname
  if (request.method() !== 'GET' && path.startsWith('/api/')) writes.push(path)
})

async function api(path, token, { method = 'GET', body } = {}) {
  return fetch(backend + path, {
    method,
    headers: { Authorization: `Bearer ${token}`, ...(body ? { 'Content-Type': 'application/json' } : {}) },
    body: body ? JSON.stringify(body) : undefined,
    signal: AbortSignal.timeout(30_000),
  })
}

async function json(path, token, options) {
  const response = await api(path, token, options)
  assert.ok(response.ok, `${path} returned ${response.status}`)
  return response.json()
}

async function login(page, url, email, useClassic = false) {
  await page.goto(url)
  if (useClassic) await page.getByRole('button', { name: 'Sign in', exact: true }).click()
  await page.getByLabel('Email', { exact: true }).fill(email)
  const response = page.waitForResponse(res => new URL(res.url()).pathname === '/auth/local/login')
  await page.getByRole('button', { name: 'Sign in', exact: true }).click()
  const { accessToken } = await (await response).json()
  await expect(page.getByRole('button', { name: 'Sign out' })).toBeVisible()
  assert.equal((await json('/me', accessToken)).user.emailId, email)
  return accessToken
}

const signOut = page => page.getByRole('button', { name: 'Sign out' }).click()
const openKnowledge = () => view.getByRole('link', { name: 'My knowledge' }).click()
const learn = () => view.getByRole('switch', { name: 'Learn from conversations' })
const use = () => view.getByRole('switch', { name: 'Use my knowledge' })
const savedItem = text => view.locator('article').getByText(text, { exact: true })
const knowledgeView = token => json(knowledge, token)
const waitFor = (assertion, timeout = 60_000) => expect.poll(assertion, { timeout }).toBe(true)

async function add(statement) {
  await view.getByRole('button', { name: 'Add information' }).click()
  await view.getByLabel('What would you like PIB to know about you?').fill(statement)
  await view.getByRole('button', { name: 'Review information' }).click()
  await expect(savedItem(statement)).toBeVisible({ timeout: 60_000 })
}

async function openClassicKnowledge(email) {
  await login(legacy, classic, email, true)
  await legacy.getByRole('button', { name: 'What I know about you', exact: true }).click()
  await expect(legacy.getByRole('heading', { name: 'What I know about you' })).toBeVisible()
}

try {
  let aliceToken = await login(view, demo, alice)
  const setup = await json(credentials, aliceToken)
  await json(credentials, aliceToken, {
    method: 'PUT', body: { expected_revision: setup.revision, credential: 'academic-fixture-no-network' },
  })
  // Capabilities are read at sign-in.
  await signOut(view)
  aliceToken = await login(view, demo, alice)
  await expect(view.getByRole('heading', { name: invitation })).toBeVisible()
  await view.getByRole('button', { name: 'Enable personalization' }).click()
  await openKnowledge()
  await expect(learn()).toBeChecked()
  await expect(use()).toBeChecked()
  await use().click()
  await expect(use()).not.toBeChecked()
  await expect(learn()).toBeChecked()
  await learn().click()
  await expect(learn()).not.toBeChecked()
  await expect(use()).not.toBeChecked()
  await use().click()
  await expect(use()).toBeChecked()
  await expect(view.getByText(empty)).toBeVisible()
  await add(prefs)
  const first = (await knowledgeView(aliceToken)).narratives[0]
  assert.equal(first.prose, prefs)
  await view.getByRole('button', { name: 'Correct' }).click()
  await view.getByLabel('What should PIB understand instead?').fill(corrected)
  await view.getByRole('button', { name: 'Review correction' }).click()
  await expect(savedItem(corrected)).toBeVisible({ timeout: 60_000 })
  const updated = (await knowledgeView(aliceToken)).narratives[0]
  assert.equal(updated.id, first.id)
  assert.ok(updated.version > first.version)
  assert.equal(updated.prose, corrected)

  await openClassicKnowledge(alice)
  await expect(legacy.getByText(corrected, { exact: true })).toBeVisible()
  const classicLearn = legacy.getByLabel('Learn from eligible conversations')
  await expect(classicLearn).not.toBeChecked()
  await expect(legacy.getByLabel('Use knowledge to personalize conversations')).toBeChecked()
  await classicLearn.click()
  await waitFor(async () => {
    const response = await api(knowledge, aliceToken)
    if (response.status === 409) return false // A concurrent consent write advanced the read fence.
    assert.equal(response.status, 200)
    return (await response.json()).controls.learning_enabled
  })
  await view.getByRole('button', { name: 'Refresh knowledge' }).click()
  await expect(learn()).toBeChecked()
  await expect(use()).toBeChecked()
  await signOut(legacy)
  console.log('PASS: consent, independent controls, knowledge add/correct and refresh across both UIs.')

  await view.getByRole('link', { name: 'My requests' }).click()
  await expect(view.getByRole('heading', { name: invitation })).toHaveCount(0)
  await view.getByLabel('Your question or information need').fill('Compare public transit options.')
  await view.getByRole('button', { name: 'Continue' }).click()
  await view.getByRole('tab', { name: 'Request & settings' }).click({ timeout: 60_000 })
  const tracking = new URL(view.url()).pathname.replace('/r/', '/api/v1/tracking/')
  const before = await api(tracking, aliceToken)
  assert.equal(before.status, 200)
  await view.getByRole('button', { name: 'Edit intent' }).click()
  await view.getByLabel(/Describe the change/).fill(revised)
  await view.getByRole('button', { name: 'Save changes' }).click()
  await expect(view.getByText('Intent updated.')).toBeVisible({ timeout: 60_000 })
  const after = await api(tracking, aliceToken)
  assert.equal(after.status, 200)
  assert.notEqual(after.headers.get('etag'), before.headers.get('etag'))
  assert.match(JSON.stringify(await after.json()), /public transit from the airport/i)
  assert.equal((await json(`${tracking}/research`, aliceToken)).run, null)
  assert.ok(!writes.some(path => path.endsWith('/research')))
  console.log('PASS: saved intent edited through the versioned API without a Research start.')

  await signOut(view)
  await waitFor(async () => (await api(knowledge, aliceToken)).status === 401)
  let bobToken = await login(view, demo, bob)
  await expect(view.getByRole('heading', { name: invitation })).toBeVisible()
  await view.getByRole('button', { name: 'Not now' }).click()
  await openKnowledge()
  await expect(view.getByText(empty)).toBeVisible()
  await expect(savedItem(corrected)).toHaveCount(0)
  await expect(learn()).not.toBeChecked()
  await expect(use()).not.toBeChecked()
  assert.equal((await api(tracking, bobToken)).status, 404)
  await add(bobPref)
  await signOut(view)

  execFileSync('docker', ['restart', container], { stdio: 'ignore' })
  await waitFor(() => ready().catch(() => false))
  aliceToken = await login(view, demo, alice)
  await expect(view.getByRole('heading', { name: invitation })).toHaveCount(0)
  await openKnowledge()
  await expect(savedItem(corrected)).toBeVisible()
  await expect(savedItem(bobPref)).toHaveCount(0)
  await expect(learn()).toBeChecked()
  await expect(use()).toBeChecked()
  assert.match(JSON.stringify(await json(tracking, aliceToken)), /public transit from the airport/i)
  await view.getByRole('button', { name: 'Delete', exact: true }).click()
  await view.getByRole('button', { name: 'Confirm deletion' }).click()
  await expect(view.getByText(empty)).toBeVisible()
  await expect(view.getByText(/Removed from active knowledge/)).toBeVisible()
  assert.deepEqual((await knowledgeView(aliceToken)).narratives, [])
  await signOut(view)

  bobToken = await login(view, demo, bob)
  await expect(view.getByRole('heading', { name: invitation })).toHaveCount(0)
  await openKnowledge()
  await expect(savedItem(bobPref)).toBeVisible()
  await expect(learn()).not.toBeChecked()
  await expect(use()).not.toBeChecked()
  await use().click()
  await expect(use()).toBeChecked()
  await view.getByRole('button', { name: 'Clear all knowledge' }).click()
  await view.getByRole('button', { name: 'Confirm clear all' }).click()
  await expect(view.getByText(empty)).toBeVisible()
  const cleared = await knowledgeView(bobToken)
  assert.deepEqual(cleared.narratives, [])
  assert.equal(cleared.controls.personalization_enabled, true)
  assert.equal(cleared.controls.learning_enabled, false)
  await openClassicKnowledge(bob)
  await expect(legacy.getByText('There is no active knowledge about you yet.')).toBeVisible()
  await expect(legacy.getByLabel('Use knowledge to personalize conversations')).toBeChecked()
  await signOut(legacy)
  await signOut(view)
  console.log('PASS: two owners, consent, independent controls, add/correct/delete/clear, intent edit, restart, classic UI parity and no Research start (scripted providers).')
} finally {
  await browser.close()
}
