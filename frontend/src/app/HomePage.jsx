import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import { ProjectCard } from './ProjectCard'
import { Analytics } from './AnalyticsView'
import { ROUTES } from '../paths'
import { useAppContext } from './AppContext'
import { performMove } from '../board/moveActions'

const filters = ['All', 'Needs approval', 'In progress', 'Ready to post', 'Scheduled', 'Posted']
const zone = 'Asia/Kolkata'
const label = value => (value || 'unknown').replaceAll('_', ' ')
const dayKey = value => new Intl.DateTimeFormat('en-CA', { timeZone: zone, year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date(value))
const monthKey = value => `${value.getFullYear()}-${String(value.getMonth() + 1).padStart(2, '0')}`
const dateInZone = () => {
  const parts = new Intl.DateTimeFormat('en-US', { timeZone: zone, year: 'numeric', month: 'numeric', day: 'numeric' }).formatToParts(new Date())
  return new Date(+parts.find(part => part.type === 'year').value, +parts.find(part => part.type === 'month').value - 1, +parts.find(part => part.type === 'day').value, 12)
}
function loadExpanded() { try { return window.localStorage.getItem('reelflow.performance.expanded') !== 'false' } catch { return true } }

export function HomePage() {
  const { projects, projectsLoading, filter, setFilter, visible, openProject, loadProject, schedule, scheduleLoading, scheduleError, loadSchedule, analytics, analyticsError, loading, loadAnalytics, busy, job, perform, error, offline, reportError, retryToken } = useAppContext()
  const [month, setMonth] = useState(dateInZone)
  const [day, setDay] = useState(dayKey(new Date()))
  const [events, setEvents] = useState([])
  const [calendarLoading, setCalendarLoading] = useState(true)
  const [calendarError, setCalendarError] = useState('')
  const [expanded, setExpanded] = useState(loadExpanded)
  const [moveAnnouncement, setMoveAnnouncement] = useState('')
  const moveProject = async (item, target) => {
    const detail = target === 'building' ? await loadProject(item.id) : item
    if (!detail) return
    const message = await performMove(detail, target, perform)
    if (message) setMoveAnnouncement(message)
  }
  const monthLabel = new Intl.DateTimeFormat('en-IN', { month: 'long', year: 'numeric', timeZone: zone }).format(month)

  useEffect(() => { if (!offline) loadSchedule() }, [loadSchedule, offline, retryToken])
  useEffect(() => { if (!offline) loadAnalytics() }, [loadAnalytics, offline, retryToken])
  useEffect(() => {
    if (offline) return undefined
    let current = true
    setCalendarLoading(true)
    api.calendar(monthKey(month)).then(items => { if (current) { setEvents(items); setCalendarError('') } })
      .catch(requestError => { if (current) { setCalendarError(requestError.message); reportError(requestError) } })
      .finally(() => { if (current) setCalendarLoading(false) })
    return () => { current = false }
  }, [month, offline, reportError, retryToken])
  useEffect(() => { try { window.localStorage.setItem('reelflow.performance.expanded', String(expanded)) } catch {} }, [expanded])

  const byDay = events.reduce((all, event) => { (all[dayKey(event.at)] ||= []).push(event); return all }, {})
  const selectedEvents = byDay[day] || []
  const start = new Date(Date.UTC(month.getFullYear(), month.getMonth(), 1, 6, 30))
  const offset = (start.getUTCDay() + 6) % 7
  const count = new Date(Date.UTC(month.getFullYear(), month.getMonth() + 1, 0, 6, 30)).getUTCDate()
  const cells = [...Array(offset).fill(null), ...Array.from({ length: count }, (_, index) => new Date(Date.UTC(month.getFullYear(), month.getMonth(), index + 1, 6, 30)))]
  const today = dayKey(new Date())
  const waiting = projects.filter(project => project.status !== 'invalid' && (project.needs_action || (project.planned_at && project.status !== 'posted')))
  const invalid = projects.filter(project => project.status === 'invalid')
  const validProjects = projects.filter(project => project.status !== 'invalid')
  const typedResults = validProjects.flatMap(project => Array.isArray(project.results) ? project.results : [])
  const analyticsReels = Array.isArray(analytics?.reels) ? analytics.reels : []
  const viewEntries = analyticsReels.length ? analyticsReels : typedResults
  const totalViews = analyticsReels.length
    ? analyticsReels.reduce((sum, reel) => sum + (Number(reel.views) || 0), 0)
    : typedResults.reduce((sum, result) => sum + (Number(result.views) || 0), 0)
  const averageViews = viewEntries.length ? Math.round(totalViews / viewEntries.length) : null
  const upcoming = useMemo(() => [...schedule].sort((a, b) => new Date(a.planned_at || 0) - new Date(b.planned_at || 0)), [schedule])
  const countStatus = status => validProjects.filter(project => project.status === status).length
  const summary = [
    ['Reels total', validProjects.length], ['Waiting for you', validProjects.filter(project => project.needs_action).length],
    ['Ready to post', countStatus('video_approved')], ['Scheduled', countStatus('scheduled')], ['Posted', countStatus('posted')],
    ['Total views', viewEntries.length ? totalViews.toLocaleString() : 'no data yet'], ['Average views per reel', averageViews === null ? 'no data yet' : averageViews.toLocaleString()],
  ]

  return <>
    <div className="page-title"><span className="eyebrow">LOCAL CREATOR STUDIO</span><h1 tabIndex="-1">Home</h1></div>
    <div className="home-dashboard"><section className="summary-tiles" aria-label="Workspace summary">{summary.map(([name, value]) => <article className="metric" key={name}><span>{name}</span><strong>{offline ? 'Unavailable offline' : projectsLoading || (name.includes('views') && loading) ? 'Loading' : value}</strong></article>)}</section>
    <div className="home-grid">
      <section className="card project-list projects-area">
        <div className="section-title"><div><span className="eyebrow">YOUR WORK</span><h2>All projects</h2></div><Link className="primary button-link" to={ROUTES.newReel}>+ New reel</Link></div>
        <div className="chips" aria-label="Filter projects">{filters.map(item => <button key={item} className={filter === item ? 'chosen' : ''} aria-pressed={filter === item} onClick={() => setFilter(item)}>{item}</button>)}</div>
        {offline ? <p className="empty">Projects are unavailable while offline.</p> : projectsLoading ? <p className="empty">Loading projects...</p> : projects.filter(visible).some(project => project.status !== 'invalid') ? <div className="cards">{projects.filter(visible).filter(project => project.status !== 'invalid').map(project => <ProjectCard key={project.id} item={project} onClick={() => openProject(project.id)} onMove={moveProject} busy={job.state === 'running'}/>)}</div> : <p className="empty">No projects in this view yet.</p>}
        {!projectsLoading && filter === 'All' && invalid.length > 0 && <details className="invalid-folders"><summary>{invalid.length} folders need attention</summary>{invalid.map(item => <p className="muted" key={item.id}><strong>{item.id}</strong> -- {item.reason || 'Project data is invalid.'}</p>)}</details>}
      </section>
      <aside className="side-column">
        <section className="card waiting-card waiting-area"><div className="section-title"><h2>Waiting for you</h2><span className="count">{waiting.length}</span></div>{offline ? <p className="empty">Approvals are unavailable while offline.</p> : projectsLoading ? <p className="empty">Loading projects...</p> : waiting.map(project => <ProjectCard key={project.id} item={project} onClick={() => openProject(project.id)} onMove={moveProject} busy={job.state === 'running'}/>)}{!offline && !projectsLoading && !waiting.length && <p className="empty">No approvals waiting.</p>}</section>
        <section className="card calendar-card calendar-area" aria-labelledby="calendar-title">
          <div className="section-title"><h2 id="calendar-title">Calendar</h2></div>
          <div className="calendar-heading"><button aria-label="Previous month" onClick={() => setMonth(new Date(month.getFullYear(), month.getMonth() - 1, 1, 12))}>{"\u2039"}</button><b>{monthLabel}</b><button aria-label="Next month" onClick={() => setMonth(new Date(month.getFullYear(), month.getMonth() + 1, 1, 12))}>{"\u203a"}</button><button onClick={() => { setMonth(dateInZone()); setDay(today) }}>Today</button></div>
          {calendarError && !error && !offline && <p className="inline-error" role="alert">{calendarError}</p>}
          {offline ? <p className="empty">Calendar is unavailable while offline.</p> : calendarError ? <p className="empty">Calendar data is unavailable.</p> : calendarLoading ? <p className="empty">Loading calendar...</p> : <><div className="calendar-grid" role="grid" aria-label={monthLabel}>{['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'].map(name => <span className="weekday" role="columnheader" key={name}>{name}</span>)}{cells.map((date, index) => date ? <button key={index} role="gridcell" className={`day-cell ${day === dayKey(date) ? 'selected' : ''} ${today === dayKey(date) ? 'today' : ''}`} aria-label={`${date.getDate()} ${monthLabel.split(' ')[0]}, ${(byDay[dayKey(date)] || []).length} items`} aria-pressed={day === dayKey(date)} onClick={() => setDay(dayKey(date))}><span>{date.getDate()}</span><span className="markers">{(byDay[dayKey(date)] || []).slice(0, 3).map((event, index) => <i key={index} className={`marker marker-${event.kind}`}/>)}</span></button> : <i className="day-blank" key={index} aria-hidden="true"/>)}</div><div className="legend"><span><i className="marker marker-planned"/>Planned</span><span><i className="marker marker-scheduled"/>Instagram</span><span><i className="marker marker-posted"/>Posted</span><span><i className="marker marker-overdue"/>Overdue</span></div><h3 className="agenda-date">{new Intl.DateTimeFormat('en-IN', { timeZone: zone, day: 'numeric', month: 'long' }).format(new Date(`${day}T12:00:00`))}</h3>{!events.length ? <p className="empty">Nothing planned this month.</p> : selectedEvents.length ? selectedEvents.map((event, index) => <button key={`${event.project_id}-${event.kind}-${index}`} className="agenda-item" onClick={() => openProject(event.project_id)}><span>{event.hook}<small>{label(event.kind)} | {new Intl.DateTimeFormat('en-IN', { timeZone: zone, hour: 'numeric', minute: '2-digit' }).format(new Date(event.at))}</small></span><span className={`badge status-${event.status}`}>{label(event.status)}</span></button>) : <p className="empty">Nothing planned for this day.</p>}</>}
        </section>
      </aside>
    </div>
    <section className="card upcoming-card upcoming-area"><div className="section-title"><div><span className="eyebrow">OWNER PLANS</span><h2>Upcoming and overdue</h2></div></div>{offline ? <p className="empty">Schedule is unavailable while offline.</p> : scheduleError ? <p className="empty">Schedule data is unavailable.</p> : scheduleLoading ? <p className="empty">Loading schedule...</p> : upcoming.length ? upcoming.map(item => <article className={`schedule-row ${item.overdue ? 'overdue-row' : ''}`} key={item.id}><button className="schedule-open" onClick={() => openProject(item.id)}><span>{item.planned_at || 'Time not set'}</span><b>{item.hook || item.id}</b><span>{item.overdue ? 'Overdue' : label(item.post_state)}</span></button>{item.overdue && <div className="schedule-actions"><button disabled={busy} onClick={() => perform(item.id, 'post/mark', 'POST', { state: 'posted' })}>Mark posted</button><button disabled={busy} onClick={() => { const planned_at = window.prompt('New planned time in ISO 8601 with offset', item.planned_at); if (planned_at) perform(item.id, 'post', 'PUT', { planned_at }) }}>Reschedule</button></div>}</article>) : <p className="empty">No planned posts yet.</p>}</section>
    <section className="card performance-card performance-area"><button className="performance-toggle" aria-expanded={expanded} onClick={() => setExpanded(value => !value)}><span><span className="eyebrow">OWNER-ENTERED RESULTS</span><strong>Performance</strong></span><span aria-hidden="true">{expanded ? '-' : '+'}</span></button>{expanded && (offline ? <p className="empty">Performance data is unavailable while offline.</p> : analyticsError ? <p className="empty">Performance data is unavailable.</p> : <Analytics data={analytics} loading={loading}/>)}</section></div>
    <div className="sr-only" aria-live="polite" aria-atomic="true">{moveAnnouncement}</div>
  </>
}
