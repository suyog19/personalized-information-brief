import { defineConfig } from '@playwright/test'

// Explicit TEST config; never starts Vite or reuses a DEV server.
const url = new URL(process.env.PII_TEST_URL || 'http://invalid.invalid')
if (url.hostname !== '127.0.0.1' || url.protocol !== 'http:' ||
    Number(url.port) < 20000 || Number(url.port) > 59999 ||
    !process.env.PII_TEST_PROJECT?.startsWith('pii-test-')) {
  throw new Error('Owned local TEST URL and project are required')
}

export default defineConfig({
  testDir: './local-stack-tests',
  workers: 1,
  retries: 0,
  preserveOutput: 'never',
  timeout: 90000,
  use: { baseURL: url.origin,
    channel: process.env.PII_TEST_BROWSER === 'chromium' ? undefined : 'chrome',
    trace: 'off', screenshot: 'off', video: 'off' },
})
