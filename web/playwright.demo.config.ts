import { defineConfig } from '@playwright/test'

// Explicit existing isolated fixture stack; never starts or targets public DEV.
export default defineConfig({
  testDir: './browser-tests-demo',
  use: { baseURL: process.env.PIB_TEST_DEMO_BROWSER_URL || 'http://127.0.0.1:5174', channel: 'chrome', trace: 'off' },
  reporter: 'list',
  workers: 1,
})
