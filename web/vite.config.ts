import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig(({ mode }) => {
  const env = { ...loadEnv(mode, process.cwd(), ''), ...process.env }
  return {
    plugins: [react()],
    server: {
      port: 5173, strictPort: true,
      watch: env.PIB_DOCKER_WEB === '1' ? { usePolling: true, interval: 500 } : undefined,
      proxy: {
        '/auth': { target: env.PIB_AUTH_TARGET || 'https://api-dev.suyogjoshi.com', changeOrigin: env.VITE_PIB_LOCAL_AUTH !== '1' },
        '/me': { target: env.PIB_AUTH_TARGET || 'https://api-dev.suyogjoshi.com', changeOrigin: env.VITE_PIB_LOCAL_AUTH !== '1' },
        '/api': { target: env.PIB_API_TARGET || 'http://127.0.0.1:8123' },
      },
    },
  }
})
