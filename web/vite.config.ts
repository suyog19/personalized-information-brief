import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')
  return {
    plugins: [react()],
    server: {
      port: 5173, strictPort: true,
      proxy: {
        '/auth': { target: 'https://api-dev.suyogjoshi.com', changeOrigin: true },
        '/me': { target: 'https://api-dev.suyogjoshi.com', changeOrigin: true },
        '/api': { target: env.PIB_API_TARGET || 'http://127.0.0.1:8123' },
      },
    },
  }
})
