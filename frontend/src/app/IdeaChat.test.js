import { readFile } from 'node:fs/promises'
import { test } from 'node:test'
import assert from 'node:assert/strict'

const source = await readFile(new URL('./IdeaChat.jsx', import.meta.url), 'utf8')
const studio = await readFile(new URL('./NewReelPage.jsx', import.meta.url), 'utf8')
const api = await readFile(new URL('../api.js', import.meta.url), 'utf8')

test('Idea Chat parses messages and only generates or refines after an explicit action', () => {
  assert.match(api, /ideaChatParse:.*\/api\/ideachat\/parse/)
  assert.match(api, /ideaChatGenerate:.*\/api\/ideachat\/generate/)
  assert.match(api, /ideaChatRefine:.*\/api\/ideachat\/refine/)
  assert.match(source, /if \(parsed\.wants_generate\)/)
  assert.match(source, /Apply \(1 AI call\)/)
  assert.match(source, /Generate ideas/)
})

test('Idea Chat keeps results on request failure and offers series and part actions', () => {
  assert.match(source, /setError\(errorText\(requestError\)\)/)
  assert.match(source, /Save as series/)
  assert.match(source, /getSeries\(id\)/)
  assert.match(source, /deleteSeries\(id\)/)
  assert.match(studio, /onUsePart=\{usePart\}/)
  assert.match(source, /role="log" aria-live="polite"/)
})

test('Idea Chat transcript and ideas restore from session storage', () => {
  assert.match(source, /sessionStorage\.getItem\(storageKey\)/)
  assert.match(source, /sessionStorage\.setItem\(storageKey/)
})
