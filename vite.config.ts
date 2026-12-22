import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'
import { copyFileSync, cpSync, mkdirSync, readFileSync, readdirSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { dirname, extname, relative, resolve } from 'node:path'

function fingerprintMedia() {
  const files = [
    'intro.mp4',
    ...readdirSync(resolve('public/audio')).filter((name) => name.endsWith('.wav')).map((name) => `audio/${name}`),
    ...readdirSync(resolve('public/models')).filter((name) => /^SM_Decor_.*_web\.glb$/.test(name)).map((name) => `models/${name}`),
  ]
  return Object.fromEntries(files.map((file) => {
    const hash = createHash('sha256').update(readFileSync(resolve('public', file))).digest('hex').slice(0, 12)
    const ext = extname(file)
    return [file, `${file.slice(0, -ext.length)}.${hash}${ext}`]
  })) as Record<string, string>
}

// https://vite.dev/config/
export default defineConfig(({ command, isPreview }) => {
  const media = command === 'build' ? fingerprintMedia() : {}
  return {
  // Project Pages lives at /christmas-at-your-little-home/. Dev stays at /.
  base: command === 'build' || isPreview ? '/christmas-at-your-little-home/' : '/',
  define: { __PUBLIC_ASSET_PATHS__: JSON.stringify(media) },
  plugins: [react(), {
    name: 'copy-game-public-assets',
    apply: 'build',
    writeBundle(options) {
      const publicDir = resolve('public')
      const outDir = resolve(options.dir ?? 'dist')
      cpSync(publicDir, outDir, {
        recursive: true,
        filter(source) {
          const path = relative(publicDir, source).replaceAll('\\', '/')
          // Original models remain available to the authoring workflow.
          return !(path in media) && path !== 'models/room.glb' && path !== 'models/SM_Explore_web.glb' && !/^models\/room\.part\d+\.jpg$/.test(path) && !path.endsWith('.DS_Store')
        },
      })
      for (const [source, target] of Object.entries(media)) {
        const destination = resolve(outDir, target)
        mkdirSync(dirname(destination), { recursive: true })
        copyFileSync(resolve(publicDir, source), destination)
      }
    },
  }],
  build: { copyPublicDir: false },
  server: {
    // Quick tunnels send a public Host header. Vite would otherwise refuse it.
    allowedHosts: true,
  },
  }
})
