import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import { createHash } from 'node:crypto'
import { readFileSync, writeFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = fileURLToPath(new URL('.', import.meta.url))

function offlineShell() {
  return {
    name: 'offline-shell',
    apply: 'build',
    writeBundle(options, bundle) {
      const assets = ['/', '/index.html', '/favicon.svg', '/manifest.webmanifest',
        ...Object.keys(bundle).filter((path) => /\.(?:js|css)$/.test(path)).map((path) => `/${path}`)]
      const template = readFileSync(resolve(root, 'public/sw.js'), 'utf8')
      const version = createHash('sha256').update(template + assets.join('\n')).digest('hex').slice(0, 16)
      writeFileSync(resolve(options.dir, 'sw.js'), template.replace('self.__BUILD_MANIFEST__', JSON.stringify({ version, assets })))
    },
  }
}

export default defineConfig({
  plugins: [react(), offlineShell()],
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
    },
  },
})
