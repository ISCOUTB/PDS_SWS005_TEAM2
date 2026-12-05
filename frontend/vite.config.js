
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/auth': 'http://127.0.0.1:5000',
      '/products': 'http://127.0.0.1:5000',
      '/categories': 'http://127.0.0.1:5000',
      '/favorites': 'http://127.0.0.1:5000',
      '/pricing': 'http://127.0.0.1:5000',
    },
  },
})