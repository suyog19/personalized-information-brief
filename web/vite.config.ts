import { defineConfig, loadEnv } from 'vite'
import type { Plugin } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig(({ mode }) => {
  const env = { ...loadEnv(mode, process.cwd(), ''), ...process.env }
  const localAuth = env.VITE_PIB_LOCAL_AUTH === '1'
  const apiTarget = env.PIB_API_TARGET || 'http://127.0.0.1:8123'
  // Synthetic sessions must never follow a stale Platform auth target.
  const authTarget = localAuth ? apiTarget : (env.PIB_AUTH_TARGET || 'https://api-dev.suyogjoshi.com')
  return {
    plugins: [react(), ...(mode === 'admin' ? [{
      name: 'independent-admin-entry',
      transformIndexHtml: { order: 'pre' as const, handler: (html: string) => html.replace('/src/main.tsx', '/src/admin-main.tsx').replace('<title>Things I follow</title>', '<title>PIB Administration</title>') },
      generateBundle() {
        for (const id of this.getModuleIds()) {
          const path = id.replaceAll('\\', '/')
          if (path.includes('/consumer/src/') || /\/src\/(App|Consent|Knowledge|Monitoring|ResearchResult|ResearchWorkbench|BriefInbox)\.tsx$/.test(path)) this.error('Admin imported a consumer screen')
        }
      }
    } satisfies Plugin] : [])],
    build: { outDir: mode === 'admin' ? 'dist-admin' : 'dist' },
    server: {
      port: 5173, strictPort: true,
      watch: env.PIB_DOCKER_WEB === '1' ? { usePolling: true, interval: 500 } : undefined,
      proxy: {
        '/auth': { target: authTarget, changeOrigin: !localAuth },
        '/me': { target: authTarget, changeOrigin: !localAuth },
        '/api': { target: env.PIB_API_TARGET || 'http://127.0.0.1:8123' },
      },
    },
  }
})
