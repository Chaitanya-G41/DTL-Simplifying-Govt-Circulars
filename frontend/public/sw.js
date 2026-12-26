// Vite replaces this manifest with the exact hashed production JS/CSS paths.
const BUILD = self.__BUILD_MANIFEST__ || { version: 'dev', assets: ['/', '/index.html', '/favicon.svg', '/manifest.webmanifest'] }
const CACHE_PREFIX = 'circular-simplifier-shell-'
const SHELL_CACHE = CACHE_PREFIX + BUILD.version
const SHELL_ASSETS = BUILD.assets

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(SHELL_CACHE).then((cache) => cache.addAll(SHELL_ASSETS)).then(() => self.skipWaiting()),
  )
})

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k.startsWith(CACHE_PREFIX) && k !== SHELL_CACHE).map((k) => caches.delete(k))),
    ).then(() => self.clients.claim()),
  )
})

self.addEventListener('fetch', (event) => {
  const url = new URL(event.request.url)
  // Never cache /api/ requests or non-GET calls (privacy rule: uploads/docs stay off disk)
  if (event.request.method !== 'GET' || url.origin !== self.location.origin || url.pathname.startsWith('/api/')) {
    return
  }
  if (!SHELL_ASSETS.includes(url.pathname) && event.request.mode !== 'navigate') return
  event.respondWith(
    caches.open(SHELL_CACHE).then(async (cache) => {
      const cached = await cache.match(event.request, { ignoreSearch: true })
      if (cached) return cached
      if (event.request.mode === 'navigate') return (await cache.match('/index.html')) || fetch(event.request)
      return fetch(event.request)
    }),
  )
})
