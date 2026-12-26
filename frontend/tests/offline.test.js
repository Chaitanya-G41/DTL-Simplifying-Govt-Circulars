import assert from 'node:assert/strict'
import test from 'node:test'
import fs from 'node:fs'
import vm from 'node:vm'

test('production worker precaches built JS/CSS and leaves API and other caches alone', async () => {
  const script = fs.readFileSync(new URL('../dist/sw.js', import.meta.url), 'utf8')
  const listeners = {}, saved = new Map(), deleted = []
  const origin = 'https://example.test'
  const cache = {
    addAll: async (paths) => paths.forEach((path) => saved.set(path, { path })),
    match: async (request) => saved.get(typeof request === 'string' ? request : new URL(request.url).pathname),
  }
  const scope = {
    URL,
    self: { location: { origin }, addEventListener: (name, handler) => { listeners[name] = handler }, skipWaiting() {}, clients: { claim() {} } },
    caches: { open: async () => cache, keys: async () => ['another-app', 'circular-simplifier-shell-old'], delete: async (name) => { deleted.push(name) } },
    fetch: async () => { throw new Error('Offline') },
  }
  vm.runInNewContext(script, scope)
  let task
  listeners.install({ waitUntil: (promise) => { task = promise } })
  await task
  const html = fs.readFileSync(new URL('../dist/index.html', import.meta.url), 'utf8')
  const assets = [...html.matchAll(/(?:src|href)="([^\"]+\.(?:js|css))"/g)].map((m) => m[1])
  assert.equal(assets.length, 2)
  for (const path of assets) {
    listeners.fetch({ request: { url: origin + path, method: 'GET' }, respondWith: (promise) => { task = promise } })
    assert.equal((await task).path, path)
  }
  for (const request of [{ url: origin + '/api/health', method: 'GET' }, { url: origin + '/api/simplify', method: 'POST' }, { url: 'https://elsewhere.test/data', method: 'GET' }]) {
    listeners.fetch({ request, respondWith: () => assert.fail('Private or external request was intercepted') })
  }
  listeners.activate({ waitUntil: (promise) => { task = promise } })
  await task
  assert.deepEqual(deleted, ['circular-simplifier-shell-old'])
})
