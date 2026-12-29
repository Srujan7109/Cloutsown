import { useEffect, useRef, useState } from 'react'
import { api, isBackendUnavailable } from '../api'

const defaults = { count: 5, parts: 1, seconds_per_part: 40, genre: 'Suspense', tone: 'suspenseful' }
const genres = ['Suspense', 'Horror', 'Mystery', 'Thriller', 'Revenge', 'Drama', 'Romance', 'Comedy', 'Sci-fi', 'Creepy', 'Paranormal']
const tones = ['suspenseful', 'eerie', 'dark', 'lighthearted', 'dramatic', 'romantic', 'funny', 'hopeful', 'tense', 'mysterious']
const storageKey = 'reelflow.ideachat.session'

function loadSession() {
  try {
    const value = JSON.parse(window.sessionStorage.getItem(storageKey) || '{}')
    return { settings: { ...defaults, ...(value.settings || {}) }, messages: Array.isArray(value.messages) ? value.messages : [], ideas: Array.isArray(value.ideas) ? value.ideas : [] }
  } catch { return { settings: defaults, messages: [], ideas: [] } }
}

function errorText(error) {
  const detail = error?.detail || {}
  const parts = [detail.provider && `Provider: ${detail.provider}`, detail.model && `model ${detail.model}`, detail.status && `status ${detail.status}`, error?.status && !detail.status && `status ${error.status}`].filter(Boolean)
  return `${error?.message || 'The request failed.'}${parts.length ? ` (${parts.join(', ')})` : ''}`
}

function partEnd(part) { return part.resolution || part.cliffhanger || '' }

export function IdeaChat({ provider, setProvider, health, offline, onUsePart }) {
  const initial = useRef(null)
  if (!initial.current) initial.current = loadSession()
  const [settings, setSettings] = useState(initial.current.settings)
  const [messages, setMessages] = useState(initial.current.messages)
  const [ideas, setIdeas] = useState(initial.current.ideas)
  const [draft, setDraft] = useState('')
  const [running, setRunning] = useState(false)
  const [saving, setSaving] = useState('')
  const [error, setError] = useState('')
  const [isOffline, setIsOffline] = useState(offline)
  const [series, setSeries] = useState([])
  const [seriesError, setSeriesError] = useState('')
  const [openSeries, setOpenSeries] = useState('')
  const transcript = useRef(null)

  useEffect(() => {
    try { window.sessionStorage.setItem(storageKey, JSON.stringify({ settings, messages, ideas })) } catch {}
  }, [settings, messages, ideas])
  useEffect(() => { setIsOffline(offline) }, [offline])
  useEffect(() => {
    let active = true
    api.series().then(value => { if (active) setSeries(Array.isArray(value.series) ? value.series : []) })
      .catch(requestError => { if (active) { setSeriesError(errorText(requestError)); if (isBackendUnavailable(requestError)) setIsOffline(true) } })
    return () => { active = false }
  }, [])
  useEffect(() => { if (transcript.current) transcript.current.scrollTop = transcript.current.scrollHeight }, [messages])

  function addMessage(role, text, extra = {}) {
    setMessages(current => [...current, { id: `${Date.now()}-${Math.random()}`, role, text, ...extra }])
  }

  async function generate(notes = '', requestedSettings = settings) {
    setRunning(true); setError(''); setIsOffline(false)
    try {
      const result = await api.ideaChatGenerate(provider, requestedSettings, notes)
      setIdeas(Array.isArray(result.ideas) ? result.ideas : [])
      addMessage('assistant', `Generated ${result.ideas?.length || 0} ideas with ${result.provider || provider} (${result.model || health?.models?.[provider] || 'model unavailable'}).`)
    } catch (requestError) {
      setError(errorText(requestError)); setIsOffline(isBackendUnavailable(requestError))
    } finally { setRunning(false) }
  }

  async function refine(instruction) {
    setRunning(true); setError(''); setIsOffline(false)
    try {
      const result = await api.ideaChatRefine(provider, settings, ideas, instruction)
      setIdeas(Array.isArray(result.ideas) ? result.ideas : [])
      addMessage('assistant', `Updated the ideas with ${result.provider || provider} (${result.model || health?.models?.[provider] || 'model unavailable'}).`)
    } catch (requestError) {
      setError(errorText(requestError)); setIsOffline(isBackendUnavailable(requestError))
    } finally { setRunning(false) }
  }

  async function send(event) {
    event?.preventDefault()
    const text = draft.trim()
    if (!text || running) return
    setDraft(''); addMessage('user', text); setError(''); setRunning(true); setIsOffline(false)
    try {
      const parsed = await api.ideaChatParse(text, settings)
      const nextSettings = { ...settings, ...(parsed.settings || {}) }
      setSettings(nextSettings)
      addMessage('assistant', parsed.understood?.length ? 'Here is what I understood.' : 'I did not find a setting to change.', { understood: parsed.understood || [], warnings: parsed.warnings || [] })
      if (parsed.wants_generate) {
        setRunning(false)
        await generate(parsed.notes || '', nextSettings)
      } else if (ideas.length && !(parsed.understood || []).length) {
        addMessage('assistant', 'Apply this to the current ideas?', { apply: true, instruction: text })
        setRunning(false)
      } else setRunning(false)
    } catch (requestError) {
      setError(errorText(requestError)); setIsOffline(isBackendUnavailable(requestError)); setRunning(false)
    }
  }

  async function save(idea) {
    setSaving(idea.title); setRunning(true); setError('')
    try {
      const saved = await api.createSeries(idea, settings)
      setSeries(current => [saved, ...current.filter(item => item.id !== saved.id)])
      addMessage('assistant', `Saved \u201c${saved.title}\u201d as a series.`)
    } catch (requestError) { setError(errorText(requestError)); setIsOffline(isBackendUnavailable(requestError)) }
    finally { setSaving(''); setRunning(false) }
  }

  async function open(id) {
    setOpenSeries(id); setSeriesError(''); setRunning(true)
    try {
      const value = await api.getSeries(id)
      setIdeas([{ title: value.title, genre: value.genre, hook: value.bible?.logline || '', summary: value.bible?.setting || '', bible: value.bible, parts: value.parts }])
    } catch (requestError) { setSeriesError(errorText(requestError)); setIsOffline(isBackendUnavailable(requestError)) }
    finally { setRunning(false) }
  }

  async function remove(id) {
    const item = series.find(row => row.id === id)
    if (!window.confirm(`Delete \u201c${item?.title || 'this series'}\u201d?`)) return
    setSeriesError(''); setRunning(true)
    try { await api.deleteSeries(id); setSeries(current => current.filter(row => row.id !== id)); if (openSeries === id) setOpenSeries('') }
    catch (requestError) { setSeriesError(errorText(requestError)); setIsOffline(isBackendUnavailable(requestError)) }
    finally { setRunning(false) }
  }

  return <section className="card workflow-card idea-chat-card">
    <span className="eyebrow">SHAPE A STORY</span><h2>Idea chat</h2>
    <p className="card-description">Set the story shape here, then chat to change settings or refine ideas.</p>
    <div className="idea-chat-settings" aria-label="Idea chat settings">
      <label>Ideas <span className="stepper"><button type="button" aria-label="Fewer ideas" disabled={running || settings.count <= 1} onClick={() => setSettings({ ...settings, count: settings.count - 1 })}>-</button><output>{settings.count}</output><button type="button" aria-label="More ideas" disabled={running || settings.count >= 10} onClick={() => setSettings({ ...settings, count: settings.count + 1 })}>+</button></span></label>
      <label>Parts <span className="stepper"><button type="button" aria-label="Fewer parts" disabled={running || settings.parts <= 1} onClick={() => setSettings({ ...settings, parts: settings.parts - 1 })}>-</button><output>{settings.parts}</output><button type="button" aria-label="More parts" disabled={running || settings.parts >= 8} onClick={() => setSettings({ ...settings, parts: settings.parts + 1 })}>+</button></span></label>
      <label>Seconds per part<input type="number" min="34" max="50" value={settings.seconds_per_part} disabled={running} onChange={event => setSettings({ ...settings, seconds_per_part: Math.min(50, Math.max(34, Number(event.target.value) || 34)) })}/></label>
      <label>Genre<select value={settings.genre} disabled={running} onChange={event => setSettings({ ...settings, genre: event.target.value })}>{genres.map(genre => <option key={genre}>{genre}</option>)}</select></label>
      <label>Tone<input value={settings.tone} disabled={running} list="idea-chat-tones" onChange={event => setSettings({ ...settings, tone: event.target.value })}/><datalist id="idea-chat-tones">{tones.map(tone => <option key={tone} value={tone}/>)}</datalist></label>
      <label>Provider<select value={provider} disabled={running} onChange={event => setProvider(event.target.value)}><option value="gemini">Gemini</option><option value="groq">Groq</option></select><span className="muted">{health?.models?.[provider] || 'model unavailable'}</span></label>
    </div>
    <p className="note">Each Generate or Refine uses 1 AI call (2 if the first reply was invalid).</p>
    <div className="idea-chat-log" role="log" aria-live="polite" aria-label="Idea chat transcript" ref={transcript}>
      {!messages.length && <p className="empty">Tell me what kind of story you want, or change a setting above.</p>}
      {messages.map(message => <article className={`chat-message chat-${message.role}`} key={message.id}><strong>{message.role === 'user' ? 'You' : 'Idea chat'}</strong><p>{message.text}</p>{message.understood?.length > 0 && <div className="chat-chips" aria-label="Understood settings">{message.understood.map(item => <span className="badge" key={item}>{item}</span>)}</div>}{message.warnings?.map(item => <p className="inline-error" key={item}>{item}</p>)}{message.apply && <button className="primary" disabled={running} onClick={() => refine(message.instruction)}>Apply (1 AI call)</button>}</article>)}
    </div>
    <form className="idea-chat-compose" onSubmit={send}><label className="sr-only" htmlFor="idea-chat-message">Message</label><textarea id="idea-chat-message" value={draft} disabled={running} placeholder="Try: make 3 ideas, 4 parts, mystery" onChange={event => setDraft(event.target.value)} onKeyDown={event => { if (event.key === 'Enter' && !event.shiftKey) { event.preventDefault(); send(event) } }}/><button className="primary" disabled={running || !draft.trim()}>{running ? 'Working...' : 'Send'}</button></form>
    <div className="idea-chat-actions"><button className="primary" disabled={running} onClick={() => generate()}>Generate ideas</button>{running && <span className="muted" role="status"><i className="spinner"/> Working...</span>}</div>
    {isOffline && <p className="inline-error" role="status">Idea Chat is offline. Reconnect the backend to send or generate.</p>}
    {error && <p className="inline-error" role="alert">{error}</p>}
    {ideas.length > 0 && <section className="idea-chat-results" aria-label="Generated ideas"><h3>Ideas</h3>{ideas.map((idea, index) => <article className="idea-chat-result" key={`${idea.title}-${index}`}><div className="idea-chat-result-heading"><div><h4>{idea.title}</h4><span className="badge">{idea.genre}</span></div><button disabled={Boolean(saving) || running} onClick={() => save(idea)}>{saving === idea.title ? 'Saving...' : 'Save as series'}</button></div><p><strong>Hook:</strong> {idea.hook}</p><p>{idea.summary}</p><details><summary>{idea.parts?.length || 0} parts</summary><ol>{(idea.parts || []).map(part => <li key={part.n}><h4>Part {part.n}: {part.title}</h4><p>{part.beats}</p><p><strong>{part.resolution ? 'Resolution' : 'Cliffhanger'}:</strong> {partEnd(part)}</p><button disabled={running} onClick={() => onUsePart(idea, part)}>Use this part</button></li>)}</ol></details></article>)}</section>}
    <section className="idea-chat-series"><h3>Saved series</h3>{seriesError && <p className="inline-error" role="alert">{seriesError}</p>}{!series.length ? <p className="empty">No saved series yet.</p> : <ul>{series.map(item => <li key={item.id}><span><strong>{item.title}</strong><small>{item.parts_total ?? item.parts?.length ?? 0} parts {"\u00b7"} {item.genre}</small></span><button disabled={running || Boolean(saving)} onClick={() => open(item.id)}>Open</button><button disabled={running || Boolean(saving)} onClick={() => remove(item.id)}>Delete</button></li>)}</ul>}{openSeries && <p className="muted">Opened series in the ideas above.</p>}</section>
  </section>
}
