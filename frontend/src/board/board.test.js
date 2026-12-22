import { readFile } from 'node:fs/promises'
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { boardColumns } from './boardConfig.js'

test('board columns cover the requested project statuses in order', () => {
  assert.deepEqual(boardColumns.map(column => column.id), ['ideas', 'script_review', 'building', 'video_review', 'ready', 'scheduled', 'posted'])
  assert.deepEqual(boardColumns.slice(1).map(column => column.statuses), [
    ['script_pending'], ['script_approved', 'voice_done', 'captions_done'], ['video_pending_approval'], ['video_approved'], ['scheduled'], ['posted'],
  ])
  assert.ok(boardColumns.every(column => column.readOnly && column.enabled))
})

test('board fetches ideas once and gives the board keyboard and region affordances', async () => {
  const source = await readFile(new URL('./Board.jsx', import.meta.url), 'utf8')
  assert.match(source, /api\.ideas\(\)/)
  assert.match(source, /role="region" tabIndex="0" aria-label="Production board columns"/)
  assert.match(source, /localStorage\.setItem\('studio-board-collapsed'/)
})
