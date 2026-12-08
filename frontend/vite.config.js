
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
      '/cart': 'http://127.0.0.1:5000',
      '/orders': 'http://127.0.0.1:5000',
    },
  },
  test: {
    environment: "jsdom",
    setupFiles: "./src/test/setup.js",
    // las pruebas no dependen de un .env local: las rutas siempre son relativas
    env: { VITE_API_URL: "" },
    coverage: {
      include: ["src/**/*.{js,jsx}"],
      exclude: ["src/test/**", "src/**/*.test.{js,jsx}", "src/main.jsx"],
    },
  },
})