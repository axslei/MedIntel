import { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts'
import { api } from '../api'
import Navbar from '../components/Navbar'
import Footer from '../components/Footer'

function fmt(n) { 
  const num = Math.round(Number(n))
  return isNaN(num) ? '—' : num.toLocaleString('ru-KZ') 
}

const COLORS = ['#334D58', '#5C6B4D', '#775351', '#8A5A1D', '#4F5D75', '#6E7B7F', '#8D6A4B', '#4C6A78']

function buildChartData(clinics, years) {
  return years.map(year => {
    const row = { year: String(year) }
    clinics.forEach(c => {
      const point = c.points.find(p => p.year === year)
      if (point) row[c.clinic_name] = point.price_kzt
    })
    return row
  })
}

const CustomTooltip = ({ active, payload, label }) => {
  if (!active || !payload?.length) return null
  return (
    <div style={{ background: '#fff', border: '1px solid #e5e5e5', borderRadius: 10, padding: '12px 16px', fontSize: 13, boxShadow: '0 4px 16px rgba(0,0,0,0.08)' }}>
      <div style={{ fontWeight: 600, marginBottom: 8, color: '#1a1a1a' }}>Год {label}</div>
      {payload.map((p, i) => (
        <div key={i} style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 4 }}>
          <div style={{ width: 8, height: 8, borderRadius: '50%', background: p.color }} />
          <span style={{ color: '#555', maxWidth: 160, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{p.name}</span>
          <span style={{ marginLeft: 'auto', fontWeight: 500, paddingLeft: 12 }}>{fmt(p.value)} ₸</span>
        </div>
      ))}
    </div>
  )
}

export default function ComparePage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [data, setData] = useState(null)
  const [history, setHistory] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    if (!id) return
    Promise.all([api.compareService(id), api.history(id)])
      .then(([cmp, hist]) => { setData(cmp); setHistory(hist) })
      .catch(console.error)
      .finally(() => setLoading(false))
  }, [id])

  if (loading) return <><Navbar /><div className="loading">Загрузка сравнения...</div><Footer /></>

  const clinics = data?.clinics || []
  const service = data?.service || {}
  const stats = data?.stats || {}
  const maxPrice = stats.max || 1

  const histClinics = (history?.clinics || []).filter(c => c.points?.length > 1)
  const years = history?.years_available || []
  const chartData = buildChartData(histClinics, years)

  function vsMedian(delta) {
    if (delta == null) return { label: '—', cls: 'neutral-text' }
    const d = Number(delta)
    if (d < -1) return { label: `-${fmt(Math.abs(d))} ₸`, cls: 'below' }
    if (d > 1) return { label: `+${fmt(d)} ₸`, cls: 'above' }
    return { label: 'По медиане', cls: 'neutral-text' }
  }

  return (
    <>
      <Navbar />
      <div className="page" style={{ paddingTop: 28 }}>
        <div className="breadcrumb">
          <button onClick={() => navigate('/')} style={{ background: 'none', border: 'none', color: '#888', cursor: 'pointer', fontSize: 12, textTransform: 'uppercase', letterSpacing: '0.05em' }}>Поиск</button>
          <span>›</span>
          <span>{service.name_ru || id}</span>
        </div>

        <h1 style={{ fontSize: 26, fontWeight: 600, marginBottom: 6 }}>{service.name_ru || id}</h1>
        {stats.median && (
          <p style={{ fontSize: 14, color: '#666', marginBottom: 28 }}>
            Цены сравниваются по всем партнёрским клиникам. Медиана рынка:{' '}
            <strong style={{ color: 'var(--blue)' }}>{fmt(stats.median)} ₸</strong>
            {stats.savings_pct && (
              <span style={{ color: '#555', marginLeft: 10 }}>
                До {stats.savings_pct?.toFixed(1)}% ниже максимума рынка.
              </span>
            )}
          </p>
        )}

        {/* Шкала цен */}
        <div className="card" style={{ marginBottom: 20 }}>
          <div style={{ fontSize: 11, fontWeight: 500, color: '#888', textTransform: 'uppercase', letterSpacing: '0.06em', marginBottom: 16 }}>
            Относительная шкала цен
          </div>
          {clinics.map((r, i) => (
            <div className="bar-row" key={i}>
              <div className="bar-label-row">
                <span style={{ color: r.is_cheapest ? 'var(--green)' : '#555' }}>{r.clinic_name}</span>
                <span style={{ fontWeight: 500 }}>{fmt(r.price_kzt)} ₸</span>
              </div>
              <div className="bar-track">
                <div className="bar-fill" style={{
                  width: `${(r.price_kzt / maxPrice) * 100}%`,
                  background: r.is_cheapest ? 'var(--positive)' : r.is_most_expensive ? 'var(--danger)' : 'var(--accent)',
                  opacity: 1,
                }} />
              </div>
            </div>
          ))}
        </div>

        {/* График истории цен */}
        {histClinics.length > 0 && (
          <div className="card" style={{ marginBottom: 20 }}>
            <div style={{ fontSize: 15, fontWeight: 500, marginBottom: 4 }}>История цен</div>
            <div style={{ fontSize: 13, color: '#888', marginBottom: 20 }}>
              {histClinics.length} клиник с историческими данными за {years.length} лет
            </div>
            <ResponsiveContainer width="100%" height={280}>
              <LineChart data={chartData} margin={{ top: 4, right: 16, left: 8, bottom: 4 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                <XAxis
                  dataKey="year"
                  tick={{ fontSize: 12, fill: '#888' }}
                  axisLine={{ stroke: '#e5e5e5' }}
                  tickLine={false}
                />
                <YAxis
                  tick={{ fontSize: 12, fill: '#888' }}
                  axisLine={false}
                  tickLine={false}
                  tickFormatter={v => `${fmt(v)} ₸`}
                  width={90}
                />
                <Tooltip content={<CustomTooltip />} />
                <Legend
                  wrapperStyle={{ fontSize: 12, paddingTop: 16 }}
                  formatter={(value) => value.length > 25 ? value.slice(0, 25) + '…' : value}
                />
                {histClinics.map((c, i) => (
                  <Line
                    key={c.clinic_name}
                    type="monotone"
                    dataKey={c.clinic_name}
                    stroke={COLORS[i % COLORS.length]}
                    strokeWidth={2}
                    dot={{ r: 4, fill: COLORS[i % COLORS.length] }}
                    activeDot={{ r: 6 }}
                    connectNulls
                  />
                ))}
              </LineChart>
            </ResponsiveContainer>

            {/* Сводка по трендам */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(200px, 1fr))', gap: 10, marginTop: 20, paddingTop: 20, borderTop: '1px solid #f0f0f0' }}>
              {histClinics.map((c, i) => (
                <div key={i} style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                  <div style={{ width: 10, height: 10, borderRadius: '50%', background: COLORS[i % COLORS.length], flexShrink: 0 }} />
                  <div>
                    <div style={{ fontSize: 12, fontWeight: 500, color: '#1a1a1a' }}>{c.clinic_name.split('(')[0].trim()}</div>
                    <div style={{ fontSize: 11, color: c.trend === 'up' ? 'var(--red)' : 'var(--green)' }}>
                      {c.trend === 'up' ? '↑' : '↓'} {fmt(Math.abs(c.change_kzt))} ₸ ({c.change_pct?.toFixed(1)}%)
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Таблица */}
        <div className="card" style={{ padding: 0, overflow: 'hidden', marginBottom: 20 }}>
          <table className="data-table">
            <thead>
              <tr>
                <th>Клиника</th>
                <th>Город</th>
                <th>Цена</th>
                <th>К медиане</th>
                <th>Статус</th>
              </tr>
            </thead>
            <tbody>
              {clinics.map((r, i) => {
                const vm = vsMedian(r.delta_vs_median)
                return (
                  <tr key={i}>
                    <td>
                      <div style={{ fontWeight: r.is_cheapest ? 500 : 400 }}>{r.clinic_name}</div>
                      {r.is_cheapest && <div style={{ fontSize: 12, color: 'var(--green)' }}>✓ Лучшая цена</div>}
                      {r.is_most_expensive && <div style={{ fontSize: 12, color: 'var(--red)' }}>↑ Самая высокая</div>}
                    </td>
                    <td style={{ color: '#888' }}>{r.city}</td>
                    <td style={{ fontWeight: 500, color: r.is_cheapest ? 'var(--green)' : '#1a1a1a' }}>{fmt(r.price_kzt)} ₸</td>
                    <td className={vm.cls}>{vm.label}</td>
                    <td>
                      <span className="badge badge-green">Актуально</span>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>

        {/* Инфо-карточки */}
        <div className="info-cards">
          <div className="info-card">
            <div className="info-card-icon">
              <svg width="16" height="16" fill="none" stroke="#185FA5" strokeWidth="1.75" viewBox="0 0 24 24">
                <polyline points="22 7 13.5 15.5 8.5 10.5 2 17"/>
                <polyline points="16 7 22 7 22 13"/>
              </svg>
            </div>
            <div className="info-card-title">Разброс цен</div>
            <div className="info-card-body">₸{fmt(stats.spread_kzt)} между минимальной и максимальной ценой на рынке.</div>
          </div>
          <div className="info-card">
            <div className="info-card-icon">
              <svg width="16" height="16" fill="none" stroke="#185FA5" strokeWidth="1.75" viewBox="0 0 24 24">
                <path d="M3 9l9-7 9 7v11a2 2 0 01-2 2H5a2 2 0 01-2-2z"/>
                <polyline points="9 22 9 12 15 12 15 22"/>
              </svg>
            </div>
            <div className="info-card-title">Клиники сравнены</div>
            <div className="info-card-body">{stats.clinic_count} клиник проиндексировано для этой услуги по Казахстану.</div>
          </div>
          <div className="info-card">
            <div className="info-card-icon">
              <svg width="16" height="16" fill="none" stroke="#185FA5" strokeWidth="1.75" viewBox="0 0 24 24">
                <path d="M20.59 13.41l-7.17 7.17a2 2 0 01-2.83 0L2 12V2h10l8.59 8.59a2 2 0 010 2.82z"/>
                <line x1="7" y1="7" x2="7.01" y2="7"/>
              </svg>
            </div>
            <div className="info-card-title">Возможная экономия</div>
            <div className="info-card-body">₸{fmt(stats.savings_vs_median)} экономии при выборе самой дешёвой клиники вместо медианной.</div>
          </div>
        </div>
      </div>
      <Footer />
    </>
  )
}