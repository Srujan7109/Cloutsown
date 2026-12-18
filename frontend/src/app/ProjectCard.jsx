const label = value => (value || 'unknown').replaceAll('_', ' ')

export function ProjectCard({ item, onClick }) {
  const content = <><span className={`badge ${item.needs_action ? 'wait' : ''}`}>{label(item.status)}</span>{item.status === 'invalid'
    ? <><strong>{item.id}</strong><span className="muted">{item.reason}</span></>
    : <><span className="project-genre">{item.genre || 'Story'}</span><strong>{item.hook || item.idea || item.id}</strong><span className="muted">{item.created_at?.slice(0, 10)}{item.video_duration_sec ? ` · ${item.video_duration_sec}s` : ''}</span></>}</>
  return item.status === 'invalid' ? <article className="project-card invalid-card" aria-disabled="true">{content}</article> : <button className="project-card" onClick={onClick}>{content}</button>
}
