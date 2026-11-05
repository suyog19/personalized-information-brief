import { defineConfig } from '@playwright/test'
const port = Number(process.env.PIB_CONSUMER_TEST_PORT || 5174)
export default defineConfig({
  testDir: './browser-tests',
  use: {
    baseURL: `http://127.0.0.1:${port}`,
    channel: process.env.CI ? undefined : 'chrome',
    trace: 'off'
  },
  webServer: {
    command: `npm run dev -- --port ${port}`,
    url: `http://127.0.0.1:${port}`,
    reuseExistingServer: false
  },
  reporter: 'list'
})
