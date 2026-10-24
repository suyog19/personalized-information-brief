import { defineConfig } from '@playwright/test'

// Disposable Python fixtures serve the built app, without reusing an owner's Vite server.
export default defineConfig({
  testDir: './browser-tests',
  use: { channel: 'chrome', trace: 'off' },
  reporter: 'list',
  workers: 1,
})
