async function request(path, options) {
  const response = await fetch(path, options)
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    const detail = data.detail
    const message = detail?.error || (typeof detail === 'string' ? detail : detail ? JSON.stringify(detail) : data.error || `Request failed (${response.status})`)
    const error = new Error(message)
    error.status = response.status
    throw error
  }
  return data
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
}
