import { useEffect, useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api'
import { projectPath } from '../paths'
import { boardColumns } from './boardConfig'
import './board.css'

const zone = 'Asia/Kolkata'
const timeLabel = value => value ? new Intl.DateTimeFormat('en-IN', { timeZone: zone, dateStyle: 'medium', timeStyle: 'short' }).format(new Date(value)) : ''

export function Board({ projects, projectsLoading, offline, error }) {
  const navigate = useNavigate()
  const [ideas, setIdeas] = useState([])
  const [collapsed, setCollapsed] = useState(() => {
    try { return window.localStorage.getItem('studio-board-collapsed') === 'true' } catch { return false }
  })
  const [openColumn, setOpenColumn] = useState(null)
  useEffect(() => {
    let active = true
    api.ideas().then(data => { if (active) setIdeas(Array.isArray(data) ? data : data.ideas || []) }).catch(() => {})
    return () => { active = false }
  }, [])
  useEffect(() => {
    if (openColumn === null) setOpenColumn(boardColumns.find(column => column.id !== 'ideas' && projects.some(project => column.statuses.includes(project.status)))?.id || 'ideas')
  }, [openColumn, projects])
  const columns = useMemo(() => boardColumns.map(column => ({ ...column, items: column.id === 'ideas' ? ideas : projects.filter(project => column.statuses.includes(project.status)) })), [ideas, projects])
  function toggle() {
    setCollapsed(value => {
      const next = !value
      try { window.localStorage.setItem('studio-board-collapsed', String(next)) } catch {}
      return next
    })
  }
  return <section className="board card" aria-label="Production board">
    <div className="board-heading"><div><span className="eyebrow">READ ONLY OVERVIEW</span><h2>Production board</h2></div><button aria-expanded={!collapsed} onClick={toggle}>{collapsed ? 'Expand board' : 'Collapse board'}</button></div>
    {!collapsed && <>
      {offline && <p className="error board-offline" role="status">Can't reach the Cloutsown backend. Start it from the backend folder: python -m uvicorn api.main:app --reload --port 8000</p>}
      {error && !offline && <p className="inline-error" role="status">Project data could not be refreshed.</p>}
      <div className="board-row" role="region" tabIndex="0" aria-label="Production board columns">
        {columns.map(column => <section className={`board-column ${openColumn === column.id ? 'is-open' : ''}`} key={column.id}>
          <button className="board-column-heading" aria-expanded={openColumn === column.id} onClick={() => setOpenColumn(openColumn === column.id ? '' : column.id)}><span><strong>{column.title}</strong><small>{column.hint}</small></span><span className="count">{column.items.length}</span></button>
          <div className="board-column-content">{column.items.length ? column.items.map((item, index) => {
            const isIdea = column.id === 'ideas'
            const title = item.hook || item.idea || item.title || item.id || 'Untitled idea'
            const status = item.status || 'idea'
            return <button className="board-item" key={item.id || `${item.idea}-${index}`} onClick={() => !isIdea && navigate(projectPath(item.id))} disabled={isIdea}>
              <strong>{title}</strong><span className="badge">{item.genre || 'Story'}</span><span className={`badge status-${status}`}>{status.replaceAll('_', ' ')}</span>
              {(item.planned_at || item.instagram_scheduled_at) && <span className="muted">{timeLabel(item.instagram_scheduled_at || item.planned_at)}{item.overdue && <b className="status-overdue"> Overdue</b>}</span>}
              {item.latest_results?.views !== undefined && <span className="muted">Latest views: {Number(item.latest_results.views).toLocaleString()}</span>}
            </button>
          }) : <p className="empty">{projectsLoading && column.id !== 'ideas' ? 'Loading projects...' : column.id === 'ideas' ? 'No saved ideas yet.' : 'Nothing here yet.'}</p>}</div>
        </section>)}
      </div>
    </>}
  </section>
}
