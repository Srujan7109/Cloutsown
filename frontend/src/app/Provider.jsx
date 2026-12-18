export function Provider({ value, setValue, models }) {
  return <label>Writing provider<select value={value} onChange={event => setValue(event.target.value)}><option value="gemini">Gemini</option><option value="groq">Groq</option></select><span className="muted">Configured model: {models?.[value] || 'unavailable'}</span></label>
}
