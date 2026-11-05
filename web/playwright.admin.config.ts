import { defineConfig } from '@playwright/test'
process.env.PIB_ADMIN_EVIDENCE_DIR = './test-results/admin-independent'
process.env.PIB_TEST_WEB_ARTIFACT = 'admin'
export default defineConfig({
  testDir: './browser-tests',
  testMatch: [
    'admin-explorer.spec.ts',
    'provider-admin.spec.ts',
    'provider-credentials.spec.ts',
    'admin-capabilities.spec.ts',
    'execution-trace.spec.ts'
  ],
  use: {
    baseURL: 'http://127.0.0.1:5175',
    channel: process.env.CI ? undefined : 'chrome',
    trace: 'off'
  },
  webServer: {
    command: 'npm run dev:admin -- --port 5175',
    url: 'http://127.0.0.1:5175',
    reuseExistingServer: false
  },
  reporter: 'list'
})
