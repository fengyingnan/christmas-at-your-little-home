import test from 'node:test'
import assert from 'node:assert/strict'
import { createServer } from 'vite'

test('questions, rewards, tree placement, letter and reset', async () => {
  const storage = new Map()
  globalThis.window = { localStorage: {
    getItem: (key) => storage.get(key) ?? null,
    setItem: (key, value) => storage.set(key, value),
    removeItem: (key) => storage.delete(key),
  } }
  const server = await createServer({ configFile: false, server: { middlewareMode: true, hmr: false, ws: false }, appType: 'custom' })
  try {
    const { useGame, allQuestionsAnswered, unhungRewards, isTreeComplete, SAVE_KEY } = await server.ssrLoadModule('/src/game/store.ts')
    const { items } = await server.ssrLoadModule('/src/game/content.ts')
    const state = () => useGame.getState()
    assert.ok(items.length > 1)
    state().answerQuestion(items[0].id, false)
    state().answerQuestion(items[0].id, true)
    assert.equal(state().rewards.length, 0)
    for (const item of items.slice(1)) state().answerQuestion(item.id, true)
    assert.equal(allQuestionsAnswered(state()), true)
    assert.equal(unhungRewards(state()).length, items.length - 1)
    for (const [index, reward] of state().rewards.entries()) {
      state().hangReward(reward.id, [index, 1, 0])
      state().hang(index, reward.id)
    }
    assert.equal(unhungRewards(state()).length, 0)
    assert.equal(state().hungBells.length, items.length - 1)
    assert.equal(isTreeComplete(state()), false)
    state().hang(0, items[0].id)
    for (const [index, item] of items.slice(1).entries()) state().hang(index + 1, item.id)
    assert.equal(isTreeComplete(state()), true)
    state().finish()
    state().liftLetter()
    state().openLetter()
    assert.equal(state().letterPhase, 'open')
    state().closeLetter()
    assert.equal(state().letterKept, true)
    assert.ok(storage.has(SAVE_KEY))
    state().reset()
    await new Promise((resolve) => queueMicrotask(resolve))
    assert.equal(state().answered.length, 0)
    assert.equal(state().finished, false)
    assert.equal(storage.has(SAVE_KEY), false)
  } finally {
    await server.close()
    delete globalThis.window
  }
})
