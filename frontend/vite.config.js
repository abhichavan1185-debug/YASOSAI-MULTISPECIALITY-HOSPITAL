import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// In development the Django API is proxied so the browser sees a single origin.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: { '/api': { target: process.env.VITE_PROXY_TARGET || 'http://127.0.0.1:8000', changeOrigin: true } },
  },
});
