import { defineConfig } from 'vite'

export default defineConfig({
  server: {
    proxy: {
      '/solr': {
        target: 'http://localhost:8984',
        changeOrigin: true,
      }
    }
  }
})
