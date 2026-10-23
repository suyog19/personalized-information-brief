import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig(({ mode }) => {
  const env = { ...loadEnv(mode, process.cwd(), ''), ...process.env }
  const localAuth = env.VITE_PIB_LOCAL_AUTH === '1'
  const apiTarget = env.PIB_API_TARGET || 'http://127.0.0.1:8123'
  // Synthetic sessions must never follow a stale Platform auth target.
  const authTarget = localAuth ? apiTarget : (env.PIB_AUTH_TARGET || 'https://api-dev.suyogjoshi.com')
  return {
    plugins: [react()],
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
