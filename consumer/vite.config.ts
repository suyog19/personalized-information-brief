import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'
export default defineConfig(({ mode }) => {
  const env = { ...loadEnv(mode, process.cwd(), ''), ...process.env }
  const auth = env.PIB_AUTH_TARGET || 'https://api-dev.suyogjoshi.com'
  return {
    plugins: [
      react(),
      {
        name: 'consumer-source-boundary',
        generateBundle() {
          for (const id of this.getModuleIds()) {
            if (id.replaceAll('\\', '/').includes('/web/src/'))
              this.error('Consumer imported legacy/admin frontend source')
          }
        }
      }
    ],
    server: {
      host: '127.0.0.1',
      port: 5174,
      strictPort: true,
      proxy: {
        '/auth': { target: auth, changeOrigin: true },
        '/me': { target: auth, changeOrigin: true },
        '/api': { target: env.PIB_API_TARGET || 'http://127.0.0.1:8123' }
      }
    }
  }
})
