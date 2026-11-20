import { defineConfig } from '@playwright/test'

// Browser checks use a dedicated port and a fully mocked API (synthetic, test-only data).
// They never contact a real PIB backend, never log in for real and cannot incur provider cost.
export default defineConfig({
  testDir: './browser-tests', timeout: 45_000, retries: 0, workers: 1,
  use: { baseURL: 'http://127.0.0.1:15233', trace: 'off' },
  webServer: { command: 'npx vite --host 127.0.0.1 --port 15233 --strictPort', url: 'http://127.0.0.1:15233', reuseExistingServer: false, timeout: 60_000 },
})
