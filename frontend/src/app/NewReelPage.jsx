import { lazy, Suspense, useEffect, useRef } from 'react'
import { Provider } from './Provider'
import { useAppContext } from './AppContext'

const IdeaChat = lazy(() => import('./IdeaChat.jsx').then(module => ({ default: module.IdeaChat })))

export function NewReelPage() {
  const { health, healthLoading, provider, setProvider, form, setForm, createReel, busy, ideaLoading, ideaError, suggestions,
    suggestionsError, suggestionLoading, makeSuggestions, loadSavedSuggestions, projects, projectsLoading, openProject, offline, error, retryToken } = useAppContext()
  const ideaHeading = useRef(null)
  const ideaSection = useRef(null)
  const label = value => (value || 'unknown').replaceAll('_', ' ')
  const recent = projects.filter(project => project.status !== 'invalid' && project.status !== 'posted')
    .sort((a, b) => (b.created_at || '').localeCompare(a.created_at || '')).slice(0, 5)

  useEffect(() => { if (!offline) loadSavedSuggestions() }, [loadSavedSuggestions, offline, retryToken])
  function useIdea(idea) {
    setForm({ genre: idea.genre, idea: idea.idea, summary: '' })
    requestAnimationFrame(() => ideaHeading.current?.focus())
  }
  function usePart(idea, part) {
    const facts = [idea.bible?.logline, idea.bible?.setting, ...(idea.bible?.facts_to_keep || []), part.beats, part.resolution || part.cliffhanger].filter(Boolean)
    setForm({ genre: idea.genre || '', idea: `${part.title}: ${idea.hook || ''}`.slice(0, 600), summary: facts.join(' ').slice(0, 400) })
    ideaSection.current?.scrollIntoView({ behavior: 'smooth', block: 'start' })
    requestAnimationFrame(() => ideaHeading.current?.focus())
  }
  return <>
    <div className="page-title"><span className="eyebrow">CREATE AND ORGANISE</span><h1 tabIndex="-1">Creation Studio</h1></div>
    <div className="new-grid">
      <Suspense fallback={<section className="card workflow-card idea-chat-card" aria-busy="true"><span className="spinner"/> Loading Idea chat...</section>}><IdeaChat provider={provider} setProvider={setProvider} health={health} offline={offline} onUsePart={usePart}/></Suspense>
      <section className="card workflow-card" ref={ideaSection}><span className="eyebrow">START WITH A STORY</span><h2 ref={ideaHeading} tabIndex="-1">Idea</h2><p className="card-description">Turn your idea into a script and run it to approval.</p>
        {ideaError && !error && !offline && <p className="inline-error" role="alert">{ideaError}</p>}
        <form onSubmit={createReel}><label>Genre<input required value={form.genre} onChange={event => setForm({ ...form, genre: event.target.value })} placeholder="Mystery"/></label>
          <label>Idea<textarea required value={form.idea} onChange={event => setForm({ ...form, idea: event.target.value })} placeholder="A voice message arrives from tomorrow..."/></label>
          <label>Summary <span className="muted">optional</span><textarea value={form.summary} onChange={event => setForm({ ...form, summary: event.target.value })}/></label>
          <p className="muted">{provider === 'gemini' ? 'Gemini' : 'Groq'} | {health?.models?.[provider] || 'model unavailable'}</p><button className="primary" disabled={busy || ideaLoading}>{ideaLoading ? 'Creating...' : 'Create script and run to approval'}</button>
        </form>
      </section>
      <section className="card workflow-card"><span className="eyebrow">FRESH STARTS</span><h2>Suggestions</h2><p className="card-description">Fresh story ideas based on recent genres and hooks.</p>
        {suggestionsError && <p className="inline-error" role="alert">{suggestionsError}</p>}
        <button className="primary" disabled={busy || suggestionLoading} onClick={makeSuggestions}>{suggestionLoading ? 'Generating...' : 'Generate 5 ideas'}</button>
        {suggestions?.generated_at && <p className="muted">Generated {suggestions.generated_at}</p>}
        {suggestions?.ideas?.length ? <div className="suggestions">{suggestions.ideas.map((idea, index) => <article className="idea-card" key={`${idea.idea}-${index}`}><span className="eyebrow">{idea.genre}</span><p>{idea.idea}</p><button disabled={busy} onClick={() => useIdea(idea)}>Use this idea</button></article>)}</div> : !suggestionLoading && <p className="empty">No ideas generated yet.</p>}
      </section>
      <section className="card workflow-card"><span className="eyebrow">MODEL</span><h2>Writing engine</h2><p className="card-description">Choose the model for ideas and suggestions.</p><Provider value={provider} setValue={setProvider} models={health?.models}/></section>
      <section className="card workflow-card"><span className="eyebrow">LOCAL SETUP</span><h2>Ready check</h2><p className="card-description">Tools and media found in this workspace.</p>
        {health ? <div className="ready-list"><span>{health.ffmpeg ? 'OK' : 'o'} FFmpeg</span><span>{health.ffprobe ? 'OK' : 'o'} ffprobe</span><span>{health.gemini_key ? 'OK' : 'o'} Gemini key</span><span>{health.groq_key ? 'OK' : 'o'} Groq key</span><span>Gameplay clips: {health.gameplay_clips ?? 0}</span><span>Music tracks: {health.music_tracks ?? 0} {!health.music_tracks && '(optional)'}</span></div>
          : offline || !healthLoading ? <p className="empty">Workspace checks will appear when the backend is reachable.</p> : <p className="empty">Checking tools...</p>}
      </section>
      <section className="card workflow-card"><span className="eyebrow">YOUR PIPELINE</span><h2>In progress</h2><p className="card-description">Your five most recent projects that are not posted.</p>
        {projectsLoading ? <p className="empty">Loading projects...</p> : recent.map(project => <div className="progress-row" key={project.id}><span>{project.hook || project.idea || project.id}</span><span className={`badge status-${project.status}`}>{label(project.status)}</span><button onClick={() => openProject(project.id)}>Open</button></div>)}
        {!projectsLoading && !recent.length && <p className="empty">Nothing in progress.</p>}
      </section>
      <section className="card workflow-card disabled-card" aria-disabled="true"><span className="eyebrow">PLANNED</span><h2>Your own video <small>Coming soon</small></h2><p>Edit your own footage for the tech account. Planned for a later step.</p></section>
    </div>
  </>
}
