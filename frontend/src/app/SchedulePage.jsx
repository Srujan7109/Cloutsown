import { useEffect } from 'react'
import { useAppContext } from './AppContext'

const label = value => (value || 'unknown').replaceAll('_', ' ')

export function SchedulePage() {
  const { schedule, scheduleError, loadSchedule, openProject, error, offline, retryToken } = useAppContext()
  useEffect(() => { if (!offline) loadSchedule() }, [loadSchedule, offline, retryToken])
  return <><div className="page-title"><span className="eyebrow">OWNER PLANS</span><h1 tabIndex="-1">Schedule</h1></div>
    <section className="card schedule-list">{scheduleError && !error && !offline && <p className="inline-error" role="alert">{scheduleError}</p>}
      {schedule.length ? schedule.map(item => <button className="schedule-row" key={item.id} onClick={() => openProject(item.id)}><span>{item.planned_at}</span><b>{item.hook || item.id}</b><span>{item.overdue ? 'Overdue' : label(item.post_state)}</span></button>) : <p className="empty">No planned posts yet.</p>}
    </section>
  </>
}
