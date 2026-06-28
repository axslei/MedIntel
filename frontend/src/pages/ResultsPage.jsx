import { useState, useEffect } from 'react'
import { useSearchParams, useNavigate } from 'react-router-dom'
import { api } from '../api'
import Navbar from '../components/Navbar'
import Footer from '../components/Footer'

function fmt(n) { return Math.round(Number(n)).toLocaleString('ru-KZ') }

const CITIES = ['Все города', 'Алматы', 'Астана', 'Шымкент']
const SORT_OPTIONS = [
  { label: 'Сначала дешевле', value: 'price_asc' },
  { label: 'Сначала дороже', value: 'price_desc' },
  { label: 'По релевантности', value: 'match' },
]

const filterSelectStyle = {
  border: '1px solid #e0e0e0',
  borderRadius: 8,
  padding: '8px 12px',
  fontSize: 13,
  fontFamily: 'inherit',
  color: '#1a1a1a',
  background: '#fff',
  outline: 'none',
  cursor: 'pointer',
}

export default function ResultsPage() {
  const [params] = useSearchParams()
  const navigate = useNavigate()
  const service_id = params.get('service_id')
  const name = params.get('name') || ''
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [query, setQuery] = useState(name)

  const [city, setCity] = useState('Все города')
  const [maxPrice, setMaxPrice] = useState('')
  const [sort, setSort] = useState('price_asc')

  useEffect(() => {
    if (!service_id) return
    setLoading(true)
    api.search(service_id).then(setData).catch(console.error).finally(() => setLoading(false))
  }, [service_id])

  function vsMedian(price, median) {
    const diff = ((price - median) / median * 100).toFixed(1)
    if (diff < -1) return { label: `${Math.abs(diff)}% ниже медианы`, cls: 'below' }
    if (diff > 1)  return { label: `${diff}% выше медианы`, cls: 'above' }
    return { label: 'По медианной цене', cls: 'neutral-text' }
  }

  const activeFilterCount = [city !== 'Все города', !!maxPrice].filter(Boolean).length

  function clearFilters() {
    setCity('Все города')
    setMaxPrice('')
    setSort('price_asc')
  }

  const filtered = (data?.results || [])
    .filter(r => city === 'Все города' || r.city === city)
    .filter(r => !maxPrice || r.price_kzt <= Number(maxPrice))
    .sort((a, b) => {
      if (sort === 'price_asc') return a.price_kzt - b.price_kzt
      if (sort === 'price_desc') return b.price_kzt - a.price_kzt
      return b.match_score - a.match_score
    })

  return (
    <>
      <Navbar />
      <div className="page" style={{ paddingTop: 28 }}>
        <div className="search-pill" style={{ marginBottom: 28, maxWidth: 600 }}>
          <svg width="16" height="16" fill="none" stroke="#9CA3AF" strokeWidth="2" viewBox="0 0 24 24">
            <circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/>
          </svg>
          <input value={query} onChange={e => setQuery(e.target.value)} placeholder="Повторный поиск..." />
          <button className="search-btn" onClick={() => navigate('/')}>Изменить</button>
        </div>

        {loading && <div className="loading">Загрузка цен...</div>}

        {!loading && data && (
          <>
            <div className="stat-grid">
              {[
                { label: 'Минимум',  value: `${fmt(data.stats.min)} ₸` },
                { label: 'Медиана',  value: `${fmt(data.stats.median)} ₸` },
                { label: 'Максимум', value: `${fmt(data.stats.max)} ₸` },
                { label: 'Разброс',  value: `${data.stats.spread_pct != null ? data.stats.spread_pct.toFixed(1) : '—'}%` },
              ].map(s => (
                <div className="stat-card" key={s.label}>
                  <div className="stat-label">{s.label}</div>
                  <div className="stat-value">{s.value}</div>
                </div>
              ))}
            </div>

            <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 16, flexWrap: 'wrap' }}>
              <select value={city} onChange={e => setCity(e.target.value)} style={filterSelectStyle}>
                {CITIES.map(c => <option key={c} value={c}>{c}</option>)}
              </select>

              <input
                type="number"
                placeholder="Макс. цена ₸"
                value={maxPrice}
                onChange={e => setMaxPrice(e.target.value)}
                style={{ ...filterSelectStyle, width: 140 }}
              />

              <select value={sort} onChange={e => setSort(e.target.value)} style={{ ...filterSelectStyle, marginLeft: 'auto' }}>
                {SORT_OPTIONS.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
              </select>

              {activeFilterCount > 0 && (
                <button onClick={clearFilters} style={{ background: 'none', border: 'none', color: 'var(--blue)', fontSize: 13, cursor: 'pointer' }}>
                  Сбросить ({activeFilterCount})
                </button>
              )}
            </div>

            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 16 }}>
              <h2 style={{ fontSize: 20, fontWeight: 700, letterSpacing: '-0.02em' }}>
                {filtered.length} результатов для &ldquo;{data.service?.name_ru || name}&rdquo;
                {activeFilterCount > 0 && <span style={{ fontSize: 13, color: '#888', fontWeight: 400, marginLeft: 8 }}>· с фильтром</span>}
              </h2>
              <button
                style={{ background: 'none', border: '1.5px solid #e0e0e0', borderRadius: 8, padding: '7px 14px', fontSize: 13, color: '#555', fontWeight: 500 }}
                onClick={() => navigate(`/compare/${service_id}`)}
              >
                Сравнить все →
              </button>
            </div>

            {filtered.length === 0 ? (
              <div className="empty">
                Ничего не найдено по выбранным фильтрам.{' '}
                <button onClick={clearFilters} style={{ color: 'var(--blue)', background: 'none', border: 'none', cursor: 'pointer' }}>
                  Сбросить фильтры
                </button>
              </div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                {filtered.map((r, i) => {
                  const vm = vsMedian(r.price_kzt, data.stats.median)
                  return (
                    <div key={i} className={`result-card ${r.is_cheapest ? 'best' : ''}`}>
                      <div className={`result-icon ${r.is_cheapest ? '' : 'neutral'}`}>
                        <svg width="18" height="18" fill="none" stroke="currentColor" strokeWidth="1.5" viewBox="0 0 24 24">
                          <path d="M3 9l9-7 9 7v11a2 2 0 01-2 2H5a2 2 0 01-2-2z"/>
                          <polyline points="9 22 9 12 15 12 15 22"/>
                        </svg>
                      </div>
                      <div style={{ flex: 1, minWidth: 0 }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 4, flexWrap: 'wrap' }}>
                          <span className="result-name">{r.clinic_name}</span>
                          {r.is_cheapest && <span className="badge badge-blue">Лучшая цена</span>}
                          {r.freshness === 'fresh' && <span className="badge badge-green">Актуально</span>}
                        </div>
                        <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap', alignItems: 'center' }}>
                          <span className={`result-sub ${vm.cls}`}>{vm.label}</span>
                          {r.city && <span style={{ fontSize: 12, color: '#aaa', display: 'flex', alignItems: 'center', gap: 4 }}><svg width="12" height="12" fill="none" stroke="currentColor" strokeWidth="1.6" viewBox="0 0 24 24"><path d="M12 21s-6-5.2-6-10a6 6 0 1112 0c0 4.8-6 10-6 10z"/><circle cx="12" cy="11" r="2.5"/></svg>{r.city}</span>}
                          {r.address && <span style={{ fontSize: 12, color: '#aaa' }}>{r.address}</span>}
                          {r.phone && <span style={{ fontSize: 12, color: '#aaa', display: 'flex', alignItems: 'center', gap: 4 }}><svg width="12" height="12" fill="none" stroke="currentColor" strokeWidth="1.6" viewBox="0 0 24 24"><path d="M22 16.92v3a2 2 0 01-2.18 2 19.8 19.8 0 01-8.63-3.07 19.5 19.5 0 01-6-6A19.8 19.8 0 012 3.18 2 2 0 014 1h3a2 2 0 012 1.72c.12.9.33 1.77.63 2.6a2 2 0 01-.45 2.11L7.1 8.1a16 16 0 006.8 6.8l.67-.68a2 2 0 012.11-.45c.83.3 1.7.51 2.6.63A2 2 0 0122 16.92z"/></svg>{r.phone}</span>}
                        </div>
                      </div>
                      <div className="result-price">
                        <div className="result-price-label">От</div>
                        <div className={`result-price-value ${r.is_cheapest ? 'cheapest' : ''}`}>
                          {fmt(r.price_kzt)} ₸
                        </div>
                      </div>
                    </div>
                  )
                })}
              </div>
            )}
          </>
        )}

        {!loading && !data && (
          <div className="empty">Ничего не найдено. Попробуйте другой запрос.</div>
        )}
      </div>
      <Footer />
    </>
  )
}