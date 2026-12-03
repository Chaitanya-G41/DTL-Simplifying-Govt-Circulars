const SHELL_CACHE = 'circular-simplifier-shell-v1'
const SHELL_ASSETS = ['/', '/index.html', '/favicon.svg', '/manifest.webmanifest']

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(SHELL_CACHE).then((cache) => cache.addAll(SHELL_ASSETS)),
  )
  self.skipWaiting()
})

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== SHELL_CACHE).map((k) => caches.delete(k))),
    ),
  )
  self.clients.claim()
})

self.addEventListener('fetch', (event) => {
  const url = new URL(event.request.url)
  // Never cache /api/ requests or non-GET calls (privacy rule: uploads/docs stay off disk)
  if (event.request.method !== 'GET' || url.pathname.startsWith('/api/')) {
    return
  }
  event.respondWith(
    fetch(event.request).catch(() => caches.match(event.request)),
  )
})
