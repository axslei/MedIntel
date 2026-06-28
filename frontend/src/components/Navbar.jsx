import { useState, useEffect } from 'react'
import { useNavigate, useLocation } from 'react-router-dom'

export default function Navbar() {
  const navigate = useNavigate()
  const { pathname } = useLocation()
  const [open, setOpen] = useState(false)

  useEffect(() => { setOpen(false) }, [pathname])

  useEffect(() => {
    if (!open) return
    const handler = (e) => {
      if (!e.target.closest('.navbar')) setOpen(false)
    }
    document.addEventListener('click', handler)
    return () => document.removeEventListener('click', handler)
  }, [open])

  useEffect(() => {
    document.body.style.overflow = open ? 'hidden' : ''
    return () => { document.body.style.overflow = '' }
  }, [open])

  const links = [
    { label: 'Поиск', path: '/' },
    { label: 'Клиники', path: '/clinics' },
    { label: 'Статистика', path: '/stats' },
    { label: 'Администратор', path: '/admin' },
  ]

  return (
    <nav className="navbar">
      <div className="navbar-inner">
        <button className="navbar-logo" onClick={() => navigate('/')}>
          <span className="navbar-logo-mark" aria-hidden="true">
            <span className="navbar-logo-mark-core" />
          </span>
          <span className="navbar-logo-text">
            <span className="navbar-logo-title">MedIntel</span>
          </span>
        </button>

        {/* Desktop links */}
        <div className="navbar-links">
          {links.map(l => (
            <button
              key={l.path}
              className={`navbar-link ${pathname === l.path ? 'active' : ''}`}
              onClick={() => navigate(l.path)}
            >
              {l.label}
            </button>
          ))}
        </div>

        {/* Burger button — mobile only */}
        <button
          className="navbar-burger"
          onClick={() => setOpen(o => !o)}
          aria-label="Открыть меню"
          aria-expanded={open}
        >
          <span className={`burger-line ${open ? 'open' : ''}`} />
          <span className={`burger-line ${open ? 'open' : ''}`} />
          <span className={`burger-line ${open ? 'open' : ''}`} />
        </button>
      </div>

      {/* Mobile drawer */}
      {open && (
        <div className="navbar-drawer">
          {links.map(l => (
            <button
              key={l.path}
              className={`navbar-drawer-link ${pathname === l.path ? 'active' : ''}`}
              onClick={() => navigate(l.path)}
            >
              {l.label}
            </button>
          ))}
        </div>
      )}
    </nav>
  )
}