/* ============================================================
   MedIntel — API Client (js/api.js)
   All calls to backend at localhost:8000
   ============================================================ */

const API = 'http://localhost:8000';

async function _get(path) {
  const r = await fetch(API + path);
  if (!r.ok) throw new Error(`HTTP ${r.status} — ${path}`);
  return r.json();
}

async function _post(path, body) {
  const r = await fetch(API + path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  if (!r.ok) throw new Error(`HTTP ${r.status} — ${path}`);
  return r.json();
}

// ── Search & Suggest ────────────────────────────────────────
const MedAPI = {
  suggest: (q) => _get(`/api/services/suggest?q=${encodeURIComponent(q)}&limit=8`),

  search: (params) => {
    const p = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => { if (v !== null && v !== undefined && v !== '') p.set(k, v); });
    return _get(`/api/search?${p.toString()}`);
  },

  // ── Compare ────────────────────────────────────────────────
  compareService: (serviceId, clinicIds = null) => {
    let url = `/api/compare/service/${serviceId}`;
    if (clinicIds) url += `?clinic_ids=${clinicIds}`;
    return _get(url);
  },

  compareMatrix: (category, limit = 20) => {
    const p = new URLSearchParams({ limit });
    if (category) p.set('category', category);
    return _get(`/api/compare/matrix?${p.toString()}`);
  },

  priceHistory: (serviceId, clinicId = null) => {
    let url = `/api/compare/history/${serviceId}`;
    if (clinicId) url += `?clinic_id=${clinicId}`;
    return _get(url);
  },

  // ── Stats & Clinics ────────────────────────────────────────
  coverage: () => _get('/api/stats/coverage'),

  clinics: (city = '') => {
    const p = new URLSearchParams();
    if (city) p.set('city', city);
    return _get(`/api/clinics?${p.toString()}`);
  },

  clinic: (id) => _get(`/api/clinics/${id}`),

  // ── Admin ──────────────────────────────────────────────────
  ingestFile: (formData) =>
    fetch(API + '/api/admin/ingest', { method: 'POST', body: formData })
      .then(r => r.json()),

  unmatchedQueue: () => _get('/api/admin/unmatched?limit=50'),
};
