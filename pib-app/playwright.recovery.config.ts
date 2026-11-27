import { defineConfig } from '@playwright/test'

const origin = process.env.PIB_BROWSER_FIXTURE_ORIGIN
if (!['https://localhost:18766', 'https://pib143-integration-runner:18766'].includes(origin || ''))
  throw new Error('Explicit isolated HTTPS PIB_BROWSER_FIXTURE_ORIGIN required')
if (!['quote-partial', 'isolation-partial'].includes(process.env.PIB_BROWSER_SCENARIO || ''))
  throw new Error('Explicit supported PIB_BROWSER_SCENARIO required')

export default defineConfig({
  testDir: './browser-tests',
  testMatch: 'quote-persisted-e2e.spec.ts',
  workers: 1,
  use: {
    baseURL: origin,
    ignoreHTTPSErrors: true,
    trace: 'off',
    screenshot: 'off',
    video: 'off'
  },
  reporter: 'list'
})
