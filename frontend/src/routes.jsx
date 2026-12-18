import { Component, lazy, Suspense, useEffect } from 'react'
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
export const prefetchHomePage = () => Promise.all([loadAppLayout(), loadHomePage()]).catch(() => {})
function loadRoute(importer, name) {
  let timer
  const timeout = new Promise((_, reject) => { timer = window.setTimeout(() => reject(new Error(`The ${name} page took too long to load.`)), 15000) })
  return Promise.race([importer(), timeout]).then(module => ({ default: module[name] })).finally(() => window.clearTimeout(timer))
}
const AppLayout = lazy(() => loadRoute(loadAppLayout, 'AppLayout'))
const HomePage = lazy(() => loadRoute(loadHomePage, 'HomePage'))
const NewReelPage = lazy(() => loadRoute(() => import('./app/NewReelPage.jsx'), 'NewReelPage'))
const ProjectPage = lazy(() => loadRoute(() => import('./app/ProjectPage.jsx'), 'ProjectPage'))
const SchedulePage = lazy(() => loadRoute(() => import('./app/SchedulePage.jsx'), 'SchedulePage'))
const AnalyticsPage = lazy(() => loadRoute(() => import('./app/AnalyticsPage.jsx'), 'AnalyticsPage'))

class ShellLoadBoundary extends Component {
  state = { failed: false }

  static getDerivedStateFromError() { return { failed: true } }

  render() {
    if (!this.state.failed) return this.props.children
    return <div className="app-shell"><header className="topbar"><Link className="brand" to={ROUTES.home}>{APP_NAME}</Link></header><main className="shell"><section className="page-crash" role="alert"><h1>Something went wrong on this page</h1><p>The workspace could not be loaded.</p><div><Link className="primary button-link" to={ROUTES.landing}>Go to the landing page</Link><button onClick={() => window.location.reload()}>Reload page</button></div></section></main></div>
  }
}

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
        <Route path={APP_BASE} element={<ShellLoadBoundary><AppLayout/></ShellLoadBoundary>}>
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
