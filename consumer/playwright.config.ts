import { defineConfig } from '@playwright/test'
export default defineConfig({
  testDir: './browser-tests',
  use: {
    baseURL: 'http://127.0.0.1:5174',
    channel: process.env.CI ? undefined : 'chrome',
    trace: 'off'
  },
  webServer: {
    command: 'npm run dev',
    url: 'http://127.0.0.1:5174',
    reuseExistingServer: false
  },
  reporter: 'list'
})
