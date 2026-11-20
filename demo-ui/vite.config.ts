/// <reference types="vitest/config" />
import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'

// Standalone UI: own port, own build output, own proxy. The API target must be a loopback
// address; anything else is refused so this UI cannot be pointed at a shared host by accident.
export default defineConfig(({ mode }) => {
  const env = { ...loadEnv(mode, process.cwd(), ''), ...process.env }
  const target = env.DEMO_UI_API_TARGET || 'http://127.0.0.1:8124'
  const host = new URL(target).hostname
  if (!['127.0.0.1', 'localhost', '::1', '[::1]'].includes(host)) throw new Error('DEMO_UI_API_TARGET must be a loopback address')
  return {
    plugins: [react()],
    build: { outDir: 'dist', sourcemap: false },
    server: {
      host: '127.0.0.1', port: 15231, strictPort: true,
      // Same shape as the classic UI's local-auth proxy: the browser's Host and Origin are forwarded
      // untouched (no changeOrigin, no header rewriting), so the backend's own same-origin check on
      // /auth/* and /me stays authoritative: same-origin passes, a foreign Origin is rejected by it.
      // Browser fixtures fully mock the API, including when navigation discards an in-memory session.
      proxy: mode === 'browser-test' ? undefined : {
        '/auth': { target },
        '/me': { target },
        '/api': { target },
      },
    },
    // Unit tests live under src/; browser-tests/ belongs to Playwright and must not be collected by Vitest.
    test: { environment: 'jsdom', globals: true, setupFiles: ['./src/test/setup.ts'], css: false, include: ['src/**/*.test.{ts,tsx}'] },
  }
})
