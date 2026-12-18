import { useEffect, useRef, useState } from 'react'
import { useLocation, useNavigate, useParams } from 'react-router-dom'
import { api } from '../api'
import { Analytics, ProjectCard, ProjectPanel, Provider } from '../App'
import { ROUTES } from '../routes'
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
  const { projects, projectsLoading, filter, setFilter, visible, openProject, schedule, loadSchedule, busy, perform } = useAppContext()
  const [month, setMonth] = useState(dateInZone)
  const [day, setDay] = useState(dayKey(new Date()))
  const [events, setEvents] = useState([])
  const [calendarError, setCalendarError] = useState('')
  const monthLabel = new Intl.DateTimeFormat('en-IN', { month: 'long', year: 'numeric', timeZone: zone }).format(month)

  useEffect(() => { loadSchedule() }, [loadSchedule])
  useEffect(() => {
    let current = true
    api.calendar(monthKey(month)).then(items => { if (current) { setEvents(items); setCalendarError('') } })
      .catch(error => { if (current) setCalendarError(error.message) })
    return () => { current = false }
  }, [month])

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
        <div className="section-title"><div><span className="eyebrow">YOUR WORK</span><h2>All projects</h2></div>
          <Link className="primary button-link" to={ROUTES.newReel}>＋ New reel</Link>
        </div>
        <div className="chips" aria-label="Filter projects">{filters.map(item => <button key={item} className={filter === item ? 'chosen' : ''} aria-pressed={filter === item} onClick={() => setFilter(item)}>{item}</button>)}</div>
        {projectsLoading && <p className="empty">Loading projects…</p>}
        {!projectsLoading && projects.filter(visible).length
          ? <div className="cards">{projects.filter(visible).map(project => <ProjectCard key={project.id} item={project} onClick={() => openProject(project.id)}/>)}</div>
          : !projectsLoading && <p className="empty">No projects in this view yet.</p>}
      </section>
      <aside className="side-column">
        <section className="card calendar-card" aria-labelledby="calendar-title">
          <div className="section-title"><h2 id="calendar-title">Calendar</h2></div>
          <div className="calendar-heading">
            <button aria-label="Previous month" onClick={() => setMonth(new Date(month.getFullYear(), month.getMonth() - 1, 1, 12))}>‹</button>
            <b>{monthLabel}</b>
            <button aria-label="Next month" onClick={() => setMonth(new Date(month.getFullYear(), month.getMonth() + 1, 1, 12))}>›</button>
            <button onClick={() => { setMonth(dateInZone()); setDay(today) }}>Today</button>
          </div>
          {calendarError && <p className="inline-error" role="alert">{calendarError}</p>}
          <div className="calendar-grid" role="grid" aria-label={monthLabel}>
            {['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'].map(name => <span className="weekday" role="columnheader" key={name}>{name}</span>)}
            {cells.map((date, index) => date
              ? <button key={index} role="gridcell" className={`day-cell ${day === dayKey(date) ? 'selected' : ''} ${today === dayKey(date) ? 'today' : ''}`}
                  aria-label={`${date.getDate()} ${monthLabel.split(' ')[0]}, ${(byDay[dayKey(date)] || []).length} items`}
                  aria-pressed={day === dayKey(date)} onClick={() => setDay(dayKey(date))}>
                  <span>{date.getDate()}</span><span className="markers">{(byDay[dayKey(date)] || []).slice(0, 3).map((event, markerIndex) => <i key={markerIndex} className={`marker marker-${event.kind}`}/>)}{(byDay[dayKey(date)] || []).length > 3 && <small>+{byDay[dayKey(date)].length - 3}</small>}</span>
                </button>
              : <i className="day-blank" key={index} aria-hidden="true"/>)}
          </div>
          <div className="legend"><span><i className="marker marker-planned"/>Planned</span><span><i className="marker marker-scheduled"/>Instagram</span><span><i className="marker marker-posted"/>Posted</span><span><i className="marker marker-overdue"/>Overdue</span></div>
          <h3 className="agenda-date">{new Intl.DateTimeFormat('en-IN', { timeZone: zone, day: 'numeric', month: 'long' }).format(new Date(`${day}T12:00:00`))}</h3>
          {!events.length ? <p className="empty">Nothing planned this month.</p>
            : selectedEvents.length ? selectedEvents.map((event, index) => <button key={`${event.project_id}-${event.kind}-${index}`} className="agenda-item" onClick={() => openProject(event.project_id)}>
              <span>{event.hook}<small>{label(event.kind)} · {new Intl.DateTimeFormat('en-IN', { timeZone: zone, hour: 'numeric', minute: '2-digit' }).format(new Date(event.at))}</small></span>
              <span className={`badge status-${event.status}`}>{label(event.status)}</span>
            </button>) : <p className="empty">Nothing planned for this day.</p>}
        </section>
        <section className="card waiting-card">
          <div className="section-title"><h2>Waiting for you</h2><span className="count">{waiting.length}</span></div>
          {waiting.map(project => <ProjectCard key={project.id} item={project} onClick={() => openProject(project.id)}/>)}
          {!waiting.length && <p className="empty">No approvals waiting.</p>}
          {schedule.filter(item => item.overdue).map(item => <article className="overdue" key={item.id}>
            <b>{item.hook || item.id}</b><span>Planned time passed. Did you post it?</span>
            <button disabled={busy} onClick={() => perform(item.id, 'post/mark', 'POST', { state: 'posted' })}>Mark posted</button>
            <button disabled={busy} onClick={() => { const planned_at = window.prompt('New planned time in ISO 8601 with offset', item.planned_at); if (planned_at) perform(item.id, 'post', 'PUT', { planned_at }) }}>Reschedule</button>
          </article>)}
        </section>
      </aside>
    </div>
  </>
}

export function NewReelPage() {
  const { health, provider, setProvider, form, setForm, createReel, busy, ideaLoading, ideaError, suggestions,
    suggestionsError, suggestionLoading, makeSuggestions, loadSavedSuggestions, projects, projectsLoading, openProject } = useAppContext()
  const ideaHeading = useRef(null)
  const recent = projects.filter(project => project.status !== 'invalid' && project.status !== 'posted')
    .sort((a, b) => (b.created_at || '').localeCompare(a.created_at || '')).slice(0, 5)

  useEffect(() => { loadSavedSuggestions() }, [loadSavedSuggestions])
  function useIdea(idea) {
    setForm({ genre: idea.genre, idea: idea.idea, summary: '' })
    requestAnimationFrame(() => ideaHeading.current?.focus())
  }

  return <>
    <div className="page-title"><span className="eyebrow">CREATE AND ORGANISE</span><h1 tabIndex="-1">New reel</h1></div>
    <div className="new-grid">
      <section className="card workflow-card"><span className="eyebrow">START WITH A STORY</span><h2 ref={ideaHeading} tabIndex="-1">Idea</h2>
        <p className="card-description">Turn your idea into a script and run it to approval.</p>
        {ideaError && <p className="inline-error" role="alert">{ideaError}</p>}
        <form onSubmit={createReel}>
          <label>Genre<input required value={form.genre} onChange={event => setForm({ ...form, genre: event.target.value })} placeholder="Mystery"/></label>
          <label>Idea<textarea required value={form.idea} onChange={event => setForm({ ...form, idea: event.target.value })} placeholder="A voice message arrives from tomorrow…"/></label>
          <label>Summary <span className="muted">optional</span><textarea value={form.summary} onChange={event => setForm({ ...form, summary: event.target.value })}/></label>
          <p className="muted">{provider === 'gemini' ? 'Gemini' : 'Groq'} · {health?.models?.[provider] || 'model unavailable'}</p>
          <button className="primary" disabled={busy || ideaLoading}>{ideaLoading ? 'Creating…' : 'Create script and run to approval'}</button>
        </form>
      </section>
      <section className="card workflow-card"><span className="eyebrow">FRESH STARTS</span><h2>Suggestions</h2>
        <p className="card-description">Fresh story ideas based on recent genres and hooks.</p>
        {suggestionsError && <p className="inline-error" role="alert">{suggestionsError}</p>}
        <button className="primary" disabled={busy || suggestionLoading} onClick={makeSuggestions}>{suggestionLoading ? 'Generating…' : 'Generate 5 ideas'}</button>
        {suggestions?.generated_at && <p className="muted">Generated {suggestions.generated_at}</p>}
        {suggestions?.ideas?.length ? <div className="suggestions">{suggestions.ideas.map((idea, index) => <article className="idea-card" key={`${idea.idea}-${index}`}>
          <span className="eyebrow">{idea.genre}</span><p>{idea.idea}</p><button disabled={busy} onClick={() => useIdea(idea)}>Use this idea</button>
        </article>)}</div> : !suggestionLoading && <p className="empty">No ideas generated yet.</p>}
      </section>
      <section className="card workflow-card"><span className="eyebrow">MODEL</span><h2>Writing engine</h2><p className="card-description">Choose the model for ideas and suggestions.</p><Provider value={provider} setValue={setProvider} models={health?.models}/></section>
      <section className="card workflow-card"><span className="eyebrow">LOCAL SETUP</span><h2>Ready check</h2><p className="card-description">Tools and media found in this workspace.</p>
        {health ? <div className="ready-list"><span>{health.ffmpeg ? '✓' : '○'} FFmpeg</span><span>{health.ffprobe ? '✓' : '○'} ffprobe</span><span>{health.gemini_key ? '✓' : '○'} Gemini key</span><span>{health.groq_key ? '✓' : '○'} Groq key</span><span>Gameplay clips: {health.gameplay_clips ?? 0}</span><span>Music tracks: {health.music_tracks ?? 0} {!health.music_tracks && '(optional)'}</span></div> : <p className="empty">Checking tools…</p>}
      </section>
      <section className="card workflow-card"><span className="eyebrow">YOUR PIPELINE</span><h2>In progress</h2><p className="card-description">Your five most recent projects that are not posted.</p>
        {projectsLoading ? <p className="empty">Loading projects…</p> : recent.map(project => <div className="progress-row" key={project.id}>
          <span>{project.hook || project.idea || project.id}</span><span className={`badge status-${project.status}`}>{label(project.status)}</span><button onClick={() => openProject(project.id)}>Open</button>
        </div>)}
        {!projectsLoading && !recent.length && <p className="empty">Nothing in progress.</p>}
      </section>
      <section className="card workflow-card disabled-card" aria-disabled="true"><span className="eyebrow">PLANNED</span><h2>Your own video <small>Coming soon</small></h2><p>Edit your own footage for the tech account. Planned for a later step.</p></section>
    </div>
  </>
}

export function ProjectPage() {
  const { id } = useParams()
  const { projectDetail, projectError, projectLoading, loadProject, busy, editing, setEditing, saveScript, perform, job } = useAppContext()
  const location = useLocation()
  const navigate = useNavigate()
  const returnTo = location.state?.from || ROUTES.home
  const close = () => navigate(returnTo, { replace: true })

  useEffect(() => { loadProject(id) }, [id, loadProject])
  useEffect(() => {
    const onKeyDown = event => { if (event.key === 'Escape') close() }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [returnTo])

  return <div className="overlay" onMouseDown={event => { if (event.target === event.currentTarget) close() }}>
    <section id="project-panel" className="panel" role="dialog" aria-modal="true" aria-label="Project details">
      <button className="close" aria-label="Close project" onClick={close}>×</button>
      {projectLoading && <p className="empty">Loading project…</p>}
      {!projectLoading && (projectError?.status === 404 || projectDetail?.status === 'invalid') && <div className="project-not-found">
        <p className="eyebrow">PROJECT NOT FOUND</p><h2 tabIndex="-1">This project isn’t available.</h2><p>It may have been moved or its project files are invalid.</p><button onClick={close}>Back to the studio</button>
      </div>}
      {!projectLoading && projectDetail && projectDetail.status !== 'invalid' && <ProjectPanel detail={projectDetail} busy={busy} editing={editing} setEditing={setEditing} onEdit={saveScript} onAction={perform} job={job}/>}
    </section>
  </div>
}

export function SchedulePage() {
  const { schedule, scheduleError, loadSchedule, openProject } = useAppContext()
  useEffect(() => { loadSchedule() }, [loadSchedule])
  return <><div className="page-title"><span className="eyebrow">OWNER PLANS</span><h1 tabIndex="-1">Schedule</h1></div>
    <section className="card schedule-list">{scheduleError && <p className="inline-error" role="alert">{scheduleError}</p>}
      {schedule.length ? schedule.map(item => <button className="schedule-row" key={item.id} onClick={() => openProject(item.id)}>
        <span>{item.planned_at}</span><b>{item.hook || item.id}</b><span>{item.overdue ? 'Overdue' : label(item.post_state)}</span>
      </button>) : <p className="empty">No planned posts yet.</p>}
    </section>
  </>
}

export function AnalyticsPage() {
  const { analytics, analyticsError, loading, loadAnalytics } = useAppContext()
  useEffect(() => { loadAnalytics() }, [loadAnalytics])
  return <><div className="page-title"><span className="eyebrow">OWNER-ENTERED RESULTS</span><h1 tabIndex="-1">Analytics</h1></div>
    {analyticsError && <p className="inline-error" role="alert">{analyticsError}</p>}<Analytics data={analytics} loading={loading}/>
  </>
}
