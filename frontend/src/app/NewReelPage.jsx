import { useEffect, useRef } from 'react'
import { Provider } from './Provider'
import { useAppContext } from './AppContext'
import { Board } from '../board/Board'
import { api } from '../api'

export function NewReelPage() {
  const { health, healthLoading, provider, setProvider, form, setForm, createReel, busy, ideaLoading, ideaError, suggestions,
    suggestionsError, suggestionLoading, makeSuggestions, loadSavedSuggestions, projects, projectsLoading, offline, error, retryToken, job, schedule, perform, refresh } = useAppContext()
  const ideaHeading = useRef(null)

  useEffect(() => { if (!offline) loadSavedSuggestions() }, [loadSavedSuggestions, offline, retryToken])
  function useIdea(idea) {
    setForm({ genre: idea.genre, idea: idea.idea, summary: '' })
    requestAnimationFrame(() => ideaHeading.current?.focus())
  }
  async function saveIdea(idea, source = 'manual') {
    try {
      await api.createIdea({ genre: idea.genre, idea: idea.idea, summary: idea.summary || null, source })
      await refresh()
      window.dispatchEvent(new CustomEvent('board-ideas-refresh', { detail: 'Idea saved to the board.' }))
    } catch (error) { window.dispatchEvent(new CustomEvent('board-ideas-refresh', { detail: `Could not save idea: ${error.message}` })) }
  }

  return <>
    <div className="page-title"><span className="eyebrow">CREATE AND ORGANISE</span><h1 tabIndex="-1">Creation Studio</h1></div>
    <Board projects={projects} projectsLoading={projectsLoading} offline={offline} error={error} job={job} schedule={schedule} perform={perform} provider={provider} refresh={refresh}/>
    <div className="new-grid">
      <section className="card workflow-card"><span className="eyebrow">START WITH A STORY</span><h2 ref={ideaHeading} tabIndex="-1">Idea</h2><p className="card-description">Turn your idea into a script and run it to approval.</p>
        {ideaError && !error && !offline && <p className="inline-error" role="alert">{ideaError}</p>}
        <form onSubmit={createReel}><label>Genre<input required value={form.genre} onChange={event => setForm({ ...form, genre: event.target.value })} placeholder="Mystery"/></label>
          <label>Idea<textarea required value={form.idea} onChange={event => setForm({ ...form, idea: event.target.value })} placeholder="A voice message arrives from tomorrow..."/></label>
          <label>Summary <span className="muted">optional</span><textarea value={form.summary} onChange={event => setForm({ ...form, summary: event.target.value })}/></label>
          <p className="muted">{provider === 'gemini' ? 'Gemini' : 'Groq'} | {health?.models?.[provider] || 'model unavailable'}</p><button className="primary" disabled={busy || ideaLoading}>{ideaLoading ? 'Creating...' : 'Create script and run to approval'}</button><button type="button" disabled={ideaLoading} onClick={() => saveIdea(form)}>Save idea to board</button>
        </form>
      </section>
      <section className="card workflow-card"><span className="eyebrow">FRESH STARTS</span><h2>Suggestions</h2><p className="card-description">Fresh story ideas based on recent genres and hooks.</p>
        {suggestionsError && !error && !offline && <p className="inline-error" role="alert">{suggestionsError}</p>}
        <button className="primary" disabled={busy || suggestionLoading} onClick={makeSuggestions}>{suggestionLoading ? 'Generating...' : 'Generate 5 ideas'}</button>
        {suggestions?.generated_at && <p className="muted">Generated {suggestions.generated_at}</p>}
        {suggestions?.ideas?.length ? <div className="suggestions">{suggestions.ideas.map((idea, index) => <article className="idea-card" key={`${idea.idea}-${index}`}><span className="eyebrow">{idea.genre}</span><p>{idea.idea}</p><button disabled={busy} onClick={() => useIdea(idea)}>Use this idea</button><button disabled={busy} onClick={() => saveIdea(idea, 'suggestion')}>Save to board</button></article>)}</div> : !suggestionLoading && <p className="empty">No ideas generated yet.</p>}
      </section>
      <section className="card workflow-card"><span className="eyebrow">MODEL</span><h2>Writing engine</h2><p className="card-description">Choose the model for ideas and suggestions.</p><Provider value={provider} setValue={setProvider} models={health?.models}/></section>
      <section className="card workflow-card"><span className="eyebrow">LOCAL SETUP</span><h2>Ready check</h2><p className="card-description">Tools and media found in this workspace.</p>
        {health ? <div className="ready-list"><span>{health.ffmpeg ? 'OK' : 'o'} FFmpeg</span><span>{health.ffprobe ? 'OK' : 'o'} ffprobe</span><span>{health.gemini_key ? 'OK' : 'o'} Gemini key</span><span>{health.groq_key ? 'OK' : 'o'} Groq key</span><span>Gameplay clips: {health.gameplay_clips ?? 0}</span><span>Music tracks: {health.music_tracks ?? 0} {!health.music_tracks && '(optional)'}</span></div>
          : offline || !healthLoading ? <p className="empty">Workspace checks will appear when the backend is reachable.</p> : <p className="empty">Checking tools...</p>}
      </section>
      <section className="card workflow-card disabled-card" aria-disabled="true"><span className="eyebrow">PLANNED</span><h2>Your own video <small>Coming soon</small></h2><p>Edit your own footage for the tech account. Planned for a later step.</p></section>
    </div>
  </>
}
