import assert from 'node:assert/strict'
import fs from 'node:fs'
import test from 'node:test'

test('analyst UI always exposes the synthetic-only environment label', () => {
  const source = fs.readFileSync(new URL('../src/App.tsx', import.meta.url), 'utf8')
  assert.match(source, /Synthetic-only environment/)
})

test('UI does not expose autonomous response controls', () => {
  const source = fs.readFileSync(new URL('../src/App.tsx', import.meta.url), 'utf8')
  assert.doesNotMatch(source, /(disable|block|isolate|terminate)[ -](host|process|account)/i)
})

test('analyst UI does not replace live empty results with fabricated records', () => {
  const source = fs.readFileSync(new URL('../src/App.tsx', import.meta.url), 'utf8')
  assert.doesNotMatch(source, /sampleEvents/)
  assert.match(source, /setEvents\(eventResult\.events\)/)
})

test('frontend proxies API calls to the Flask service', () => {
  const source = fs.readFileSync(new URL('../vite.config.ts', import.meta.url), 'utf8')
  assert.match(source, /proxy:\s*\{\s*['"]\/api['"]/)
  assert.match(source, /API_PROXY_TARGET/)
})

test('analyst review errors are shown instead of silently discarded', () => {
  const source = fs.readFileSync(new URL('../src/App.tsx', import.meta.url), 'utf8')
  assert.match(source, /reviewError/)
  assert.doesNotMatch(source, /\.catch\(\(\) => undefined\)/)
})
