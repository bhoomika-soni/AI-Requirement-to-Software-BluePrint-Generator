import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { fileURLToPath, URL } from 'node:url';

export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },
  server: {
    host: '0.0.0.0',
    port: 5173,
    // API requests are forwarded to FastAPI, so the browser sees one origin and
    // the login cookies work without extra configuration.
    proxy: Object.fromEntries(
      ['/auth', '/projects', '/blueprints', '/compile', '/export', '/health'].map((prefix) => [
        prefix,
        { target: 'http://127.0.0.1:8000', changeOrigin: true },
      ]),
    ),
  },
});
