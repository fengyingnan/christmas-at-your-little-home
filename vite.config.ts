import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig(({ command }) => ({
  // Project Pages lives at /christmas-at-your-little-home/. Dev stays at /.
  base: command === 'build' ? '/christmas-at-your-little-home/' : '/',
  plugins: [react()],
  server: {
    // Quick tunnels send a public Host header. Vite would otherwise refuse it.
    allowedHosts: true,
  },
}))
