import { useEffect, useRef, useState } from 'react'
import { formatSeconds } from './format'
import { getLegalMoves } from '../board/moves'

const label = value => (value || 'unknown').replaceAll('_', ' ')

export function ProjectCard({ item, onClick, onMove, busy }) {
  const { targets, reason } = getLegalMoves(item.status)
  const content = <><span className={`badge ${item.needs_action ? 'wait' : ''}`}>{label(item.status)}</span><span className="project-genre">{item.genre || 'Story'}</span><strong>{item.hook || item.idea || item.id}</strong><span className="muted">{item.created_at?.slice(0, 10)}{item.video_duration_sec ? ` | ${formatSeconds(item.video_duration_sec)}` : ''}</span></>
  return <article className="project-card">{content}<button className="open-project" onClick={onClick}>Open project</button>{onMove && <MoveMenu item={item} targets={targets} reason={reason} onMove={onMove} busy={busy}/>}</article>
}

function MoveMenu({ item, targets, reason, onMove, busy }) {
  const [open, setOpen] = useState(false)
  const [focusIndex, setFocusIndex] = useState(0)
  const buttonRef = useRef(null)
  const itemsRef = useRef([])
  const enabled = targets.length > 0
  useEffect(() => { if (open) itemsRef.current[0]?.focus() }, [open])
  const close = () => { setOpen(false); buttonRef.current?.focus() }
  const keyDown = event => {
    if (event.key === 'Escape') { event.preventDefault(); close() }
    if (!open) return
    if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
      event.preventDefault()
      const next = (focusIndex + (event.key === 'ArrowDown' ? 1 : targets.length - 1)) % targets.length
      setFocusIndex(next)
      itemsRef.current[next]?.focus()
    }
  }
  return <div className="move-menu-wrap" onKeyDown={keyDown}>
    <button ref={buttonRef} disabled={busy || !enabled} aria-haspopup="menu" aria-expanded={open} title={busy ? 'Moves are unavailable while a job is running' : reason} onClick={() => enabled && !busy && setOpen(value => !value)}>Move to...</button>
    {busy && <span className="muted">Moves unavailable while a job is running.</span>}
    {!busy && reason && <span className="muted">{reason}</span>}
    {open && <div className="move-menu" role="menu">{targets.map((target, index) => <button key={target} ref={node => { itemsRef.current[index] = node }} role="menuitem" tabIndex={index === focusIndex ? 0 : -1} onFocus={() => setFocusIndex(index)} onClick={async () => { setOpen(false); buttonRef.current?.focus(); await onMove(item, target) }}>{target === 'undo' ? `Undo to ${item.status === 'posted' ? 'Scheduled' : 'Ready'}` : `Move to ${target === 'building' ? 'Building' : target === 'ready' ? 'Ready' : target === 'scheduled' ? 'Scheduled' : 'Posted'}`}</button>)}</div>}
  </div>
}
