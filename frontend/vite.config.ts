import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

/**
 * В production сборка кладётся в статику Flask и раздаётся по /static/app/.
 * В dev-режиме Vite работает на своём порту и проксирует API и картинки на Flask.
 */
export default defineConfig(({ command }) => ({
  base: command === 'build' ? '/static/app/' : '/',
  plugins: [vue()],
  server: {
    port: 5173,
    proxy: {
      '/api': 'http://localhost:8000',
      '/static': 'http://localhost:8000'
    }
  },
  build: {
    outDir: '../src/support_ai/web/static/app',
    emptyOutDir: true
  }
}))
