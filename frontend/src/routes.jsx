import { lazy, Suspense, useEffect } from 'react'
import { BrowserRouter, Link, Navigate, Route, Routes, useLocation } from 'react-router-dom'
import { APP_NAME } from './siteConfig'
import { Landing, LandingLayout } from './landing/Landing'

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

const loadHomePage = () => import('./app/HomePage.jsx')
const loadAppLayout = () => import('./app/AppLayout.jsx')
export const prefetchHomePage = () => Promise.all([loadAppLayout(), loadHomePage()])
const AppLayout = lazy(() => loadAppLayout().then(module => ({ default: module.AppLayout })))
const HomePage = lazy(() => loadHomePage().then(module => ({ default: module.HomePage })))
const NewReelPage = lazy(() => import('./app/NewReelPage.jsx').then(module => ({ default: module.NewReelPage })))
const ProjectPage = lazy(() => import('./app/ProjectPage.jsx').then(module => ({ default: module.ProjectPage })))
const SchedulePage = lazy(() => import('./app/SchedulePage.jsx').then(module => ({ default: module.SchedulePage })))
const AnalyticsPage = lazy(() => import('./app/AnalyticsPage.jsx').then(module => ({ default: module.AnalyticsPage })))

function LandingRoute() { return <Landing/> }

function RouteEffects() {
  const location = useLocation()
  useEffect(() => {
    const path = location.pathname
    const title = path === ROUTES.landing ? 'Home'
      : path === ROUTES.home ? 'Home'
        : path === ROUTES.newReel ? 'New reel'
          : path === ROUTES.schedule ? 'Schedule'
            : path === ROUTES.analytics ? 'Analytics'
              : path.startsWith(`${APP_BASE}/project/`) ? 'Project'
                : 'Page not found'
    document.title = title === 'Home' && path === ROUTES.landing ? APP_NAME : `${title} · ${APP_NAME}`
    if (location.hash) {
      const target = document.getElementById(location.hash.slice(1))
      if (target) {
        const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches
        requestAnimationFrame(() => target.scrollIntoView({ behavior: reduced ? 'auto' : 'smooth', block: 'start' }))
      }
      return
    }
    window.scrollTo(0, 0)
    const focusHeading = () => {
      const heading = path.startsWith(`${APP_BASE}/project/`)
        ? document.querySelector('#project-panel h2[tabindex="-1"]')
        : document.querySelector('#root main h1')
      heading?.focus({ preventScroll: true })
    }
    const frame = requestAnimationFrame(focusHeading)
    return () => cancelAnimationFrame(frame)
  }, [location.pathname, location.hash])
  return null
}

function RouteSkeleton() {
  return <main className="route-skeleton" aria-busy="true" aria-label="Loading page"><span/><span/><span/></main>
}

function NotFound() {
  return <main className="route-not-found"><div><p className="eyebrow">404 · NOT FOUND</p><h1 tabIndex="-1">We couldn’t find that page.</h1><p>That address may have changed. Head back to the start.</p><Link className="landing-button landing-button-primary" to={ROUTES.landing}>Go home</Link></div></main>
}

function AppNotFound() {
  return <main className="shell route-not-found"><div><p className="eyebrow">PAGE NOT FOUND</p><h1 tabIndex="-1">That studio page isn’t here.</h1><Link to={ROUTES.home} className="primary">Go to Home</Link></div></main>
}

export default function AppRoutes() {
  return <BrowserRouter>
    <RouteEffects/>
    <Suspense fallback={<RouteSkeleton/>}>
      <Routes>
        <Route element={<LandingLayout/>}>
          <Route path={ROUTES.landing} element={<LandingRoute/>}/>
        </Route>
        <Route path={APP_BASE} element={<AppLayout/>}>
          <Route index element={<HomePage/>}/>
          <Route path={ROUTE_SEGMENTS.newReel} element={<NewReelPage/>}/>
          <Route path={ROUTE_SEGMENTS.project} element={<ProjectPage/>}/>
          <Route path={ROUTE_SEGMENTS.schedule} element={<SchedulePage/>}/>
          <Route path={ROUTE_SEGMENTS.analytics} element={<AnalyticsPage/>}/>
          <Route path="*" element={<AppNotFound/>}/>
        </Route>
        <Route path={ROUTES.dashboard} element={<Navigate to={ROUTES.home} replace/>}/>
        <Route path={ROUTES.notFound} element={<NotFound/>}/>
      </Routes>
    </Suspense>
  </BrowserRouter>
}
