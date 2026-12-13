import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  base: './',
  // Design tokens live in ../shared/ui, shared with the desktop app.
  server: { fs: { allow: ['..'] } },
  build: { target: 'es2020' },
})
