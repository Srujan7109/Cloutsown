import { useEffect, useState } from 'react'
import { formatSeconds } from './format'

const label = value => (value || 'unknown').replaceAll('_', ' ')

export function ProjectPanel({ detail, busy, editing, setEditing, onEdit, onAction, job }) {
  const rawScript = detail.script && typeof detail.script === 'object' ? detail.script : {}
  const script = { hook: '', narration: '', caption_text: '', ...rawScript, hashtags: Array.isArray(rawScript.hashtags) ? rawScript.hashtags : [] }
  const [draft, setDraft] = useState(script)
  useEffect(() => setDraft(script), [detail.script])
  const steps = ['script_pending', 'script_approved', 'voice_done', 'captions_done', 'video_pending_approval', 'video_approved']
  const files = Array.isArray(detail.files) ? detail.files : []
  return <><span className="eyebrow">PROJECT | {detail.id}</span><h2>{detail.idea}</h2><span className="badge">{label(detail.status)}</span>
    {job.project === detail.id && job.state === 'failed' && <div className="error job-error"><b>{label(job.failed_station)} failed</b><p>{job.error}</p><button disabled={busy} onClick={() => onAction(detail.id, job.action === 'script_regenerate' ? 'script/regenerate' : job.action === 'video_rerender' ? 'video/rerender' : 'advance')}>Retry</button></div>}
    {job.project === detail.id && busy && <div className="jobstrip"><span className="spinner"/> Working on {label(job.step || job.action)}...</div>}
    <div className="timeline">{steps.map((step, index) => <div key={step} className={steps.indexOf(detail.status) >= index ? 'passed' : ''}><i>{steps.indexOf(detail.status) >= index ? 'OK' : index + 1}</i><span>{label(step)}</span></div>)}</div>
    <section className="panel-section"><div className="section-title"><h3>Script</h3>{!editing && <button disabled={busy || detail.status !== 'script_pending'} onClick={() => setEditing(true)}>Edit</button>}</div>
      {editing ? <form onSubmit={event => onEdit(event, draft)}><label>Hook<input value={draft.hook} onChange={event => setDraft({ ...draft, hook: event.target.value })}/></label><label>Narration<textarea rows="7" value={draft.narration} onChange={event => setDraft({ ...draft, narration: event.target.value })}/></label><label>Caption text<textarea value={draft.caption_text} onChange={event => setDraft({ ...draft, caption_text: event.target.value })}/></label><label>Hashtags<input value={draft.hashtags.join(' ')} onChange={event => setDraft({ ...draft, hashtags: event.target.value.split(/\s+/).filter(Boolean) })}/></label><button className="primary" disabled={busy}>Save script</button><button type="button" onClick={() => setEditing(false)}>Cancel</button></form>
        : <><h4>{script.hook}</h4><p className="narration">{script.narration}</p><p className="muted">{script.caption_text}</p><p>{script.hashtags?.join(' ')}</p>{detail.status === 'script_pending' && <div className="actions"><button className="primary" disabled={busy} onClick={() => onAction(detail.id, 'script/approve')}>Approve script</button><button disabled={busy} onClick={() => onAction(detail.id, 'script/regenerate')}>Regenerate</button></div>}</>}
    </section>
    <section className="panel-section"><h3>Video</h3>{detail.has_video ? <div className="video-box"><video controls playsInline src={`/api/projects/${encodeURIComponent(detail.id)}/video`}/></div> : <p className="empty">Video appears after captions and rendering are complete.</p>}{['script_approved', 'voice_done', 'captions_done'].includes(detail.status) && <button className="primary" disabled={busy} onClick={() => onAction(detail.id, 'advance')}>Continue pipeline</button>}{detail.status === 'video_pending_approval' && <div className="actions"><button className="primary" disabled={busy} onClick={() => onAction(detail.id, 'video/approve')}>Approve video</button><button disabled={busy} onClick={() => onAction(detail.id, 'video/rerender')}>Re-render</button></div>}</section>
    {['video_approved', 'scheduled', 'posted'].includes(detail.status) && <PostKit detail={detail} onAction={onAction} busy={busy}/>}
    {detail.status === 'posted' && <Results detail={detail} onAction={onAction} busy={busy}/>}
    <section className="panel-section"><h3>Project files</h3><div className="file-list">{files.map(file => <span key={file}>* {file}</span>)}</div></section>
  </>
}

function PostKit({ detail, onAction, busy }) {
  const post = detail.post || { caption: '', planned_at: null, state: 'kit_ready', checklist: {} }
  const [caption, setCaption] = useState(post.caption || '')
  const [planned, setPlanned] = useState(post.planned_at?.slice(0, 16) || '')
  useEffect(() => { setCaption(post.caption || ''); setPlanned(post.planned_at?.slice(0, 16) || '') }, [detail.post])
  const tags = (caption.match(/#[\p{L}\p{N}_]+/gu) || []).length
  const save = body => onAction(detail.id, 'post', 'PUT', body)
  const clipboard = async text => { try { await navigator.clipboard.writeText(text) } catch {} }
  const mark = (state, extra = {}) => onAction(detail.id, 'post/mark', 'POST', { state, ...extra })
  return <section className="panel-section"><h3>Post kit</h3><div className="video-box"><video controls playsInline src={`/api/projects/${encodeURIComponent(detail.id)}/video`}/></div>
    <a className="button-link" href={`/api/projects/${encodeURIComponent(detail.id)}/video?download=1`}>Download video</a>
    <label>Caption<textarea rows="7" value={caption} maxLength={detail.postkit_settings?.max_caption_chars || 2200} onChange={event => setCaption(event.target.value)} onBlur={() => save({ caption })}/></label>
    <p className="muted">{caption.length} / {detail.postkit_settings?.max_caption_chars || 2200} characters | {tags} / {detail.postkit_settings?.max_hashtags || 30} hashtags</p><p className="muted">AI note: {detail.postkit_settings?.caption_ai_note || 'AI-generated story.'}</p>
    <div className="actions"><button onClick={() => clipboard(caption)}>Copy caption</button><button onClick={() => clipboard((caption.match(/#[\p{L}\p{N}_]+/gu) || []).join(' '))}>Copy hashtags</button></div>
    <label>Planned time ({detail.postkit_settings?.timezone || 'Asia/Kolkata'})<input type="datetime-local" value={planned} onChange={event => { setPlanned(event.target.value); save({ planned_at: event.target.value ? `${event.target.value}:00+05:30` : null }) }}/></label><p className="muted">Owner-chosen posting windows: {(detail.postkit_settings?.posting_windows || []).join(', ')}</p>
    <div className="checklist">{[['video_downloaded', 'video downloaded'], ['caption_copied', 'caption copied'], ['uploaded_in_instagram', 'uploaded in Instagram'], ['scheduled_or_posted', 'scheduled or posted']].map(([key, text]) => <label key={key}><input type="checkbox" checked={Boolean(post.checklist?.[key])} onChange={event => save({ checklist: { ...(post.checklist || {}), [key]: event.target.checked } })}/>{text}</label>)}</div>
    <div className="actions"><button className="primary" disabled={busy} onClick={() => { const at = window.prompt('Enter the time you set in Instagram (ISO 8601 with offset)'); if (at) mark('scheduled', { instagram_scheduled_at: at }) }}>Mark scheduled in Instagram</button><button disabled={busy} onClick={() => { const url = window.prompt('Reel link (optional)') || undefined; mark('posted', { instagram_url: url }) }}>Mark posted</button><button disabled={busy} onClick={() => mark('skipped')}>Skip</button>{['scheduled', 'posted'].includes(detail.status) && <button disabled={busy} onClick={() => mark('undo')}>Undo</button>}</div>
    <label>Notes<textarea value={post.notes || ''} onChange={event => save({ notes: event.target.value })}/></label>
  </section>
}

function Results({ detail, onAction, busy }) {
  const [entry, setEntry] = useState({ label: '', views: '', likes: '', comments: '', shares: '', saves: '', avg_watch_sec: '', follows: '' })
  const results = Array.isArray(detail.results) ? detail.results : []
  const submit = event => { event.preventDefault(); const body = { ...entry }; for (const key of Object.keys(body)) if (body[key] === '') delete body[key]; else if (key !== 'label') body[key] = Number(body[key]); onAction(detail.id, 'results', 'POST', body); setEntry({ label: '', views: '', likes: '', comments: '', shares: '', saves: '', avg_watch_sec: '', follows: '' }) }
  return <section className="panel-section"><h3>Results</h3><form className="result-form" onSubmit={submit}><label>Label<input required placeholder="day 1" value={entry.label} onChange={event => setEntry({ ...entry, label: event.target.value })}/></label>{['views', 'likes', 'comments', 'shares', 'saves', 'avg_watch_sec', 'follows'].map(key => <label key={key}>{key.replaceAll('_', ' ')}<input type="number" min="0" step={key === 'avg_watch_sec' ? 'any' : '1'} required={['views', 'likes', 'comments', 'shares', 'saves'].includes(key)} value={entry[key]} onChange={event => setEntry({ ...entry, [key]: event.target.value })}/></label>)}<button className="primary" disabled={busy}>Add results</button></form>
    <div className="result-table">{results.map((row, index) => <article key={`${row.logged_at}-${index}`}><b>{row.label}</b><span>{['views', 'likes', 'comments', 'shares', 'saves'].map(key => `${key}: ${row[key] ?? 0}`).join(' | ')} | watch: {formatSeconds(row.avg_watch_sec || 0)}</span><button disabled={busy} onClick={() => { const views = window.prompt('Views', row.views ?? 0); if (views !== null) onAction(detail.id, `results/${index}`, 'PUT', { ...row, views: Number(views) }) }}>Edit</button><button disabled={busy} onClick={() => onAction(detail.id, `results/${index}`, 'DELETE')}>Delete</button></article>)}</div>
  </section>
}
