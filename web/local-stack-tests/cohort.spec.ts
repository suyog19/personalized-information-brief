import { test, expect } from '@playwright/test'
import { readFileSync } from 'node:fs'

// Deliberately no email/OTP/login fixture. The browser landing page and its
// same-origin API are tested with explicit TEST-only principals.
test.afterEach(async ({}, info) => {
  for (const error of info.errors) {
    for (const key of Reflect.ownKeys(error)) Reflect.deleteProperty(error, key)
    error.message = 'TEST failure; diagnostic payload deliberately omitted'
  }
})

for (const id of ['PER-TECH-01', 'PER-CRICKET-01']) {
  test(`cohort landing and persisted owner API ${id}`, async ({ page, request }) => {
    const data = JSON.parse(readFileSync(process.env.PII_TEST_COHORT_SNAPSHOT!, 'utf8'))
    const last = data.users[id].steps.at(-1)
    const identity = await request.get('/__test/identity')
    expect((await identity.json()).project).toBe(process.env.PII_TEST_PROJECT)
    await page.goto('/')
    await expect(page.getByRole('button', { name: 'Sign in', exact: true })).toBeVisible()
    const results = await page.evaluate(async ({ id, tracking }) => {
      const headers = { Authorization: `Bearer ${id.toLowerCase()}` }
      const knowledge = await fetch('/api/v1/knowledge', { headers })
      const intent = await fetch(`/api/v1/tracking/${tracking}`, { headers })
      const foreign = await fetch(`/api/v1/tracking/${tracking}`, {
        headers: { Authorization: `Bearer ${id === 'PER-TECH-01' ? 'per-cricket-01' : 'per-tech-01'}` },
      })
      return { knowledge: await knowledge.json(), intent: await intent.json(), foreign: foreign.status }
    }, { id, tracking: last.tracking_id })
    expect(results.knowledge).toEqual(last.knowledge)
    expect(results.intent).toEqual(last.tracking)
    expect(results.foreign).toBe(404)
  })
}
