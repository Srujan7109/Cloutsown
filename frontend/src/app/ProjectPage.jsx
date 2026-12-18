import { useEffect } from 'react'
import { useLocation, useNavigate, useParams } from 'react-router-dom'
import { ProjectPanel } from './ProjectPanel'
import { ROUTES } from '../routeConfig'
import { useAppContext } from './AppContext'

export function ProjectPage() {
  const { id } = useParams()
  const { projectDetail, projectError, projectLoading, loadProject, busy, editing, setEditing, saveScript, perform, job, offline, retryToken } = useAppContext()
  const location = useLocation()
  const navigate = useNavigate()
  const returnTo = location.state?.from || ROUTES.home
  const close = () => navigate(returnTo, { replace: true })

  useEffect(() => { if (!offline) loadProject(id) }, [id, loadProject, offline, retryToken])
  useEffect(() => {
    const onKeyDown = event => { if (event.key === 'Escape') close() }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [returnTo])

  return <div className="overlay" onMouseDown={event => { if (event.target === event.currentTarget) close() }}>
    <section id="project-panel" className="panel" role="dialog" aria-modal="true" aria-label="Project details">
      <button className="close" aria-label="Close project" onClick={close}>×</button>
      {projectLoading && <p className="empty">Loading project…</p>}
      {!projectLoading && (projectError?.status === 404 || projectDetail?.status === 'invalid') && <div className="project-not-found"><p className="eyebrow">PROJECT NOT FOUND</p><h2 tabIndex="-1">This project isn’t available.</h2><p>It may have been moved or its project files are invalid.</p><button onClick={close}>Back to the studio</button></div>}
      {!projectLoading && offline && projectError && <p className="empty">Project details will appear when the backend is reachable.</p>}
      {!projectLoading && projectDetail && projectDetail.status !== 'invalid' && <ProjectPanel detail={projectDetail} busy={busy} editing={editing} setEditing={setEditing} onEdit={saveScript} onAction={perform} job={job}/>}
    </section>
  </div>
}
