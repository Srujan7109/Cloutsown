import { formatSeconds } from './format'

const label = value => (value || 'unknown').replaceAll('_', ' ')

export function ProjectCard({ item, onClick }) {
  const content = <><span className={`badge ${item.needs_action ? 'wait' : ''}`}>{label(item.status)}</span><span className="project-genre">{item.genre || 'Story'}</span><strong>{item.hook || item.idea || item.id}</strong><span className="muted">{item.created_at?.slice(0, 10)}{item.video_duration_sec ? ` | ${formatSeconds(item.video_duration_sec)}` : ''}</span></>
  return <button className="project-card" onClick={onClick}>{content}</button>
}
