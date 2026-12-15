import { useCallback, useEffect, useState } from 'react'
import { api } from './api'
import './App.css'

const tabs = ['Home', 'New reel', 'Schedule', 'Analytics', 'Suggestions']
const filters = ['All', 'Needs approval', 'In progress', 'Ready to post', 'Scheduled', 'Posted']
const label = (value) => (value || 'unknown').replaceAll('_', ' ')

function App() {
  const [tab, setTab] = useState('Home')
  const [projects, setProjects] = useState([])
  const [selected, setSelected] = useState(null)
  const [detail, setDetail] = useState(null)
  const [filter, setFilter] = useState('All')
  const [health, setHealth] = useState(null)
  const [job, setJob] = useState({ state: 'idle' })
  const [analytics, setAnalytics] = useState(null)
  const [suggestions, setSuggestions] = useState(null)
  const [schedule, setSchedule] = useState([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [provider, setProvider] = useState('gemini')
  const [form, setForm] = useState({ genre: '', idea: '', summary: '', provider: 'gemini' })
  const [editing, setEditing] = useState(false)
  const busy = job.state === 'running'

  const refresh = useCallback(async () => {
    const [list, checks, current] = await Promise.allSettled([api.projects(), api.health(), api.job()])
    if (list.status === 'fulfilled') setProjects(list.value)
    if (checks.status === 'fulfilled') setHealth(checks.value)
    if (current.status === 'fulfilled') setJob(current.value)
    const failed = [list, checks, current].find(result => result.status === 'rejected')
    if (failed) setError(failed.reason.message)
    else setError('')
    if (selected) {
      try { setDetail(await api.project(selected)) } catch (err) { setError(err.message) }
    }
  }, [selected])

  useEffect(() => { refresh(); loadSchedule() }, [refresh])
  useEffect(() => {
    if (!busy) return undefined
    const timer = window.setInterval(refresh, 2000)
    return () => window.clearInterval(timer)
  }, [busy, refresh])

  async function openProject(id) {
    setSelected(id); setLoading(true); setError('')
    try { setDetail(await api.project(id)) } catch (err) { setError(err.message) }
    finally { setLoading(false) }
  }
  async function perform(action, path, method = 'POST', body) {
    setError('')
    try { await api.action(action, path, method, body); await refresh(); await loadSchedule(); if (selected) await openProject(selected) }
    catch (err) { setError(err.message) }
  }
  async function createReel(event) {
    event.preventDefault(); setLoading(true); setError('')
    try { await api.create(form); setTab('Home'); setForm({ genre: '', idea: '', summary: '', provider: form.provider }); await refresh() }
    catch (err) { setError(err.message) } finally { setLoading(false) }
  }
  async function loadAnalytics() {
    setLoading(true); setError(''); try { setAnalytics(await api.analytics()) } catch (err) { setError(err.message) } finally { setLoading(false) }
  }
  async function loadSuggestions() {
    setLoading(true); setError(''); try { setSuggestions(await api.suggestions()) } catch (err) { setError(err.message) } finally { setLoading(false) }
  }
  async function loadSchedule() { try { setSchedule(await api.schedule()) } catch (err) { setError(err.message) } }
  async function makeSuggestions() {
    setLoading(true); setError(''); try { setSuggestions(await api.generateSuggestions(provider)) } catch (err) { setError(err.message) } finally { setLoading(false) }
  }
  function useIdea(item) { setForm({ genre: item.genre, idea: item.idea, summary: '', provider: form.provider }); setTab('New reel') }
  function visible(item) {
    if (item.status === 'invalid') return filter === 'All'
    if (filter === 'Needs approval') return Boolean(item.needs_action)
    if (filter === 'In progress') return !item.needs_action && !['video_approved', 'posted'].includes(item.status)
    if (filter === 'Ready to post') return item.status === 'video_approved'
    if (filter === 'Scheduled') return item.status === 'scheduled'
    if (filter === 'Posted') return item.status === 'posted'
    return true
  }
  async function saveScript(event, draft) {
    event.preventDefault()
    await perform(selected, 'script', 'PUT', draft)
    setEditing(false)
  }

  return <main className="shell">
    <header className="top"><div><span className="eyebrow">LOCAL CREATOR STUDIO</span><h1>Reelflow</h1></div><span className="local-pill">● Local workspace</span></header>
    {health && (!health.ffmpeg || !health.ffprobe || !health.gemini_key || !health.groq_key) && <aside className="banner">Setup needed: {!health.ffmpeg && 'FFmpeg '}{!health.ffprobe && 'ffprobe '}{!health.gemini_key && 'Gemini key '}{!health.groq_key && 'Groq key'}is missing. Add the tools or keys you plan to use.</aside>}
    {error && <div className="error" role="alert">{error}<button onClick={() => setError('')}>Dismiss</button></div>}
    {job.state === 'failed' && <div className="error job-error" role="alert"><b>{label(job.failed_station)} failed</b><p>{job.error}</p></div>}
    <nav>{tabs.map(item => <button className={tab === item ? 'active' : ''} key={item} onClick={() => { setTab(item); if (item === 'Analytics') loadAnalytics(); if (item === 'Suggestions') loadSuggestions(); if (item === 'Schedule' || item === 'Home') loadSchedule() }}>{item}</button>)}</nav>
    {busy && <div className="jobstrip"><span className="spinner"/> {label(job.action)} · {label(job.step || 'working')} {job.project && `· ${job.project}`}</div>}
    {tab === 'Home' && <>
      <section className="section"><div className="section-title"><div><span className="eyebrow">NEXT UP</span><h2>Waiting for you</h2></div><span className="count">{projects.filter(p => p.needs_action).length}</span></div>
        {projects.filter(p => p.needs_action || (p.planned_at && p.status !== 'posted')).length ? <div className="cards">{projects.filter(p => p.needs_action || (p.planned_at && p.status !== 'posted')).map(p => <ProjectCard key={p.id} item={p} onClick={() => openProject(p.id)}/>)}</div> : <p className="empty">No approvals waiting. Your next reel will show up here.</p>}
        {schedule.filter(item => item.overdue).map(item => <article className="overdue" key={item.id}><b>{item.hook || item.id}</b><span>Planned time passed. Did you post it?</span><button onClick={() => perform(item.id,'post/mark','POST',{state:'posted'})}>Mark posted</button><button onClick={() => {const planned_at=window.prompt('New planned time in ISO 8601 with offset',item.planned_at);if(planned_at)perform(item.id,'post','PUT',{planned_at})}}>Reschedule</button></article>)}
      </section>
      <section className="section"><div className="section-title"><div><span className="eyebrow">YOUR WORK</span><h2>All projects</h2></div><button className="primary" onClick={() => setTab('New reel')}>＋ New reel</button></div>
        <div className="chips">{filters.map(item => <button key={item} className={filter === item ? 'chosen' : ''} onClick={() => setFilter(item)}>{item}</button>)}</div>
        {loading && <p className="empty">Loading projects…</p>}{!loading && projects.filter(visible).length ? <div className="cards">{projects.filter(visible).map(p => <ProjectCard key={p.id} item={p} onClick={() => openProject(p.id)}/>)}</div> : <p className="empty">No projects in this view yet.</p>}
      </section>
      {selected && <div className="overlay" onMouseDown={e => { if (e.target === e.currentTarget) { setSelected(null); setDetail(null) } }}><section className="panel"><button className="close" onClick={() => { setSelected(null); setDetail(null) }}>×</button>{loading && <p>Loading project…</p>}{detail && <ProjectPanel detail={detail} busy={busy} editing={editing} setEditing={setEditing} onEdit={saveScript} onAction={perform} job={job}/>}</section></div>}
    </>}
    {tab === 'New reel' && <section className="form-card"><span className="eyebrow">START WITH A STORY</span><h2>Make a new reel</h2><form onSubmit={createReel}><label>Genre<input required value={form.genre} onChange={e => setForm({...form, genre:e.target.value})} placeholder="Mystery"/></label><label>Idea<textarea required value={form.idea} onChange={e => setForm({...form, idea:e.target.value})} placeholder="A voice message arrives from tomorrow…"/></label><label>Summary <span className="muted">optional</span><textarea value={form.summary} onChange={e => setForm({...form, summary:e.target.value})}/></label><Provider value={form.provider} setValue={v => setForm({...form,provider:v})} models={health?.models}/><button className="primary" disabled={busy || loading}>Create script and run to approval</button></form></section>}
    {tab === 'Schedule' && <section className="section"><span className="eyebrow">OWNER PLANS</span><h2>Schedule</h2>{schedule.length ? schedule.map(item=><article className="schedule-row" key={item.id} onClick={()=>openProject(item.id)}><span>{item.planned_at}</span><b>{item.hook || item.id}</b><span>{item.overdue?'Overdue':label(item.post_state)}</span></article>):<p className="empty">No planned posts yet.</p>}</section>}
    {tab === 'Analytics' && <Analytics data={analytics} loading={loading}/>}
    {tab === 'Suggestions' && <section className="section"><div className="section-title"><div><span className="eyebrow">FRESH STARTS</span><h2>Story suggestions</h2></div></div><div className="suggest-controls"><Provider value={provider} setValue={setProvider} models={health?.models}/><button className="primary" disabled={loading || busy} onClick={makeSuggestions}>{loading ? 'Generating…' : 'Generate 5 ideas'}</button></div>{suggestions?.ideas?.length ? <div className="suggestions">{suggestions.ideas.map((idea,i)=><article className="idea-card" key={`${idea.idea}-${i}`}><span className="eyebrow">{idea.genre}</span><p>{idea.idea}</p><button onClick={()=>useIdea(idea)}>Use this idea →</button></article>)}</div>:<p className="empty">{loading?'Loading suggestions…':'Generate five new ideas from your recent genres and hooks.'}</p>}</section>}
  </main>
}

function Provider({value,setValue,models}) { return <label>Writing provider<select value={value} onChange={e=>setValue(e.target.value)}><option value="gemini">Gemini</option><option value="groq">Groq</option></select><span className="muted">Configured model: {models?.[value] || 'unavailable'}</span></label> }
function ProjectCard({item,onClick}) { const content=<><span className={`badge ${item.needs_action?'wait':''}`}>{label(item.status)}</span>{item.status==='invalid'?<><strong>{item.id}</strong><span className="muted">{item.reason}</span></>:<><span className="project-genre">{item.genre || 'Story'}</span><strong>{item.hook || item.idea || item.id}</strong><span className="muted">{item.created_at?.slice(0,10)}{item.video_duration_sec ? ` · ${item.video_duration_sec}s` : ''}</span></>}</>; return item.status==='invalid'?<article className="project-card invalid-card" aria-disabled="true">{content}</article>:<button className="project-card" onClick={onClick}>{content}</button> }
function ProjectPanel({detail,busy,editing,setEditing,onEdit,onAction,job}) {
  const [draft,setDraft]=useState(detail.script)
  useEffect(()=>setDraft(detail.script),[detail.script])
  const steps=['script_pending','script_approved','voice_done','captions_done','video_pending_approval','video_approved']
  const script=detail.script
  return <><span className="eyebrow">PROJECT · {detail.id}</span><h2>{detail.idea}</h2><span className="badge">{label(detail.status)}</span>
    {job.project===detail.id && job.state==='failed' && <div className="error job-error"><b>{label(job.failed_station)} failed</b><p>{job.error}</p><button disabled={busy} onClick={()=>onAction(detail.id,job.action==='script_regenerate'?'script/regenerate':job.action==='video_rerender'?'video/rerender':'advance')}>Retry</button></div>}
    {job.project===detail.id && busy && <div className="jobstrip"><span className="spinner"/> Working on {label(job.step || job.action)}…</div>}
    <div className="timeline">{steps.map((step,i)=><div key={step} className={steps.indexOf(detail.status)>=i?'passed':''}><i>{steps.indexOf(detail.status)>=i?'✓':i+1}</i><span>{label(step)}</span></div>)}</div>
    <section className="panel-section"><div className="section-title"><h3>Script</h3>{!editing&&<button disabled={busy||detail.status!=='script_pending'} onClick={()=>setEditing(true)}>Edit</button>}</div>
      {editing?<form onSubmit={e=>onEdit(e,draft)}><label>Hook<input value={draft.hook} onChange={e=>setDraft({...draft,hook:e.target.value})}/></label><label>Narration<textarea rows="7" value={draft.narration} onChange={e=>setDraft({...draft,narration:e.target.value})}/></label><label>Caption text<textarea value={draft.caption_text} onChange={e=>setDraft({...draft,caption_text:e.target.value})}/></label><label>Hashtags<input value={draft.hashtags.join(' ')} onChange={e=>setDraft({...draft,hashtags:e.target.value.split(/\s+/).filter(Boolean)})}/></label><button className="primary" disabled={busy}>Save script</button><button type="button" onClick={()=>setEditing(false)}>Cancel</button></form>:<><h4>{script.hook}</h4><p className="narration">{script.narration}</p><p className="muted">{script.caption_text}</p><p>{script.hashtags?.join(' ')}</p>{detail.status==='script_pending'&&<div className="actions"><button className="primary" disabled={busy} onClick={()=>onAction(detail.id,'script/approve')}>Approve script</button><button disabled={busy} onClick={()=>onAction(detail.id,'script/regenerate')}>Regenerate</button></div>}</>}
    </section>
    <section className="panel-section"><h3>Video</h3>{detail.has_video?<div className="video-box"><video controls playsInline src={`/api/projects/${encodeURIComponent(detail.id)}/video`}/></div>:<p className="empty">Video appears after captions and rendering are complete.</p>}{['script_approved','voice_done','captions_done'].includes(detail.status)&&<button className="primary" disabled={busy} onClick={()=>onAction(detail.id,'advance')}>Continue pipeline</button>}{detail.status==='video_pending_approval'&&<div className="actions"><button className="primary" disabled={busy} onClick={()=>onAction(detail.id,'video/approve')}>Approve video</button><button disabled={busy} onClick={()=>onAction(detail.id,'video/rerender')}>Re-render</button></div>}</section>
    {['video_approved','scheduled','posted'].includes(detail.status) && <PostKit detail={detail} onAction={onAction} busy={busy}/>}
    {detail.status === 'posted' && <Results detail={detail} onAction={onAction} busy={busy}/>}
    <section className="panel-section"><h3>Project files</h3><div className="file-list">{detail.files.map(file=><span key={file}>▧ {file}</span>)}</div></section>
  </>
}
function PostKit({detail,onAction,busy}) {
  const post=detail.post || {caption:'',planned_at:null,state:'kit_ready',checklist:{}}
  const [caption,setCaption]=useState(post.caption||'')
  const [planned,setPlanned]=useState(post.planned_at?.slice(0,16)||'')
  useEffect(()=>{setCaption(post.caption||'');setPlanned(post.planned_at?.slice(0,16)||'')},[detail.post])
  const tags=(caption.match(/#[\p{L}\p{N}_]+/gu)||[]).length
  const save=(body)=>onAction(detail.id,'post','PUT',body)
  const clipboard=async(text)=>{try{await navigator.clipboard.writeText(text)}catch{}}
  const mark=async(state,extra={})=>onAction(detail.id,'post/mark','POST',{state,...extra})
  return <section className="panel-section">
    <h3>Post kit</h3><div className="video-box"><video controls playsInline src={`/api/projects/${encodeURIComponent(detail.id)}/video`}/></div>
    <a className="button-link" href={`/api/projects/${encodeURIComponent(detail.id)}/video?download=1`}>Download video</a>
    <label>Caption<textarea rows="7" value={caption} maxLength={detail.postkit_settings?.max_caption_chars||2200} onChange={e=>setCaption(e.target.value)} onBlur={()=>save({caption})}/></label>
    <p className="muted">{caption.length} / {detail.postkit_settings?.max_caption_chars||2200} characters · {tags} / {detail.postkit_settings?.max_hashtags||30} hashtags</p>
    <p className="muted">AI note: {detail.postkit_settings?.caption_ai_note||'AI-generated story.'}</p>
    <div className="actions"><button onClick={()=>clipboard(caption)}>Copy caption</button><button onClick={()=>clipboard((caption.match(/#[\p{L}\p{N}_]+/gu)||[]).join(' '))}>Copy hashtags</button></div>
    <label>Planned time ({detail.postkit_settings?.timezone||'Asia/Kolkata'})<input type="datetime-local" value={planned} onChange={e=>{setPlanned(e.target.value);save({planned_at:e.target.value?`${e.target.value}:00+05:30`:null})}}/></label>
    <p className="muted">Owner-chosen posting windows: {(detail.postkit_settings?.posting_windows||[]).join(', ')}</p>
    <div className="checklist">{[['video_downloaded','video downloaded'],['caption_copied','caption copied'],['uploaded_in_instagram','uploaded in Instagram'],['scheduled_or_posted','scheduled or posted']].map(([key,text])=><label key={key}><input type="checkbox" checked={Boolean(post.checklist?.[key])} onChange={e=>save({checklist:{...(post.checklist||{}),[key]:e.target.checked}})}/>{text}</label>)}</div>
    <div className="actions"><button className="primary" disabled={busy} onClick={()=>{const at=window.prompt('Enter the time you set in Instagram (ISO 8601 with offset)');if(at)mark('scheduled',{instagram_scheduled_at:at})}}>Mark scheduled in Instagram</button><button disabled={busy} onClick={()=>{const url=window.prompt('Reel link (optional)')||undefined;mark('posted',{instagram_url:url})}}>Mark posted</button><button disabled={busy} onClick={()=>mark('skipped')}>Skip</button>{['scheduled','posted'].includes(detail.status)&&<button disabled={busy} onClick={()=>mark('undo')}>Undo</button>}</div>
    <label>Notes<textarea value={post.notes||''} onChange={e=>save({notes:e.target.value})}/></label>
  </section>
}
function Results({detail,onAction,busy}) {
  const [entry,setEntry]=useState({label:'',views:'',likes:'',comments:'',shares:'',saves:'',avg_watch_sec:'',follows:''})
  const results=detail.results||[]
  const submit=e=>{e.preventDefault();const body={...entry};for(const key of Object.keys(body))if(body[key]==='')delete body[key];else if(key!=='label')body[key]=Number(body[key]);onAction(detail.id,'results','POST',body);setEntry({label:'',views:'',likes:'',comments:'',shares:'',saves:'',avg_watch_sec:'',follows:''})}
  return <section className="panel-section"><h3>Results</h3><form className="result-form" onSubmit={submit}><label>Label<input required placeholder="day 1" value={entry.label} onChange={e=>setEntry({...entry,label:e.target.value})}/></label>{['views','likes','comments','shares','saves','avg_watch_sec','follows'].map(key=><label key={key}>{key.replaceAll('_',' ')}<input type="number" min="0" step={key==='avg_watch_sec'?'any':'1'} required={['views','likes','comments','shares','saves'].includes(key)} value={entry[key]} onChange={e=>setEntry({...entry,[key]:e.target.value})}/></label>)}<button className="primary" disabled={busy}>Add results</button></form>
    <div className="result-table">{results.map((row,index)=><article key={`${row.logged_at}-${index}`}><b>{row.label}</b><span>{['views','likes','comments','shares','saves'].map(k=>`${k}: ${row[k]??0}`).join(' · ')}</span><button disabled={busy} onClick={()=>{const views=window.prompt('Views',row.views??0);if(views!==null)onAction(detail.id,`results/${index}`,'PUT',{...row,views:Number(views)})}}>Edit</button><button disabled={busy} onClick={()=>onAction(detail.id,`results/${index}`,'DELETE')}>Delete</button></article>)}</div>
  </section>
}
function Analytics({data,loading}) { if(loading&&!data)return <p className="empty">Loading analytics…</p>;if(!data)return <p className="empty">Analytics will appear when project data is available.</p>;const max=Math.max(1,...data.per_day.map(x=>x.count));const genreMax=Math.max(1,...Object.values(data.by_genre));const totals=data.totals||{};return <section className="section"><span className="eyebrow">OWNER-ENTERED RESULTS</span><h2>Analytics</h2><p className="note">Numbers are entered by you. Cloutsown does not read Instagram.</p><div className="metrics">{['views','likes','comments','shares','saves'].map(key=><Metric key={key} title={`Total ${key}`} value={totals[key]||0}/>)}</div><div className="chart-grid"><div className="chart"><h3>Projects by genre</h3>{Object.entries(data.by_genre).map(([name,count])=><Bar key={name} name={name} count={count} max={genreMax}/>)}</div><div className="chart"><h3>Reels per day · last 14 days</h3><div className="day-bars">{data.per_day.map(item=><div key={item.date} title={`${item.date}: ${item.count}`}><i style={{height:`${Math.max(5,item.count/max*100)}%`}}/><small>{item.date.slice(8)}</small></div>)}</div></div></div><div className="chart-grid"><div className="chart"><h3>Average views and watch time by genre</h3>{Object.entries(data.genre_results||{}).map(([genre,item])=><p key={genre}>{genre}: {item.average_views} views · {item.average_watch_sec}s watch</p>)}</div><div className="chart"><h3>Best and worst by views</h3><p>Best: {data.best_reel?.hook||'—'} ({data.best_reel?.views??0})</p><p>Worst: {data.worst_reel?.hook||'—'} ({data.worst_reel?.views??0})</p><h3>Reels per week</h3>{(data.reels_per_week||[]).map(x=><Bar key={x.week} name={x.week} count={x.count} max={Math.max(1,...data.reels_per_week.map(y=>y.count))}/>)}</div></div><div className="chart"><h3>Per reel</h3>{(data.reels||[]).map(row=><p key={row.id}>{row.hook}: {row.views??0} views · {row.likes??0} likes · {row.comments??0} comments · {row.shares??0} shares · {row.saves??0} saves</p>)}</div></section>}
function Metric({title,value}) { return <div className="metric"><span>{title}</span><strong>{value}</strong></div> }
function Bar({name,count,max}) { return <div className="bar-row"><span>{name}</span><div><i style={{width:`${count/max*100}%`}}/></div><b>{count}</b></div> }
export default App
