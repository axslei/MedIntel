import { useState, useEffect } from 'react'
import { api } from '../api'
import Navbar from '../components/Navbar'
import Footer from '../components/Footer'

function fmt(n) { return Number(n).toLocaleString('ru-KZ') }

export default function StatsPage() {
  const [coverage, setCoverage] = useState(null)
  const [logs, setLogs] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    api.coverage()
      .then(cov => { setCoverage(cov); setLogs(cov.recent_ingest || []) })
      .catch(console.error)
      .finally(() => setLoading(false))
  }, [])

  function statusBadge(status) {
    if (!status) return null
    const s = status.toLowerCase()
    if (s === 'success') return <span className="badge badge-green">Успешно</span>
    if (s === 'failed' || s === 'error') return <span className="badge badge-red">Ошибка</span>
    return <span className="badge badge-amber">Обработка</span>
  }

  function cleanSource(src) {
    if (!src) return 'Неизвестно'
    if (src === 'invitro') return 'Invitro.kz (парсинг сайта)'
    const parts = src.replace(/\\/g, '/').split('/')
    return parts[parts.length - 1] || src
  }

  return (
    <>
      <Navbar />
      <div className="page" style={{ paddingTop: 36 }}>
        <h1 style={{ fontSize: 24, fontWeight: 600, letterSpacing: '-0.02em', marginBottom: 4 }}>Дашборд охвата</h1>
        <p style={{ fontSize: 13.5, color: 'var(--ink-3)', marginBottom: 28 }}>Актуальный статус охвата по всем клиникам-партнёрам.</p>

        {loading && <div className="loading">Загрузка дашборда...</div>}

        {!loading && coverage && (
          <>
            {/* Stat cards */}
            <div className="stat-grid">
              <div className="stat-card">
                <div className="stat-label">Всего цен проиндексировано</div>
                <div className="stat-value">{fmt(coverage.total_prices)}</div>
              </div>
              <div className="stat-card">
                <div className="stat-label">Клиник охвачено</div>
                <div className="stat-value">{coverage.clinics}</div>
              </div>
              <div className="stat-card">
                <div className="stat-label">Процент совпадений</div>
                <div className="stat-value blue">{coverage.match_rate_pct?.toFixed(1)}%</div>
              </div>
              <div className="stat-card">
                <div className="stat-label">Несопоставленных в ожидании</div>
                <div className="stat-value" style={{ color: coverage.unmatched_pending > 0 ? 'var(--danger)' : 'var(--ink-1)' }}>
                  {coverage.unmatched_pending}
                </div>
              </div>
            </div>

            {/* Two columns — auto-stacks on mobile */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: 16 }}>

              {/* Services per category */}
              <div className="card">
                <div style={{ fontSize: 14.5, fontWeight: 500, marginBottom: 18, color: 'var(--ink-1)' }}>Услуги по категориям</div>
                {coverage.categories && Object.keys(coverage.categories).length > 0 ? (
                  Object.entries(coverage.categories).map(([name, count]) => (
                    <div className="bar-row" key={name}>
                      <div className="bar-label-row">
                        <span>{name}</span>
                        <span style={{ fontWeight: 500 }}>{fmt(count)}</span>
                      </div>
                      <div className="bar-track">
                        <div className="bar-fill" style={{ width: `${(count / Math.max(...Object.values(coverage.categories))) * 100}%` }} />
                      </div>
                    </div>
                  ))
                ) : (
                  <div style={{ color: 'var(--ink-4)', fontSize: 13.5 }}>Данные по категориям отсутствуют.</div>
                )}
              </div>

              {/* Recent ingest logs */}
              <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
                <div style={{ padding: '16px 18px', fontSize: 14.5, fontWeight: 500, borderBottom: '1px solid var(--border-lt)', color: 'var(--ink-1)' }}>
                  Недавно загруженные файлы
                </div>
                {logs.length > 0 ? logs.slice(0, 6).map((l, i) => (
                  <div
                    key={i}
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      gap: 10,
                      padding: '11px 18px',
                      borderBottom: i < Math.min(logs.length, 6) - 1 ? '1px solid var(--border-lt)' : 'none',
                    }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', gap: 10, minWidth: 0, flex: 1 }}>
                      <svg width="14" height="14" fill="none" stroke="var(--ink-4)" strokeWidth="1.5" viewBox="0 0 24 24" style={{ flexShrink: 0 }}>
                        <path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z"/>
                        <polyline points="14 2 14 8 20 8"/>
                      </svg>
                      <div style={{ minWidth: 0 }}>
                        <div style={{ fontSize: 13, fontWeight: 500, color: 'var(--ink-1)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                          {cleanSource(l.filename || l.file || l.source)}
                        </div>
                        {l.records_added != null && (
                          <div style={{ fontSize: 11.5, color: 'var(--ink-3)', marginTop: 1 }}>
                            +{l.records_added} записей
                          </div>
                        )}
                      </div>
                    </div>
                    <div style={{ flexShrink: 0 }}>
                      {statusBadge(l.status)}
                    </div>
                  </div>
                )) : (
                  <div style={{ padding: '20px 18px', color: 'var(--ink-4)', fontSize: 13.5 }}>Логи загрузки отсутствуют.</div>
                )}
              </div>
            </div>

            {/* Info banner */}
            <div style={{
              background: 'var(--accent-dim)',
              border: '1px solid rgba(26,86,219,0.12)',
              borderRadius: 'var(--r-md)',
              padding: '14px 18px',
              display: 'flex',
              alignItems: 'flex-start',
              gap: 12,
              marginTop: 16,
            }}>
              <svg width="16" height="16" fill="none" stroke="var(--accent)" strokeWidth="1.75" viewBox="0 0 24 24" style={{ flexShrink: 0, marginTop: 1 }}>
                <circle cx="12" cy="12" r="10"/>
                <line x1="12" y1="8" x2="12" y2="12"/>
                <line x1="12" y1="16" x2="12.01" y2="16"/>
              </svg>
              <div style={{ fontSize: 13, color: 'var(--accent)', lineHeight: 1.5 }}>
                Цены обновляются по мере поступления новых файлов от клиник. Загрузить новые прайс-листы можно в разделе <strong>Администратор</strong>.
              </div>
            </div>
          </>
        )}
      </div>
      <Footer />
    </>
  )
}