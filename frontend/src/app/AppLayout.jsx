import { useCallback, useEffect, useRef, useState } from 'react'
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { api } from '../api'
import { APP_NAME } from '../siteConfig'
import { APP_BASE, projectPath, ROUTES } from '../routes'
import { AppContext } from './AppContext'

const navigation = [
  { label: 'Home', to: ROUTES.home, end: true, icon: 'home' },
  { label: 'New reel', to: ROUTES.newReel, icon: 'new' },
  { label: 'Schedule', to: ROUTES.schedule, icon: 'schedule' },
  { label: 'Analytics', to: ROUTES.analytics, icon: 'analytics' },
]
const label = value => (value || 'unknown').replaceAll('_', ' ')
const requestMessage = error => [502, 503, 504].includes(error?.status) || !error?.status
  ? "Can't reach the Cloutsown backend. Start it from the backend folder: python -m uvicorn api.main:app --reload --port 8000"
  : `Request failed (${error.status}): ${error.message}`

function Icon({ name }) {
  const shapes = {
    home: <><path d="m3 10 9-7 9 7"/><path d="M5 9v11h14V9M9 20v-7h6v7"/></>,
    new: <><circle cx="12" cy="12" r="9"/><path d="M12 7v10M7 12h10"/></>,
    schedule: <><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M16 3v4M8 3v4M3 10h18"/></>,
    analytics: <><path d="M4 19V5M4 19h17M7 15l4-5 3 2 5-7"/></>,
  }
  return <svg aria-hidden="true" viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">{shapes[name]}</svg>
}

export function AppLayout() {
  const [drawer, setDrawer] = useState(false)
  const [projects, setProjects] = useState([])
  const [projectsLoading, setProjectsLoading] = useState(true)
  const [health, setHealth] = useState(null)
  const [job, setJob] = useState({ state: 'idle' })
  const [schedule, setSchedule] = useState([])
  const [filter, setFilter] = useState('All')
  const [provider, setProvider] = useState('gemini')
  const [form, setForm] = useState({ genre: '', idea: '', summary: '' })
  const [analytics, setAnalytics] = useState(null)
  const [suggestions, setSuggestions] = useState(null)
  const [error, setError] = useState(null)
  const [scheduleError, setScheduleError] = useState('')
  const [analyticsError, setAnalyticsError] = useState('')
  const [suggestionsError, setSuggestionsError] = useState('')
  const [projectDetail, setProjectDetail] = useState(null)
  const [projectLoading, setProjectLoading] = useState(false)
  const [projectError, setProjectError] = useState(null)
  const [loading, setLoading] = useState(false)
  const [suggestionLoading, setSuggestionLoading] = useState(false)
  const [ideaLoading, setIdeaLoading] = useState(false)
  const [ideaError, setIdeaError] = useState('')
  const [editing, setEditing] = useState(false)
  const menuButton = useRef(null)
  const firstDrawerItem = useRef(null)
  const location = useLocation()
  const navigate = useNavigate()
  const busy = job.state === 'running'

  const refresh = useCallback(async () => {
    setProjectsLoading(true)
    const [list, checks, current] = await Promise.allSettled([api.projects(), api.health(), api.job()])
    if (list.status === 'fulfilled') setProjects(list.value)
    if (checks.status === 'fulfilled') setHealth(checks.value)
    if (current.status === 'fulfilled') setJob(current.value)
    setProjectsLoading(false)
    const failed = [list, checks, current].find(result => result.status === 'rejected')
    setError(failed?.reason || null)
  }, [])

  const loadSchedule = useCallback(async () => {
    try { setSchedule(await api.schedule()); setScheduleError('') }
    catch (requestError) { setScheduleError(requestError.message); setError(requestError) }
  }, [])

  const loadProject = useCallback(async id => {
    setProjectLoading(true)
    setProjectError(null)
    try {
      const next = await api.project(id)
      setProjectDetail(next)
      return next
    } catch (requestError) {
      setProjectDetail(null)
      setProjectError(requestError)
      if (requestError.status !== 404) setError(requestError)
      return null
    } finally {
      setProjectLoading(false)
    }
  }, [])

  useEffect(() => { refresh() }, [refresh])
  useEffect(() => {
    if (!busy) return undefined
    const timer = window.setInterval(refresh, 2000)
    return () => window.clearInterval(timer)
  }, [busy, refresh])
  useEffect(() => {
    if (!drawer) return undefined
    const previous = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    firstDrawerItem.current?.focus()
    return () => { document.body.style.overflow = previous }
  }, [drawer])
  useEffect(() => {
    const onKeyDown = event => {
      if (event.key === 'Escape' && drawer) {
        setDrawer(false)
        menuButton.current?.focus()
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [drawer])

  const visible = useCallback(item => {
    if (item.status === 'invalid') return filter === 'All'
    if (filter === 'Needs approval') return Boolean(item.needs_action)
    if (filter === 'In progress') return !item.needs_action && !['video_approved', 'posted'].includes(item.status)
    if (filter === 'Ready to post') return item.status === 'video_approved'
    if (filter === 'Scheduled') return item.status === 'scheduled'
    if (filter === 'Posted') return item.status === 'posted'
    return true
  }, [filter])

  function openProject(id) {
    const from = `${location.pathname}${location.search}${location.hash}`
    setProjectDetail(null)
    setProjectError(null)
    navigate(projectPath(id), { state: { from } })
  }

  async function perform(id, path, method = 'POST', body) {
    setError(null)
    try {
      await api.action(id, path, method, body)
      await refresh()
      await loadSchedule()
      if (projectDetail?.id === id) await loadProject(id)
    } catch (requestError) {
      setError(requestError)
    }
  }

  async function createReel(event) {
    event.preventDefault()
    setIdeaLoading(true)
    setIdeaError('')
    try {
      await api.create({ ...form, provider })
      setForm({ genre: '', idea: '', summary: '' })
      await refresh()
      navigate(ROUTES.home)
    } catch (requestError) {
      setIdeaError(requestError.message)
      setError(requestError)
    } finally {
      setIdeaLoading(false)
    }
  }

  async function makeSuggestions() {
    setSuggestionLoading(true)
    setSuggestionsError('')
    try { setSuggestions(await api.generateSuggestions(provider)) }
    catch (requestError) { setSuggestionsError(requestError.message); setError(requestError) }
    finally { setSuggestionLoading(false) }
  }

  async function loadSavedSuggestions() {
    setSuggestionsError('')
    try { setSuggestions(await api.suggestions()) }
    catch (requestError) { setSuggestionsError(requestError.message); setError(requestError) }
  }

  async function loadAnalytics() {
    setLoading(true)
    setAnalyticsError('')
    try { setAnalytics(await api.analytics()) }
    catch (requestError) { setAnalyticsError(requestError.message); setError(requestError) }
    finally { setLoading(false) }
  }

  async function saveScript(event, draft) {
    event.preventDefault()
    await perform(projectDetail.id, 'script', 'PUT', draft)
    setEditing(false)
  }

  const context = {
    analytics, analyticsError, busy, createReel, drawer, error, filter, form, health, ideaError, ideaLoading,
    job, loadAnalytics, loadProject, loadSavedSuggestions, loadSchedule, loading, makeSuggestions, openProject,
    perform, projectDetail, projectError, projectLoading, projects, projectsLoading, provider, refresh, saveScript,
    schedule, scheduleError, setAnalyticsError, setDrawer, setError, setFilter, setForm, setProjectDetail,
    setProvider, setSuggestions, setSuggestionsError, suggestions, suggestionsError, suggestionLoading, visible,
    editing, setEditing,
  }
  const isProjectRoute = location.pathname.startsWith(`${APP_BASE}/project/`)
  const jobText = busy ? `Working: ${label(job.step || 'working')}` : job.state === 'failed' ? `Failed: ${label(job.failed_station)}` : ''

  return <AppContext.Provider value={context}>
    <div className="app-shell">
      <header className="topbar">
        <button ref={menuButton} className="icon-button" aria-label="Open navigation" aria-expanded={drawer} onClick={() => setDrawer(true)}>
          <svg aria-hidden="true" viewBox="0 0 24 24"><path d="M4 6h16M4 12h16M4 18h16"/></svg>
        </button>
        <Link className="brand" to={ROUTES.home}>{APP_NAME}</Link>
        <span className="topbar-spacer"/>
        {jobText && <button className={`job-pill ${job.state === 'failed' ? 'failed' : ''}`} title={jobText}
          onClick={() => job.state === 'failed' && document.getElementById('job-error')?.scrollIntoView({ block: 'center' })}>
          {busy && <i className="spinner"/>}<span className="job-label">{jobText}</span>
        </button>}
        <span className="local-pill" role="img" aria-label="Local workspace"><span aria-hidden="true">â—</span><span className="local-label">Local workspace</span></span>
      </header>
      {drawer && <div className="drawer-overlay" onMouseDown={event => {
        if (event.target === event.currentTarget) { setDrawer(false); menuButton.current?.focus() }
      }}>
        <aside className="drawer" aria-label="Main navigation">
          <div className="drawer-heading">{APP_NAME}<button className="icon-button" aria-label="Close navigation" onClick={() => { setDrawer(false); menuButton.current?.focus() }}>Ã—</button></div>
          <nav>{navigation.map((item, index) => <NavLink key={item.to} to={item.to} end={item.end}
            ref={index === 0 ? firstDrawerItem : undefined} className={({ isActive }) => isActive ? 'active' : ''}
            onClick={() => { setDrawer(false); menuButton.current?.focus() }}>
            <Icon name={item.icon}/>{item.label}
          </NavLink>)}</nav>
          <div className="health-summary"><b>Workspace health</b>{health ? <>
            <span>{health.ffmpeg ? 'âœ“' : 'â—‹'} FFmpeg Â· {health.ffprobe ? 'âœ“' : 'â—‹'} ffprobe</span>
            <span>{health.gemini_key ? 'âœ“' : 'â—‹'} Gemini Â· {health.groq_key ? 'âœ“' : 'â—‹'} Groq</span>
          </> : <span>Checking toolsâ€¦</span>}</div>
        </aside>
      </div>}
      <main className="shell">
        {error && <div className="error" role="alert"><span>{requestMessage(error)}</span><div>
          {(!error.status || [502, 503, 504].includes(error.status)) && <button onClick={refresh}>Retry</button>}
          <button onClick={() => setError(null)}>Dismiss</button>
        </div></div>}
        {job.state === 'failed' && <div id="job-error" className="error" role="alert"><b>{label(job.failed_station)} failed: {job.error}</b></div>}
        {health && (!health.ffmpeg || !health.ffprobe || !health.gemini_key || !health.groq_key) && <aside className="setup-banner">
          Setup needed: {!health.ffmpeg && 'FFmpeg '}{!health.ffprobe && 'ffprobe '}{!health.gemini_key && 'Gemini key '}{!health.groq_key && 'Groq key'} is missing.
        </aside>}
        {isProjectRoute && projectError && projectError.status !== 404 && <p className="inline-error" role="alert">{projectError.message}</p>}
        <Outlet context={context}/>
      </main>
    </div>
  </AppContext.Provider>
}
