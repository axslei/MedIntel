import { useState, useEffect, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api'
import Navbar from '../components/Navbar'
import Footer from '../components/Footer'

export default function SearchPage() {
  const [query, setQuery] = useState('')
  const [suggestions, setSuggestions] = useState([])
  const [showDrop, setShowDrop] = useState(false)
  const [selected, setSelected] = useState(null)
  const navigate = useNavigate()
  const timer = useRef(null)

  useEffect(() => {
    if (query.length < 2) { setSuggestions([]); setShowDrop(false); return }
    clearTimeout(timer.current)
    timer.current = setTimeout(async () => {
      try {
        const data = await api.suggest(query)
        setSuggestions(data)
        setShowDrop(data.length > 0)
      } catch { setSuggestions([]) }
    }, 250)
  }, [query])

  function pick(s) {
    setSelected(s)
    setQuery(s.name_ru)
    setShowDrop(false)
  }

  function search() {
    if (selected) navigate(`/results?service_id=${selected.id}&name=${encodeURIComponent(selected.name_ru)}`)
  }

  function onKey(e) {
    if (e.key === 'Enter') search()
  }

  return (
    <>
      <Navbar />
      <div style={{
        minHeight: 'calc(100vh - 52px)',
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'center',
        alignItems: 'center',
        padding: '48px 20px',
        textAlign: 'center',
      }}>
        <p style={{
          fontSize: 12,
          fontWeight: 500,
          color: 'var(--ink-3)',
          textTransform: 'uppercase',
          letterSpacing: '0.1em',
          marginBottom: 20,
        }}>
          Ценовая аналитика · Казахстан
        </p>

        <h1 style={{
          fontSize: 'clamp(28px, 5vw, 64px)',
          fontWeight: 600,
          color: 'var(--ink-1)',
          letterSpacing: '-0.03em',
          lineHeight: 1.1,
          marginBottom: 40,
          maxWidth: 700,
        }}>
          Найдите лучшую цену<br />на любую медицинскую услугу.
        </h1>

        <div className="autocomplete-wrapper" style={{ width: '100%', maxWidth: 640 }}>
          <div style={{
            display: 'flex',
            alignItems: 'center',
            background: 'var(--surface-0)',
            border: '1px solid var(--border-dk)',
            borderRadius: 'var(--r-pill)',
            padding: '10px 10px 10px 20px',
            gap: 10,
            transition: 'border-color 0.15s, box-shadow 0.15s',
          }}
            className="search-pill"
          >
            <svg width="17" height="17" fill="none" stroke="var(--ink-4)" strokeWidth="2" viewBox="0 0 24 24" style={{ flexShrink: 0 }}>
              <circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/>
            </svg>
            <input
              value={query}
              onChange={e => { setQuery(e.target.value); setSelected(null) }}
              onKeyDown={onKey}
              onFocus={() => suggestions.length > 0 && setShowDrop(true)}
              placeholder="Анализ крови, МРТ, УЗИ..."
              autoFocus
              style={{ fontSize: 15, minWidth: 0, flex: 1 }}
            />
            <button
              className="search-btn"
              onClick={search}
              style={{ padding: '9px 22px', fontSize: 14, flexShrink: 0 }}
            >
              Найти
            </button>
          </div>

          {showDrop && (
            <div className="autocomplete-dropdown">
              {suggestions.map(s => (
                <div key={s.id} className="autocomplete-item" onClick={() => pick(s)}>
                  <svg width="14" height="14" fill="none" stroke="var(--accent)" strokeWidth="2" viewBox="0 0 24 24">
                    <path d="M9 11l3 3L22 4"/><path d="M21 12v7a2 2 0 01-2 2H5a2 2 0 01-2-2V5a2 2 0 012-2h11"/>
                  </svg>
                  <span>{s.name_ru}</span>
                  <span className="autocomplete-item-cat">{s.category}</span>
                </div>
              ))}
            </div>
          )}
        </div>

        <p style={{ fontSize: 13, color: 'var(--ink-4)', marginTop: 24, letterSpacing: '-0.01em' }}>
          9 клиник по Казахстану · Цены обновляются регулярно
        </p>
      </div>
      <Footer />
    </>
  )
}