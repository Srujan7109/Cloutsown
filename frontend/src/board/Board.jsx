import { useEffect, useMemo, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api'
import { projectPath } from '../paths'
import { boardColumns } from './boardConfig'
import { getLegalMoves } from './moves'
import { performMove } from './moveActions'
import './board.css'

const zone = 'Asia/Kolkata'
const timeLabel = value => value ? new Intl.DateTimeFormat('en-IN', { timeZone: zone, dateStyle: 'medium', timeStyle: 'short' }).format(new Date(value)) : ''
const stationLabel = value => (value || 'unknown').replaceAll('_', ' ')

export function Board({ projects, projectsLoading, offline, error, job = { state: 'idle' }, schedule = [], perform, provider = 'gemini', refresh = () => {} }) {
  const navigate = useNavigate()
  const [ideas, setIdeas] = useState([])
  const [collapsed, setCollapsed] = useState(() => {
    try { return window.localStorage.getItem('studio-board-collapsed') === 'true' } catch { return false }
  })
  const [openColumn, setOpenColumn] = useState(null)
  const [search, setSearch] = useState('')
  const [account, setAccount] = useState('')
  const [genre, setGenre] = useState('')
  const [sort, setSort] = useState('newest')
  const [dragged, setDragged] = useState(null)
  const [notice, setNotice] = useState('')
  const [dragEnabled, setDragEnabled] = useState(() => window.matchMedia('(min-width: 768px)').matches)
  const [ideaForm, setIdeaForm] = useState({ genre: '', idea: '', summary: '' })
  const [ideaBusy, setIdeaBusy] = useState(false)
  const [failedIdea, setFailedIdea] = useState('')
  const previousJob = useRef(job.state)
  useEffect(() => {
    const query = window.matchMedia('(min-width: 768px)')
    const update = () => setDragEnabled(query.matches)
    query.addEventListener('change', update)
    return () => query.removeEventListener('change', update)
  }, [])
  useEffect(() => {
    const saved = event => { setNotice(event.detail || 'Idea saved to the board.'); reloadIdeas() }
    window.addEventListener('board-ideas-refresh', saved)
    return () => window.removeEventListener('board-ideas-refresh', saved)
  }, [])
  useEffect(() => {
    if (previousJob.current === 'running' && job.state !== 'running') {
      refresh(); reloadIdeas()
      if (job.state === 'failed' && failedIdea) setNotice(`Idea start failed: ${job.error || 'the job failed'}`)
      setFailedIdea('')
    }
    previousJob.current = job.state
  }, [job, failedIdea])
  async function reloadIdeas() {
    const value = await api.ideas()
    setIdeas(Array.isArray(value) ? value : value.ideas || [])
  }
  async function saveIdea(event) {
    event.preventDefault(); setIdeaBusy(true)
    try { await api.createIdea(ideaForm); setIdeaForm({ genre: '', idea: '', summary: '' }); await reloadIdeas(); setNotice('Idea saved to the board.') }
    catch (requestError) { setNotice(`Could not save idea: ${requestError.message}`) }
    finally { setIdeaBusy(false) }
  }
  async function editIdea(item) {
    const idea = window.prompt('Edit idea', item.idea || ''); if (idea === null) return
    const genre = window.prompt('Edit genre', item.genre || ''); if (genre === null) return
    const summary = window.prompt('Edit summary', item.summary || ''); if (summary === null) return
    try { await api.updateIdea(item.id, { genre, idea, summary, account: item.account || 'stories', source: item.source || 'manual' }); await reloadIdeas(); setNotice('Idea updated.') }
    catch (requestError) { setNotice(`Could not update idea: ${requestError.message}`) }
  }
  async function removeIdea(item) {
    if (!window.confirm(`Delete "${item.idea}"?`)) return
    try { await api.deleteIdea(item.id); await reloadIdeas(); setNotice('Idea deleted.') }
    catch (requestError) { setNotice(`Could not delete idea: ${requestError.message}`) }
  }
  async function startIdea(item) {
    setFailedIdea(item.id); setNotice(`Starting ${item.idea}...`)
    try { await api.startIdea(item.id, provider); await refresh(); await reloadIdeas(); setNotice(`Started ${item.idea}. The job is running.`) }
    catch (requestError) { setNotice(`Could not start idea: ${requestError.message}`) }
  }
  useEffect(() => {
    if (!dragged) return undefined
    const refuseOutside = event => {
      if (event.target.closest?.('.board-column')) return
      event.preventDefault()
      const moves = getLegalMoves(dragged.status)
      setNotice(moves.reason || 'That is not a legal destination. The card stayed in its column.')
      setDragged(null)
    }
    window.addEventListener('drop', refuseOutside)
    return () => window.removeEventListener('drop', refuseOutside)
  }, [dragged])
  useEffect(() => {
    let active = true
    api.ideas().then(data => { if (active) setIdeas(Array.isArray(data) ? data : data.ideas || []) }).catch(() => {})
    return () => { active = false }
  }, [])
  useEffect(() => {
    if (openColumn === null) setOpenColumn(boardColumns.find(column => column.id !== 'ideas' && projects.some(project => column.statuses.includes(project.status)))?.id || 'ideas')
  }, [openColumn, projects])
  const accounts = useMemo(() => [...new Set(projects.map(project => project.account).filter(Boolean))].sort(), [projects])
  const genres = useMemo(() => [...new Set([...projects, ...ideas].map(item => item.genre).filter(Boolean))].sort(), [projects, ideas])
  const matches = item => (!search || [item.hook, item.idea, item.genre].some(value => value?.toLowerCase().includes(search.toLowerCase()))) && (!account || item.account === account) && (!genre || item.genre === genre)
  const filteredIdeas = useMemo(() => ideas.filter(matches), [ideas, search, account, genre])
  const filteredProjects = useMemo(() => projects.filter(matches).sort((a, b) => {
    if (sort === 'planned') return new Date(a.planned_at || a.instagram_scheduled_at || 8640000000000000) - new Date(b.planned_at || b.instagram_scheduled_at || 8640000000000000)
    const order = new Date(b.created_at || 0) - new Date(a.created_at || 0)
    return sort === 'oldest' ? -order : order
  }), [projects, search, account, genre, sort])
  const columns = useMemo(() => boardColumns.map(column => ({ ...column, items: column.id === 'ideas' ? filteredIdeas : filteredProjects.filter(project => column.statuses.includes(project.status)) })), [filteredIdeas, filteredProjects])
  const overdue = schedule.filter(item => item.overdue)
  const invalidCount = projects.filter(item => item.status === 'invalid').length
  const failed = job.state === 'failed'
  const legalTargets = dragged ? getLegalMoves(dragged.status).targets : []
  function toggle() {
    setCollapsed(value => {
      const next = !value
      try { window.localStorage.setItem('studio-board-collapsed', String(next)) } catch {}
      return next
    })
  }
  function dragStart(event, item) {
    if (window.matchMedia('(max-width: 767px)').matches || item.status === 'script_approved' || item.status === 'voice_done' || item.status === 'captions_done') { event.preventDefault(); return }
    setDragged(item)
    event.dataTransfer.effectAllowed = 'move'
    event.dataTransfer.setData('text/plain', item.id)
  }
  function drop(event, target) {
    event.preventDefault()
    if (!dragged) return
    const moves = getLegalMoves(dragged.status)
    if (!moves.targets.includes(target)) setNotice(moves.reason || `That card cannot move to ${target.replaceAll('_', ' ')}.`)
    else performMove(dragged, target, perform).then(message => message && setNotice(message))
    setDragged(null)
  }
  return <section className="board card" aria-label="Production board">
    <div className="board-heading"><div><span className="eyebrow">READ ONLY OVERVIEW</span><h2>Production board</h2></div><button aria-expanded={!collapsed} onClick={toggle}>{collapsed ? 'Expand board' : 'Collapse board'}</button></div>
    {!collapsed && <>
      <div className="board-controls"><label>Search<input type="search" value={search} onChange={event => setSearch(event.target.value)} placeholder="Hook, idea or genre"/></label><label>Account<select value={account} onChange={event => setAccount(event.target.value)}><option value="">All accounts</option>{accounts.map(value => <option key={value}>{value}</option>)}</select></label><label>Genre<select value={genre} onChange={event => setGenre(event.target.value)}><option value="">All genres</option>{genres.map(value => <option key={value}>{value}</option>)}</select></label><label>Sort<select value={sort} onChange={event => setSort(event.target.value)}><option value="newest">Newest</option><option value="oldest">Oldest</option><option value="planned">Planned time</option></select></label></div>
      {(failed || overdue.length || invalidCount) ? <aside className="board-attention" aria-label="Needs attention"><strong>Needs attention</strong>{failed && <div><span>{stationLabel(job.failed_station)} failed: {job.error}</span><button onClick={() => perform(job.project, job.action === 'script_regenerate' ? 'script/regenerate' : job.action === 'video_rerender' ? 'video/rerender' : 'advance')}>Retry</button></div>}{overdue.length > 0 && <button onClick={() => navigate(projectPath(overdue[0].id))}>{overdue.length} overdue planned {overdue.length === 1 ? 'post' : 'posts'}: open first</button>}{invalidCount > 0 && <span>{invalidCount} invalid project {invalidCount === 1 ? 'folder' : 'folders'}</span>}</aside> : null}
      {offline && <p className="error board-offline" role="status">Can't reach the Cloutsown backend. Start it from the backend folder: python -m uvicorn api.main:app --reload --port 8000</p>}
      {error && !offline && <p className="inline-error" role="status">Project data could not be refreshed.</p>}
      <p className="board-notice" role="status" aria-live="polite">{notice}</p>
      <form className="board-add-idea" onSubmit={saveIdea}><strong>Add idea</strong><label>Genre<input required value={ideaForm.genre} onChange={event => setIdeaForm({ ...ideaForm, genre: event.target.value })}/></label><label>Idea<textarea required value={ideaForm.idea} onChange={event => setIdeaForm({ ...ideaForm, idea: event.target.value })}/></label><label>Summary (optional)<textarea value={ideaForm.summary} onChange={event => setIdeaForm({ ...ideaForm, summary: event.target.value })}/></label><button disabled={ideaBusy}>{ideaBusy ? 'Saving...' : 'Add idea'}</button></form>
      <div className="board-row" role="region" tabIndex="0" aria-label="Production board columns">
        {columns.map(column => <section className={`board-column ${openColumn === column.id ? 'is-open' : ''} ${dragged && legalTargets.includes(column.id) ? 'drop-legal' : ''}`} key={column.id} onDragOver={event => { if (dragged) event.preventDefault() }} onDrop={event => drop(event, column.id)}>
          <button className="board-column-heading" aria-expanded={openColumn === column.id} onClick={() => setOpenColumn(openColumn === column.id ? '' : column.id)}><span><strong>{column.title}</strong><small>{column.hint}</small></span><span className="count">{column.items.length}</span></button>
          <div className="board-column-content">{column.items.length ? column.items.map((item, index) => {
            const isIdea = column.id === 'ideas'
            const title = item.hook || item.idea || item.title || item.id || 'Untitled idea'
            const status = item.status || 'idea'
            const running = job.state === 'running' && job.project === item.id
            const building = column.id === 'building'
            return <article className="board-card-wrap" key={item.id || `${item.idea}-${index}`}>
              <button className="board-item" draggable={dragEnabled && !isIdea && !building} onDragStart={event => dragStart(event, item)} onDragEnd={() => setDragged(null)} onClick={() => !isIdea && navigate(projectPath(item.id))} disabled={isIdea}>
                <strong>{title}</strong><span className="badge">{item.genre || 'Story'}</span><span className={`badge status-${status}`}>{status.replaceAll('_', ' ')}</span>
                {(item.planned_at || item.instagram_scheduled_at) && <span className="muted">{timeLabel(item.instagram_scheduled_at || item.planned_at)}{item.overdue && <b className="status-overdue"> Overdue</b>}</span>}
                {item.latest_results?.views !== undefined && <span className="muted">Latest views: {Number(item.latest_results.views).toLocaleString()}</span>}
                {building && <span className={`board-stepper ${running ? 'is-running' : ''}`} aria-label={`Voice, captions, video${running ? ', production running' : ''}`}><i>Voice</i><i>Captions</i><i>Video</i></span>}
              </button>
              {!isIdea && <details className="board-move"><summary>Move to...</summary>{getLegalMoves(item.status).targets.map(target => <button key={target} onClick={() => performMove(item, target, perform).then(message => message && setNotice(message))}>{target === 'undo' ? `Undo to ${item.status === 'posted' ? 'Scheduled' : 'Ready'}` : `Move to ${target.replaceAll('_', ' ')}`}</button>)}{!getLegalMoves(item.status).targets.length && <span>{getLegalMoves(item.status).reason || 'No legal moves available.'}</span>}</details>}
              {isIdea && <div className="idea-actions"><button onClick={() => startIdea(item)}>Start</button><button onClick={() => editIdea(item)}>Edit</button><button onClick={() => removeIdea(item)}>Delete</button></div>}
            </article>
          }) : <p className="empty">{projectsLoading && column.id !== 'ideas' ? 'Loading projects...' : column.id === 'ideas' ? 'No saved ideas yet.' : 'Nothing here yet.'}</p>}</div>
        </section>)}
      </div>
    </>}
  </section>
}
