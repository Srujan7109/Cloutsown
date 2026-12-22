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
      const message = detail?.error || (typeof detail === 'string' ? detail : detail ? JSON.stringify(detail) : data.error || `Request failed (${response.status})`)
      const error = new Error(message)
      error.status = response.status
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
  ideas: () => request('/api/ideas'),
  createIdea: (body) => request('/api/ideas', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }),
  updateIdea: (id, body) => request(`/api/ideas/${encodeURIComponent(id)}`, { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }),
  deleteIdea: (id) => request(`/api/ideas/${encodeURIComponent(id)}`, { method: 'DELETE' }),
  startIdea: (id, provider) => request(`/api/ideas/${encodeURIComponent(id)}/start`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ provider }) }),
  project: (id) => request(`/api/projects/${encodeURIComponent(id)}`),
  job: () => request('/api/jobs/current'),
  analytics: () => request('/api/analytics'),
  schedule: () => request('/api/schedule'),
  calendar: (month) => request(`/api/calendar?month=${encodeURIComponent(month)}`),
  suggestions: () => request('/api/suggestions'),
  create: (body) => request('/api/projects', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }),
  action: (id, path, method = 'POST', body) => request(`/api/projects/${encodeURIComponent(id)}/${path}`, { method, headers: { 'Content-Type': 'application/json' }, ...(body ? { body: JSON.stringify(body) } : {}) }),
  generateSuggestions: (provider) => request('/api/suggestions/generate', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ provider }) }),
}
