export const APP_NAME = 'Cloutsown'
export const APP_BASE = '/app'
export const ROUTE_SEGMENTS = Object.freeze({
  newReel: 'new',
  project: 'project/:id',
  schedule: 'schedule',
  analytics: 'analytics',
})
export const ROUTES = Object.freeze({
  landing: '/',
  home: APP_BASE,
  newReel: `${APP_BASE}/${ROUTE_SEGMENTS.newReel}`,
  project: `${APP_BASE}/${ROUTE_SEGMENTS.project}`,
  schedule: `${APP_BASE}/${ROUTE_SEGMENTS.schedule}`,
  analytics: `${APP_BASE}/${ROUTE_SEGMENTS.analytics}`,
  dashboard: '/dashboard',
  appNotFound: `${APP_BASE}/*`,
  notFound: '*',
})
export const projectPath = id => `${APP_BASE}/project/${encodeURIComponent(id)}`
