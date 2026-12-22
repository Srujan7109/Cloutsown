import { readFile } from 'node:fs/promises'
import { test } from 'node:test'
import assert from 'node:assert/strict'

const source = await readFile(new URL('./routes.jsx', import.meta.url), 'utf8')
const config = await readFile(new URL('./paths.js', import.meta.url), 'utf8')

test('the public landing and workspace pages have stable route entries', () => {
  for (const route of ["landing: '/'", "home: APP_BASE", "newReel: `${APP_BASE}/${ROUTE_SEGMENTS.newReel}`",
    "project: `${APP_BASE}/${ROUTE_SEGMENTS.project}`", "schedule: `${APP_BASE}/${ROUTE_SEGMENTS.schedule}`",
    "analytics: `${APP_BASE}/${ROUTE_SEGMENTS.analytics}`", "dashboard: '/dashboard'"]) {
    assert.ok(config.includes(route), `Missing route entry: ${route}`)
  }
})

test('project links encode their ID and dashboard keeps its redirect', () => {
  assert.match(config, /projectPath\s*=\s*id\s*=>[^\n]*encodeURIComponent\(id\)/)
  assert.match(source, /path=\{ROUTES\.dashboard\}\s+element=\{<Navigate\s+to=\{ROUTES\.home\}/)
})

test('Creation Studio has a legacy redirect and schedule and analytics return to Home', () => {
  assert.match(config, /newReel: 'studio'/)
  assert.match(config, /legacyNewReel: `\$\{APP_BASE\}\/new`/)
  assert.match(source, /path=\{ROUTES\.legacyNewReel\} element=\{<Navigate to=\{ROUTES\.newReel\} replace\/>\}/)
  assert.equal((source.match(/<Navigate to=\{ROUTES\.home\} replace\/>/g) || []).length, 3)
})

test('unknown app paths and public paths both have a not-found route', () => {
  assert.match(source, /<Route path="\*" element=\{<AppNotFound\/>\}/)
  assert.match(source, /<Route path=\{ROUTES\.notFound\} element=\{<NotFound\/>\}/)
})
