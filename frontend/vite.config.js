import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        configure(proxy) {
          proxy.on('error', (error, _request, response) => {
            if (!response || response.headersSent || response.destroyed) return
            response.writeHead(502, { 'Content-Type': 'application/json' })
            response.end(JSON.stringify({ error: `Backend unavailable: ${error.message}` }))
          })
        },
      },
    },
  },
})
