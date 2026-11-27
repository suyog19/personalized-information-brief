/// <reference types="vitest/config" />
import { defineConfig, loadEnv } from 'vite'
import type { ProxyOptions } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig(({ command, mode }) => {
  const env = { ...loadEnv(mode, process.cwd(), ''), ...process.env }
  const browserSession = mode === 'browser'
  const academicDemo = mode === 'academic' || mode === 'browser-test' ||
    env.VITE_PIB_ACADEMIC_DEMO === '1' ||
    (command === 'serve' && !browserSession && env.VITE_PIB_LOCAL_AUTH === undefined)
  const localAuth = academicDemo || mode === 'synthetic' || env.VITE_PIB_LOCAL_AUTH === '1'
  const apiTarget = env.PIB_API_TARGET || 'http://127.0.0.1:8124'
  const authTarget = localAuth ? apiTarget : env.PIB_AUTH_TARGET || 'https://api-dev.suyogjoshi.com'
  if (localAuth && !env.PIB_DOCKER_WEB && !['127.0.0.1', 'localhost', '[::1]'].includes(new URL(apiTarget).hostname)) {
    throw new Error('Local sign-in requires a loopback PIB_API_TARGET')
  }

  const proxy: Record<string, ProxyOptions> = browserSession ? { '/browser': { target: apiTarget } } : {
    '/auth': { target: authTarget, changeOrigin: !localAuth },
    '/me': { target: authTarget, changeOrigin: !localAuth },
    '/api': { target: apiTarget },
  }

  return {
    plugins: [react()],
    define: {
      'import.meta.env.VITE_PIB_BROWSER_SESSION': JSON.stringify(browserSession ? '1' : '0'),
      'import.meta.env.VITE_PIB_ACADEMIC_DEMO': JSON.stringify(academicDemo ? '1' : '0'),
      'import.meta.env.VITE_PIB_LOCAL_AUTH': JSON.stringify(localAuth ? '1' : '0'),
    },
    build: { outDir: browserSession ? 'dist-browser' : 'dist', sourcemap: false },
    server: {
      host: '127.0.0.1',
      port: 5173,
      strictPort: true,
      watch: env.PIB_DOCKER_WEB === '1' ? { usePolling: true, interval: 500 } : undefined,
      // Local auth preserves both Host and Origin for the backend's own same-origin check.
      proxy: ['browser-test', 'platform-test'].includes(mode) ? undefined : proxy,
    },
    test: { environment: 'jsdom', globals: true, maxWorkers: 4, setupFiles: ['./src/test/setup.ts'], css: false,
      include: ['src/**/*.test.{ts,tsx}'] },
  }
})
