const DEFAULT_TIMEOUT_MS = 8000

export function isBackendUnavailable(error) {
  if (!error) return false
  if (error.name === 'AbortError' || error.name === 'TimeoutError' || error.code === 'ETIMEDOUT') return true
  if ([502, 503, 504].includes(error.status) || !error.status) return true
  return /ECONNREFUSED|failed to proxy|proxy error|network error|fetch failed/i.test(error.message || '')
}

async function request(path, options = {}) {
  const { timeoutMs = DEFAULT_TIMEOUT_MS, signal: callerSignal, ...fetchOptions } = options
  const controller = new AbortController()
  const abortFromCaller = () => controller.abort(callerSignal.reason)
  if (callerSignal?.aborted) abortFromCaller()
  else callerSignal?.addEventListener('abort', abortFromCaller, { once: true })
  const timer = window.setTimeout(() => controller.abort(new DOMException('Request timed out', 'TimeoutError')), timeoutMs)
  try {
    const response = await fetch(path, { ...fetchOptions, signal: controller.signal })
    const data = await response.json().catch(() => ({}))
    if (!response.ok) {
      const detail = data.detail
      const message = detail?.message || detail?.error || (typeof detail === 'string' ? detail : detail ? JSON.stringify(detail) : data.error || `Request failed (${response.status})`)
      const error = new Error(message)
      error.status = response.status
      error.detail = detail
      throw error
    }
    return data
  } catch (error) {
    if (controller.signal.aborted && !callerSignal?.aborted) {
      const timeoutError = new Error(`Request timed out after ${timeoutMs / 1000} seconds`)
      timeoutError.name = 'TimeoutError'
      throw timeoutError
    }
    throw error
  } finally {
    window.clearTimeout(timer)
    callerSignal?.removeEventListener('abort', abortFromCaller)
  }
}

export const api = {
  health: () => request('/api/health'),
  projects: () => request('/api/projects'),
  project: (id) => request(`/api/projects/${encodeURIComponent(id)}`),
  job: () => request('/api/jobs/current'),
  analytics: () => request('/api/analytics'),
  schedule: () => request('/api/schedule'),
  calendar: (month) => request(`/api/calendar?month=${encodeURIComponent(month)}`),
  suggestions: () => request('/api/suggestions'),
  create: (body) => request('/api/projects', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }),
  action: (id, path, method = 'POST', body) => request(`/api/projects/${encodeURIComponent(id)}/${path}`, { method, headers: { 'Content-Type': 'application/json' }, ...(body ? { body: JSON.stringify(body) } : {}) }),
  generateSuggestions: (provider) => request('/api/suggestions/generate', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ provider }) }),
  ideaChatParse: (text, settings) => request('/api/ideachat/parse', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ text, settings }) }),
  ideaChatGenerate: (provider, settings, notes = '') => request('/api/ideachat/generate', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ provider, settings, notes }) }),
  ideaChatRefine: (provider, settings, ideas, instruction) => request('/api/ideachat/refine', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ provider, settings, ideas, instruction }) }),
  series: () => request('/api/series'),
  createSeries: (idea, settings) => request('/api/series', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ idea, settings }) }),
  getSeries: (id) => request(`/api/series/${encodeURIComponent(id)}`),
  deleteSeries: (id) => request(`/api/series/${encodeURIComponent(id)}`, { method: 'DELETE' }),
}
