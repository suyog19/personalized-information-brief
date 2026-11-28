import { defineConfig } from '@playwright/test'

// Browser checks use dedicated ports and synthetic data. Boundary tests opt in to isolated
// test APIs with scripted providers and synthetic identities.
export default defineConfig({
  testDir: './browser-tests', timeout: 45_000, retries: 0, workers: 1,
  use: { trace: 'off' },
  projects: [
    { name: 'local', testIgnore: ['**/admin-explorer.spec.ts','**/consent-local.spec.ts','**/intent-recovery.spec.ts','**/quote-persisted-e2e.spec.ts','**/research-local.spec.ts','**/provider-admin.spec.ts'], use: { baseURL: 'http://127.0.0.1:15233/' } },
    { name: 'platform', testMatch: ['**/admin-explorer.spec.ts','**/consent-local.spec.ts','**/research-local.spec.ts','**/provider-admin.spec.ts'], use: { baseURL: 'http://127.0.0.1:15235/' } },
    { name: 'browser-bridge', testMatch: '**/intent-recovery.spec.ts', use: { baseURL: 'http://127.0.0.1:15236/' } },
    { name: 'cloud-base', testMatch: '**/account.spec.ts', use: { baseURL: 'http://127.0.0.1:15234/demo/' } },
  ],
  webServer: [
    { command: 'node node_modules/vite/bin/vite.js --mode browser --host 127.0.0.1 --port 15236 --strictPort',
      url: 'http://127.0.0.1:15236', reuseExistingServer: false, timeout: 60000 },
    { command: 'node node_modules/vite/bin/vite.js --mode platform-test --host 127.0.0.1 --port 15235 --strictPort',
      env: { VITE_PIB_LOCAL_AUTH: '0' }, url: 'http://127.0.0.1:15235', reuseExistingServer: false, timeout: 60000 },
    { command: 'node node_modules/vite/bin/vite.js --mode browser-test --host 127.0.0.1 --port 15233 --strictPort', url: 'http://127.0.0.1:15233', reuseExistingServer: false, timeout: 60_000 },
    {
      command: 'node node_modules/vite/bin/vite.js build --mode browser-test --base=/demo/ --outDir node_modules/.cache/pib-browser-cloud && node node_modules/vite/bin/vite.js preview --mode browser-test --base=/demo/ --outDir node_modules/.cache/pib-browser-cloud --host 127.0.0.1 --port 15234 --strictPort',
      env: { VITE_PIB_ACADEMIC_CLOUD: '1' },
      url: 'http://127.0.0.1:15234/demo/', reuseExistingServer: false, timeout: 60_000,
    },
  ],
})
