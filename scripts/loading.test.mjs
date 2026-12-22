import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import ts from 'typescript'

const events = new EventTarget()
globalThis.window = {
  setTimeout,
  clearTimeout,
  dispatchEvent: events.dispatchEvent.bind(events),
}

async function moduleFrom(source) {
  const js = ts.transpileModule(source, { compilerOptions: { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022 } }).outputText
  return import(`data:text/javascript;base64,${Buffer.from(js).toString('base64')}`)
}

async function roomLoader() {
  const source = readFileSync('src/game/world.ts', 'utf8')
    .replace(/^import .*$/gm, '')
    .replaceAll('import.meta.env.BASE_URL', "'/'")
    .replaceAll('__PUBLIC_ASSET_PATHS__', '({})')
  return moduleFrom(`const roomAssetUrl = '/room.glb'; const ROOM_BYTES = 12;\n${source}`)
}

test('room download is shared, validated and released', async (t) => {
  let calls = 0
  t.mock.method(globalThis, 'fetch', async () => {
    calls++
    return new Response(Buffer.from('glTF12345678'))
  })
  const room = await roomLoader()
  const first = room.loadRoomUrl()
  assert.equal(first, room.loadRoomUrl())
  assert.match(await first, /^blob:/)
  assert.equal(calls, 1)
  room.releaseRoomDownload()
  room.resetRoomLoad()
})

test('a failed or incomplete download can be retried', async (t) => {
  let calls = 0
  t.mock.method(globalThis, 'fetch', async () => {
    calls++
    return new Response(calls === 1 ? 'short' : Buffer.from('glTF12345678'))
  })
  const room = await roomLoader()
  await assert.rejects(room.loadRoomUrl(), /不完整/)
  assert.match(await room.loadRoomUrl(), /^blob:/)
  assert.equal(calls, 2)
  room.resetRoomLoad()
})

test('guestbook prepares a message for the configured endpoint without a real request', async (t) => {
  const requests = []
  t.mock.method(globalThis, 'fetch', async (url, options) => {
    requests.push({ url, body: JSON.parse(options.body) })
    return { ok: true }
  })
  const source = readFileSync('src/game/messages.ts', 'utf8')
    .replaceAll('import.meta.env.VITE_SUPABASE_URL', "'https://example.invalid'")
    .replaceAll('import.meta.env.VITE_SUPABASE_ANON_KEY', "'test-value'")
  const { sendGuestbook } = await moduleFrom(source)
  sendGuestbook('  小猫  ', '  圣诞快乐  ')
  await new Promise(setImmediate)
  assert.deepEqual(requests, [{ url: 'https://example.invalid/rest/v1/messages', body: { name: '小猫', message: '圣诞快乐' } }])
})
