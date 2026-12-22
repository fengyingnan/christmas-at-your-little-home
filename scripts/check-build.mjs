import assert from 'node:assert/strict'
import { existsSync, readFileSync, readdirSync } from 'node:fs'
import { dirname, extname, join, resolve } from 'node:path'

const base = '/christmas-at-your-little-home/'
const dist = resolve('dist')
const html = readFileSync(join(dist, 'index.html'), 'utf8')
for (const [, url] of html.matchAll(/(?:src|href)="([^"]+)"/g)) {
  assert.ok(url.startsWith(base), `Unexpected base path: ${url}`)
  assert.ok(existsSync(join(dist, url.slice(base.length))), `Missing: ${url}`)
}
for (const file of readdirSync(join(dist, 'assets'))) {
  const full = join(dist, 'assets', file)
  if (!['.css', '.js'].includes(extname(file))) continue
  const content = readFileSync(full, 'utf8')
  for (const [, url] of content.matchAll(/(?:url\(["']?|["'])(\/christmas-at-your-little-home\/[^\s"')]+)["')]/g)) {
    assert.ok(existsSync(join(dist, url.slice(base.length))), `Missing: ${url}`)
  }
  if (file.endsWith('.js')) {
    for (const [, url] of content.matchAll(/import\(["'](\.\/[^"']+\.js)["']\)/g)) {
      assert.ok(existsSync(resolve(dirname(full), url)), `Missing chunk: ${url}`)
    }
  }
}
const source = readdirSync('src', { recursive: true }).filter((f) => String(f).endsWith('.ts') || String(f).endsWith('.tsx'))
for (const file of source) {
  const content = readFileSync(join('src', String(file)), 'utf8')
  for (const [, path] of content.matchAll(/publicAsset\('([^']+)'\)/g)) {
    const ext = extname(path)
    const prefix = path.slice(0, -ext.length) + '.'
    const directory = dirname(path)
    const matches = readdirSync(join(dist, directory)).some((name) => {
      const candidate = directory === '.' ? name : `${directory}/${name}`
      return candidate.startsWith(prefix) && candidate.endsWith(ext)
    })
    assert.ok(matches, `Missing media: ${path}`)
  }
}
assert.ok(!existsSync(join(dist, 'models/room.glb')), 'Original room should stay outside the published build')
console.log('Pages paths, chunks and published media are present.')
