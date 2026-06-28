const BASE = 'http://localhost:8000'

async function get(path) {
  const res = await fetch(`${BASE}${path}`)
  if (!res.ok) throw new Error(`API error: ${res.status}`)
  return res.json()
}

async function post(path, body) {
  const res = await fetch(`${BASE}${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  if (!res.ok) throw new Error(`API error: ${res.status}`)
  return res.json()
}

async function postForm(path, formData) {
  const res = await fetch(`${BASE}${path}`, {
    method: 'POST',
    body: formData,
  })
  if (!res.ok) throw new Error(`API error: ${res.status}`)
  return res.json()
}

export const api = {
  suggest: (q) => get(`/api/services/suggest?q=${encodeURIComponent(q || 'a')}`),
  search: (service_id) => get(`/api/search?service_id=${service_id}`),
  compareService: (service_id) => get(`/api/compare/service/${service_id}`),
  compareMatrix: (category, limit = 20) => get(`/api/compare/matrix?category=${encodeURIComponent(category)}&limit=${limit}`),
  history: (service_id) => get(`/api/compare/history/${service_id}`),
  coverage: () => get('/api/stats/coverage'),
  clinics: () => get('/api/clinics'),
  clinic: (id) => get(`/api/clinics/${id}`),
  unmatched: () => get('/api/admin/unmatched'),
  ingestDocument: (file, clinic_id, source_year) => {
  const f = new FormData()
  f.append('file', file)
  f.append('clinic_id', clinic_id)
  f.append('source_year', source_year)
  return postForm('/api/admin/ingest', f)
},
  resolveUnmatched: (id, service_id) => postForm(`/api/admin/unmatched/${id}/resolve`, (() => { const f = new FormData(); f.append('service_id', service_id); return f })()),
  ignoreUnmatched: (id) => postForm(`/api/admin/unmatched/${id}/ignore`, new FormData()),
  ingestLogs: () => get('/api/admin/ingest-logs'),
  ingestWeb: (source, clinic_id) => postForm('/api/admin/ingest/web', (() => { const f = new FormData(); f.append('source', source); f.append('clinic_id', clinic_id); return f })()),
}
