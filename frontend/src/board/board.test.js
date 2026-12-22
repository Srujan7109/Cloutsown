import { readFile } from 'node:fs/promises'
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { boardColumns } from './boardConfig.js'
import { getLegalMoves } from './moves.js'

test('legal card moves match approval, post and undo transitions', () => {
  assert.deepEqual(getLegalMoves('script_pending'), { targets: ['building'] })
  assert.deepEqual(getLegalMoves('video_pending_approval'), { targets: ['ready'] })
  assert.deepEqual(getLegalMoves('video_approved'), { targets: ['scheduled'] })
  assert.deepEqual(getLegalMoves('scheduled'), { targets: ['posted', 'undo'] })
  assert.deepEqual(getLegalMoves('posted'), { targets: ['undo'] })
  assert.deepEqual(getLegalMoves('idea'), { targets: [], reason: 'Approve the script first' })
  assert.deepEqual(getLegalMoves('script_approved'), { targets: [], reason: 'Videos are built automatically' })
})

test('board columns cover the requested project statuses in order', () => {
  assert.deepEqual(boardColumns.map(column => column.id), ['ideas', 'script_review', 'building', 'video_review', 'ready', 'scheduled', 'posted'])
  assert.deepEqual(boardColumns.slice(1).map(column => column.statuses), [
    ['script_pending'], ['script_approved', 'voice_done', 'captions_done'], ['video_pending_approval'], ['video_approved'], ['scheduled'], ['posted'],
  ])
  assert.ok(boardColumns.slice(1).every(column => column.readOnly && column.enabled))
  assert.equal(boardColumns[0].readOnly, false)
})

test('board fetches ideas once and gives the board keyboard and region affordances', async () => {
  const source = await readFile(new URL('./Board.jsx', import.meta.url), 'utf8')
  assert.match(source, /api\.ideas\(\)/)
  assert.match(source, /role="region" tabIndex="0" aria-label="Production board columns"/)
  assert.match(source, /localStorage\.setItem\('studio-board-collapsed'/)
})

test('board exposes responsive native drag, shared move actions, filters and attention controls', async () => {
  const source = await readFile(new URL('./Board.jsx', import.meta.url), 'utf8')
  assert.match(source, /matchMedia\('\(min-width: 768px\)'\)/)
  assert.match(source, /getLegalMoves\(dragged\.status\)/)
  assert.match(source, /performMove\(dragged, target, perform\)/)
  assert.match(source, /className="board-move"/)
  assert.match(source, /Needs attention/)
  assert.match(source, /overdue planned/)
  assert.match(source, /invalid project/)
  assert.match(source, /Search<input type="search"/)
  assert.match(source, /<option value="planned">Planned time/)
  assert.match(source, /board-stepper is-running/)
})

test('ideas can be saved, edited, deleted and started from the board', async () => {
  const source = await readFile(new URL('./Board.jsx', import.meta.url), 'utf8')
  assert.match(source, /api\.createIdea\(ideaForm\)/)
  assert.match(source, /api\.updateIdea\(item\.id/)
  assert.match(source, /api\.deleteIdea\(item\.id\)/)
  assert.match(source, /api\.startIdea\(item\.id, provider\)/)
  assert.match(source, /className="idea-actions"/)
})
