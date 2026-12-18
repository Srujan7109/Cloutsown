import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import { ProjectCard } from './ProjectCard'
import { ROUTES } from '../routeConfig'
import { useAppContext } from './AppContext'

const filters = ['All', 'Needs approval', 'In progress', 'Ready to post', 'Scheduled', 'Posted']
const zone = 'Asia/Kolkata'
const label = value => (value || 'unknown').replaceAll('_', ' ')
const dayKey = value => new Intl.DateTimeFormat('en-CA', { timeZone: zone, year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date(value))
const monthKey = value => `${value.getFullYear()}-${String(value.getMonth() + 1).padStart(2, '0')}`
const dateInZone = () => {
  const parts = new Intl.DateTimeFormat('en-US', { timeZone: zone, year: 'numeric', month: 'numeric', day: 'numeric' }).formatToParts(new Date())
  return new Date(+parts.find(part => part.type === 'year').value, +parts.find(part => part.type === 'month').value - 1, +parts.find(part => part.type === 'day').value, 12)
}

export function HomePage() {
  const { projects, projectsLoading, filter, setFilter, visible, openProject, schedule, loadSchedule, busy, perform, error, offline, reportError, retryToken } = useAppContext()
  const [month, setMonth] = useState(dateInZone)
  const [day, setDay] = useState(dayKey(new Date()))
  const [events, setEvents] = useState([])
  const [calendarError, setCalendarError] = useState('')
  const monthLabel = new Intl.DateTimeFormat('en-IN', { month: 'long', year: 'numeric', timeZone: zone }).format(month)

  useEffect(() => { if (!offline) loadSchedule() }, [loadSchedule, offline, retryToken])
  useEffect(() => {
    if (offline) return undefined
    let current = true
    api.calendar(monthKey(month)).then(items => { if (current) { setEvents(items); setCalendarError('') } })
      .catch(requestError => { if (current) { setCalendarError(requestError.message); reportError(requestError) } })
    return () => { current = false }
  }, [month, offline, reportError, retryToken])

  const byDay = events.reduce((all, event) => { (all[dayKey(event.at)] ||= []).push(event); return all }, {})
  const selectedEvents = byDay[day] || []
  const start = new Date(Date.UTC(month.getFullYear(), month.getMonth(), 1, 6, 30))
  const offset = (start.getUTCDay() + 6) % 7
  const count = new Date(Date.UTC(month.getFullYear(), month.getMonth() + 1, 0, 6, 30)).getUTCDate()
  const cells = [...Array(offset).fill(null), ...Array.from({ length: count }, (_, index) => new Date(Date.UTC(month.getFullYear(), month.getMonth(), index + 1, 6, 30)))]
  const today = dayKey(new Date())
  const waiting = projects.filter(project => project.needs_action || (project.planned_at && project.status !== 'posted'))

  return <>
    <div className="page-title"><span className="eyebrow">LOCAL CREATOR STUDIO</span><h1 tabIndex="-1">Home</h1></div>
    <div className="home-grid">
      <section className="card project-list">
        <div className="section-title"><div><span className="eyebrow">YOUR WORK</span><h2>All projects</h2></div><Link className="primary button-link" to={ROUTES.newReel}>＋ New reel</Link></div>
        <div className="chips" aria-label="Filter projects">{filters.map(item => <button key={item} className={filter === item ? 'chosen' : ''} aria-pressed={filter === item} onClick={() => setFilter(item)}>{item}</button>)}</div>
        {projectsLoading && <p className="empty">Loading projects…</p>}
        {!projectsLoading && projects.filter(visible).length
          ? <div className="cards">{projects.filter(visible).map(project => <ProjectCard key={project.id} item={project} onClick={() => openProject(project.id)}/>)}</div>
          : !projectsLoading && <p className="empty">No projects in this view yet.</p>}
      </section>
      <aside className="side-column">
        <section className="card calendar-card" aria-labelledby="calendar-title">
          <div className="section-title"><h2 id="calendar-title">Calendar</h2></div>
          <div className="calendar-heading"><button aria-label="Previous month" onClick={() => setMonth(new Date(month.getFullYear(), month.getMonth() - 1, 1, 12))}>‹</button><b>{monthLabel}</b><button aria-label="Next month" onClick={() => setMonth(new Date(month.getFullYear(), month.getMonth() + 1, 1, 12))}>›</button><button onClick={() => { setMonth(dateInZone()); setDay(today) }}>Today</button></div>
          {calendarError && !error && !offline && <p className="inline-error" role="alert">{calendarError}</p>}
          <div className="calendar-grid" role="grid" aria-label={monthLabel}>
            {['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'].map(name => <span className="weekday" role="columnheader" key={name}>{name}</span>)}
            {cells.map((date, index) => date
              ? <button key={index} role="gridcell" className={`day-cell ${day === dayKey(date) ? 'selected' : ''} ${today === dayKey(date) ? 'today' : ''}`} aria-label={`${date.getDate()} ${monthLabel.split(' ')[0]}, ${(byDay[dayKey(date)] || []).length} items`} aria-pressed={day === dayKey(date)} onClick={() => setDay(dayKey(date))}>
                  <span>{date.getDate()}</span><span className="markers">{(byDay[dayKey(date)] || []).slice(0, 3).map((event, index) => <i key={index} className={`marker marker-${event.kind}`}/>)}{(byDay[dayKey(date)] || []).length > 3 && <small>+{byDay[dayKey(date)].length - 3}</small>}</span>
                </button>
              : <i className="day-blank" key={index} aria-hidden="true"/>)}
          </div>
          <div className="legend"><span><i className="marker marker-planned"/>Planned</span><span><i className="marker marker-scheduled"/>Instagram</span><span><i className="marker marker-posted"/>Posted</span><span><i className="marker marker-overdue"/>Overdue</span></div>
          <h3 className="agenda-date">{new Intl.DateTimeFormat('en-IN', { timeZone: zone, day: 'numeric', month: 'long' }).format(new Date(`${day}T12:00:00`))}</h3>
          {!events.length ? <p className="empty">Nothing planned this month.</p>
            : selectedEvents.length ? selectedEvents.map((event, index) => <button key={`${event.project_id}-${event.kind}-${index}`} className="agenda-item" onClick={() => openProject(event.project_id)}>
              <span>{event.hook}<small>{label(event.kind)} · {new Intl.DateTimeFormat('en-IN', { timeZone: zone, hour: 'numeric', minute: '2-digit' }).format(new Date(event.at))}</small></span><span className={`badge status-${event.status}`}>{label(event.status)}</span>
            </button>) : <p className="empty">Nothing planned for this day.</p>}
        </section>
        <section className="card waiting-card"><div className="section-title"><h2>Waiting for you</h2><span className="count">{waiting.length}</span></div>
          {waiting.map(project => <ProjectCard key={project.id} item={project} onClick={() => openProject(project.id)}/>)}{!waiting.length && <p className="empty">No approvals waiting.</p>}
          {schedule.filter(item => item.overdue).map(item => <article className="overdue" key={item.id}><b>{item.hook || item.id}</b><span>Planned time passed. Did you post it?</span><button disabled={busy} onClick={() => perform(item.id, 'post/mark', 'POST', { state: 'posted' })}>Mark posted</button><button disabled={busy} onClick={() => { const planned_at = window.prompt('New planned time in ISO 8601 with offset', item.planned_at); if (planned_at) perform(item.id, 'post', 'PUT', { planned_at }) }}>Reschedule</button></article>)}
        </section>
      </aside>
    </div>
  </>
}
