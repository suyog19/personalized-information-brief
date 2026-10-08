import { test, expect } from '@playwright/test'

test('unavailable personalization stays visible and retry recovers before consent is offered', async ({ page }) => {
  let ready = false
  let reads = 0
  await page.route('**/auth/**', route => route.fulfill({ json: { accessToken: 'owner' } }))
  await page.route('**/me', route => route.fulfill({ json: { user: { status: 'ACTIVE', roles: ['USER'] } } }))
  await page.route('**/api/v1/tracking', route => route.fulfill({ json: { items: [] } }))
  await page.route('**/api/v1/knowledge', route => {
    reads++
    return route.fulfill(ready ? { json: { status: 'EMPTY', generation: 0, controls: {
      learning_enabled: false, personalization_enabled: false, revision: 0,
    }, narratives: [] } } : { status: 503, json: { error: { code: 'UNAVAILABLE' } } })
  })
  await page.goto('/')
  await page.getByRole('button', { name: 'Sign in', exact: true }).click()
  await page.getByLabel('Email', { exact: true }).fill('test@example.com')
  await page.getByRole('button', { name: 'Send code' }).click()
  await page.getByLabel('Email code').fill('123456')
  await page.getByRole('button', { name: 'Verify code' }).click()
  await expect(page.getByRole('heading', { name: 'Personalization unavailable' })).toBeVisible()
  await expect(page.getByRole('button', { name: 'Enable personalization' })).toHaveCount(0)
  await expect(page.getByLabel(/Tell me what/)).toBeEnabled()
  const initialReads = reads // React StrictMode may issue an aborted mount read.
  await page.getByRole('button', { name: 'Retry personalization' }).click()
  await expect(page.getByRole('heading', { name: 'Personalization unavailable' })).toBeVisible()
  expect(reads).toBe(initialReads + 1)
  ready = true
  await page.getByRole('button', { name: 'Retry personalization' }).click()
  await expect(page.getByRole('button', { name: 'Enable personalization' })).toBeVisible()
  expect(reads).toBe(initialReads + 2)
})

for (const accept of [true, false]) test(`one-time consent ${accept ? 'accept' : 'decline'} survives login and refresh`, async ({ page }) => {
  let generation = 0
  let controls = { learning_enabled: false, personalization_enabled: false, revision: 0 }
  const tasks: unknown[] = []
  await page.route('**/auth/**', route => route.fulfill({ json: { accessToken: 'owner', user: { emailId: 'test@example.com' } } }))
  await page.route('**/me', route => route.fulfill({ json: { user: { status: 'ACTIVE', roles: ['USER'] } } }))
  await page.route('**/api/v1/tracking**', route => {
    if (route.request().method() === 'POST') tasks.push(route.request().postDataJSON())
    return route.fulfill({ json: { items: [] } })
  })
  await page.route('**/api/v1/knowledge**', route => {
    if (route.request().method() === 'POST') {
      const body = route.request().postDataJSON()
      expect(body.expected_generation).toBe(generation)
      expect(body.idempotency_key).toBeTruthy()
      generation++
      controls = { learning_enabled: body.learning_enabled, personalization_enabled: body.personalization_enabled, revision: controls.revision + 1 }
    }
    return route.fulfill({ json: { status: 'EMPTY', generation, controls, narratives: [] } })
  })
  async function login() {
    await page.getByRole('button', { name: 'Sign in', exact: true }).click()
    await page.getByLabel('Email', { exact: true }).fill('test@example.com')
    await page.getByRole('button', { name: 'Send code' }).click()
    await page.getByLabel('Email code').fill('123456')
    await page.getByRole('button', { name: 'Verify code' }).click()
    await expect(page.getByRole('heading', { name: 'What would you like to follow?' })).toBeVisible()
  }
  await page.goto('/')
  await login()
  await expect(page.getByRole('checkbox')).toHaveCount(0)
  await page.getByRole('button', { name: accept ? 'Enable personalization' : 'Not now' }).click()
  await expect(page.getByRole('button', { name: 'Not now' })).toHaveCount(0)
  expect(controls.learning_enabled).toBe(accept)
  expect(controls.personalization_enabled).toBe(accept)
  await page.reload()
  await login()
  await expect(page.getByRole('button', { name: 'Enable personalization' })).toHaveCount(0)
  await page.getByRole('button', { name: 'What I know about you' }).click()
  await expect(page.getByRole('checkbox', { name: 'Learn from eligible conversations' })).toBeChecked({ checked: accept })
  await page.getByRole('checkbox', { name: 'Learn from eligible conversations' }).click()
  await expect(page.getByRole('checkbox', { name: 'Use knowledge to personalize conversations' })).toBeChecked({ checked: accept })
  await page.getByRole('button', { name: 'Sign out' }).click()
  await login()
  await page.getByLabel(/Tell me what/).fill('Follow theatre')
  await page.getByRole('button', { name: 'Continue', exact: true }).click()
  expect(tasks).toEqual([{ message: 'Follow theatre' }])
})
