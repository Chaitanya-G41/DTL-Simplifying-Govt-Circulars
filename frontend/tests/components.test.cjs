const assert = require('node:assert/strict')
const { test, afterEach } = require('node:test')
const path = require('node:path')
const Module = require('node:module')
const { buildSync } = require('esbuild')
const React = require('react')
const { create, act } = require('react-test-renderer')

function loadComponent(name) {
  const filename = path.resolve(__dirname, '../src', name)
  const result = buildSync({ entryPoints: [filename], bundle: true, write: false, platform: 'node', format: 'cjs', jsx: 'automatic', packages: 'external', define: { 'import.meta.env.VITE_API_BASE_URL': '""' } })
  const compiled = new Module(filename, module)
  compiled.paths = Module._nodeModulePaths(path.dirname(filename))
  compiled._compile(result.outputFiles[0].text, filename)
  return compiled.exports.default
}

const App = loadComponent('App.jsx')
const AudioPlayer = loadComponent('components/AudioPlayer.jsx')
const originals = { fetch: global.fetch, window: global.window, Audio: global.Audio, createURL: URL.createObjectURL, revokeURL: URL.revokeObjectURL }
let renderer
afterEach(() => {
  if (renderer) act(() => renderer.unmount())
  renderer = null
  global.fetch = originals.fetch
  global.window = originals.window
  global.Audio = originals.Audio
  URL.createObjectURL = originals.createURL
  URL.revokeObjectURL = originals.revokeURL
})

function deferred() {
  let resolve
  const promise = new Promise((r) => { resolve = r })
  return { promise, resolve }
}

function button(label) {
  return renderer.root.findAllByType('button').find((b) => b.props.children === label)
}

function result(title) {
  return { document_id: title, card: { title, language: 'en', deadline: { value: '', status: 'verified' }, documents: [], applies_to: [], money: [], audio_script: '' }, sentences: [] }
}

async function renderApp() {
  const requests = []
  global.window = { addEventListener() {}, removeEventListener() {} }
  global.fetch = (url, options) => {
    if (url.endsWith('/api/simplify')) {
      const request = { ...deferred(), options }
      requests.push(request)
      // Deliberately ignore AbortSignal to exercise stale-response protection.
      return request.promise
    }
    return Promise.resolve({ ok: true, json: async () => ({ status: 'ok', llm_configured: true, missing_target_ocr_langs: [] }) })
  }
  await act(async () => { renderer = create(React.createElement(App)) })
  return requests
}

function selectFile(name) {
  act(() => renderer.root.findByProps({ id: 'home-file' }).props.onChange({ target: { files: [new File(['test'], name)] } }))
}

async function respond(request, data, ok = true) {
  await act(async () => { request.resolve({ ok, text: async () => JSON.stringify(data) }) })
}

test('language changes use the displayed card source, not a newly selected file', async () => {
  const requests = await renderApp()
  selectFile('A.pdf')
  act(() => { button('Simplify Circular').props.onClick() })
  await respond(requests[0], result('Card A'))
  act(() => button('Upload').props.onClick())
  selectFile('B.pdf')
  act(() => button('Circular Card').props.onClick())
  act(() => { button('हिन्दी').props.onClick() })
  assert.equal(requests[1].options.body.get('file').name, 'A.pdf')
  await respond(requests[1], { detail: 'Translation temporarily unavailable' }, false)
  assert.equal(renderer.root.findByProps({ role: 'alert' }).props.children, 'Translation temporarily unavailable')
})

test('a late response cannot replace a newer card', async () => {
  const requests = await renderApp()
  selectFile('A.pdf')
  act(() => { button('Simplify Circular').props.onClick() })
  act(() => button('Upload').props.onClick())
  assert.equal(requests[0].options.signal.aborted, true)
  selectFile('B.pdf')
  act(() => { button('Simplify Circular').props.onClick() })
  await respond(requests[1], result('Card B'))
  await respond(requests[0], result('Card A'))
  assert.ok(renderer.root.findAllByType('h2').some((h) => h.props.children === 'Card B'))
  assert.ok(!renderer.root.findAllByType('h2').some((h) => h.props.children === 'Card A'))
})

test('audio generation can be stopped; stale audio never plays and URLs are released', async () => {
  global.window = {}
  const requests = [], played = [], revoked = []
  global.fetch = (url, options) => {
    const request = { ...deferred(), options }
    requests.push(request)
    return request.promise
  }
  URL.createObjectURL = () => 'blob:current'
  URL.revokeObjectURL = (url) => revoked.push(url)
  global.Audio = class {
    constructor(url) { this.url = url }
    play() { played.push(this); return Promise.resolve() }
    pause() { this.paused = true }
  }
  act(() => { renderer = create(React.createElement(AudioPlayer, { script: 'Test sentence.', language: 'en' })) })
  act(() => button('Listen').props.onClick())
  assert.ok(button('Stop Audio'))
  act(() => button('Stop Audio').props.onClick())
  assert.equal(requests[0].options.signal.aborted, true)
  act(() => button('Listen').props.onClick())
  await act(async () => {
    for (const request of requests) request.resolve({ ok: true, blob: async () => new Blob(['test']) })
  })
  assert.equal(played.length, 1)
  act(() => button('Stop Audio').props.onClick())
  assert.equal(played[0].paused, true)
  assert.deepEqual(revoked, ['blob:current'])
})
