import { useState, useEffect } from 'react'
import { MapContainer, TileLayer, Marker, Popup } from 'react-leaflet'
import L from 'leaflet'
import { api } from '../api'
import Navbar from '../components/Navbar'
import Footer from '../components/Footer'
import 'leaflet/dist/leaflet.css'

delete L.Icon.Default.prototype._getIconUrl
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon-2x.png',
  iconUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon.png',
  shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-shadow.png',
})

const CITIES = ['Все города', 'Алматы', 'Астана', 'Шымкент']

const filterSelectStyle = {
  border: '1px solid var(--border-md)',
  borderRadius: 'var(--r-sm)',
  padding: '8px 12px',
  fontSize: 13,
  fontFamily: 'inherit',
  color: 'var(--ink-1)',
  background: 'var(--surface-0)',
  outline: 'none',
  cursor: 'pointer',
}

const IconPin = () => (
  <svg width="13" height="13" fill="none" stroke="currentColor" strokeWidth="1.75" viewBox="0 0 24 24">
    <path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0118 0z"/><circle cx="12" cy="10" r="3"/>
  </svg>
)
const IconPhone = () => (
  <svg width="13" height="13" fill="none" stroke="currentColor" strokeWidth="1.75" viewBox="0 0 24 24">
    <path d="M22 16.92v3a2 2 0 01-2.18 2 19.79 19.79 0 01-8.63-3.07A19.5 19.5 0 013.09 9.81a19.79 19.79 0 01-3.07-8.67A2 2 0 012 0h3a2 2 0 012 1.72c.127.96.361 1.903.7 2.81a2 2 0 01-.45 2.11L6.09 7.91a16 16 0 006 6l1.27-1.27a2 2 0 012.11-.45c.907.339 1.85.573 2.81.7A2 2 0 0122 14.92z"/>
  </svg>
)
const IconClock = () => (
  <svg width="13" height="13" fill="none" stroke="currentColor" strokeWidth="1.75" viewBox="0 0 24 24">
    <circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>
  </svg>
)
const IconActivity = () => (
  <svg width="13" height="13" fill="none" stroke="currentColor" strokeWidth="1.75" viewBox="0 0 24 24">
    <polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/>
  </svg>
)
const IconGlobe = () => (
  <svg width="13" height="13" fill="none" stroke="currentColor" strokeWidth="1.75" viewBox="0 0 24 24">
    <circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/>
    <path d="M12 2a15.3 15.3 0 014 10 15.3 15.3 0 01-4 10 15.3 15.3 0 01-4-10 15.3 15.3 0 014-10z"/>
  </svg>
)
const IconBuilding = () => (
  <svg width="18" height="18" fill="none" stroke="currentColor" strokeWidth="1.5" viewBox="0 0 24 24">
    <path d="M3 9l9-7 9 7v11a2 2 0 01-2 2H5a2 2 0 01-2-2z"/><polyline points="9 22 9 12 15 12 15 22"/>
  </svg>
)

function ClinicModal({ clinic, onClose }) {
  useEffect(() => {
    const onKey = e => { if (e.key === 'Escape') onClose() }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  return (
    <div
      onClick={onClose}
      style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.35)', zIndex: 1000, display: 'flex', alignItems: 'center', justifyContent: 'center', padding: 24 }}
    >
      <div
        onClick={e => e.stopPropagation()}
        style={{ background: 'var(--surface-0)', borderRadius: 'var(--r-lg)', padding: 28, maxWidth: 460, width: '100%', position: 'relative', boxShadow: '0 24px 64px rgba(0,0,0,0.12)' }}
      >
        <button
          onClick={onClose}
          style={{ position: 'absolute', top: 14, right: 14, background: 'var(--surface-1)', border: 'none', borderRadius: '50%', width: 30, height: 30, cursor: 'pointer', fontSize: 16, color: 'var(--ink-2)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}
        >
          <svg width="14" height="14" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>

        <div style={{ display: 'flex', alignItems: 'center', gap: 14, marginBottom: 22 }}>
          <div style={{ width: 44, height: 44, borderRadius: 11, background: 'var(--accent-dim)', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--accent)', flexShrink: 0 }}>
            <IconBuilding />
          </div>
          <div>
            <div style={{ fontSize: 16, fontWeight: 600, color: 'var(--ink-1)', letterSpacing: '-0.01em' }}>{clinic.name}</div>
            <div style={{ fontSize: 12.5, color: 'var(--ink-3)', marginTop: 2 }}>{clinic.city}</div>
          </div>
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: 13 }}>
          <InfoRow icon={<IconPin />} label="Адрес" value={clinic.address} />
          <InfoRow icon={<IconPhone />} label="Телефон" value={clinic.phone} />
          <InfoRow icon={<IconClock />} label="Часы работы" value={clinic.working_hours} />
          <InfoRow icon={<IconActivity />} label="Проиндексировано" value={`${clinic.price_count} цен в базе`} />
          {clinic.website && (
            <InfoRow icon={<IconGlobe />} label="Сайт" value={
              <a href={clinic.website} target="_blank" rel="noreferrer" style={{ color: 'var(--accent)' }}>{clinic.website}</a>
            } />
          )}
        </div>

        <div style={{ marginTop: 20, paddingTop: 18, borderTop: '1px solid var(--border-lt)', display: 'flex', gap: 8 }}>
          <span className="badge badge-green">Активна</span>
          <span className="badge badge-neutral">{clinic.city}</span>
          <span className="badge badge-neutral">{clinic.price_count} цен</span>
        </div>
      </div>
    </div>
  )
}

function InfoRow({ icon, label, value }) {
  return (
    <div style={{ display: 'flex', gap: 11, alignItems: 'flex-start' }}>
      <div style={{ color: 'var(--ink-3)', marginTop: 2, flexShrink: 0 }}>{icon}</div>
      <div>
        <div style={{ fontSize: 10.5, color: 'var(--ink-4)', textTransform: 'uppercase', letterSpacing: '0.06em', marginBottom: 2 }}>{label}</div>
        <div style={{ fontSize: 13.5, color: 'var(--ink-1)', lineHeight: 1.5 }}>{value}</div>
      </div>
    </div>
  )
}

export default function ClinicsPage() {
  const [clinics, setClinics] = useState([])
  const [loading, setLoading] = useState(true)
  const [selectedCity, setSelectedCity] = useState('Все города')
  const [search, setSearch] = useState('')
  const [selected, setSelected] = useState(null)
  const [view, setView] = useState('grid')

  useEffect(() => {
    api.clinics()
      .then(data => setClinics(Array.isArray(data) ? data : data?.clinics || []))
      .catch(console.error)
      .finally(() => setLoading(false))
  }, [])

  const filtered = clinics
    .filter(c => selectedCity === 'Все города' || c.city === selectedCity)
    .filter(c => !search || c.name.toLowerCase().includes(search.toLowerCase()) || c.address?.toLowerCase().includes(search.toLowerCase()))

  const mapCenter = selectedCity === 'Астана' ? [51.17, 71.45]
    : selectedCity === 'Шымкент' ? [42.34, 69.59]
    : [43.24, 76.91]

  return (
    <>
      <Navbar />
      <div className="page" style={{ paddingTop: 28 }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 4 }}>
          <h1 style={{ fontSize: 24, fontWeight: 600, letterSpacing: '-0.02em' }}>Клиники</h1>
          <div style={{ display: 'flex', border: '1px solid var(--border-md)', borderRadius: 'var(--r-sm)', overflow: 'hidden' }}>
            {[['grid', 'Список'], ['map', 'Карта']].map(([v, label]) => (
              <button key={v} onClick={() => setView(v)} style={{
                padding: '6px 14px', fontSize: 13, border: 'none', cursor: 'pointer',
                background: view === v ? 'var(--ink-1)' : 'var(--surface-0)',
                color: view === v ? '#fff' : 'var(--ink-2)',
                fontFamily: 'inherit', fontWeight: view === v ? 500 : 400,
                transition: 'background 0.15s',
              }}>
                {label}
              </button>
            ))}
          </div>
        </div>
        <p style={{ fontSize: 13.5, color: 'var(--ink-3)', marginBottom: 22 }}>Партнёрские клиники MedIntel по всему Казахстану.</p>

        <div style={{ display: 'flex', gap: 10, marginBottom: 22, flexWrap: 'wrap' }}>
          <div style={{ position: 'relative', display: 'flex', alignItems: 'center' }}>
            <svg width="14" height="14" fill="none" stroke="var(--ink-4)" strokeWidth="2" viewBox="0 0 24 24" style={{ position: 'absolute', left: 10 }}><circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/></svg>
            <input
              placeholder="Поиск клиник..."
              value={search}
              onChange={e => setSearch(e.target.value)}
              style={{ ...filterSelectStyle, paddingLeft: 30, minWidth: 200 }}
            />
          </div>
          <select value={selectedCity} onChange={e => setSelectedCity(e.target.value)} style={filterSelectStyle}>
            {CITIES.map(c => <option key={c} value={c}>{c}</option>)}
          </select>
          <span style={{ fontSize: 13, color: 'var(--ink-3)', alignSelf: 'center' }}>
            {filtered.length} клиник
          </span>
        </div>

        {loading && <div className="loading">Загрузка клиник...</div>}

        {!loading && view === 'grid' && (
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(300px, 1fr))', gap: 12 }}>
            {filtered.map(c => (
              <div
                key={c.clinic_id}
                onClick={() => setSelected(c)}
                style={{ background: 'var(--surface-0)', border: '1px solid var(--border-md)', borderRadius: 'var(--r-md)', padding: '16px 18px', cursor: 'pointer', transition: 'border-color 0.15s, box-shadow 0.15s' }}
                onMouseEnter={e => { e.currentTarget.style.borderColor = 'var(--border-dk)'; e.currentTarget.style.boxShadow = '0 2px 12px rgba(0,0,0,0.06)' }}
                onMouseLeave={e => { e.currentTarget.style.borderColor = 'var(--border-md)'; e.currentTarget.style.boxShadow = 'none' }}
              >
                <div style={{ display: 'flex', alignItems: 'flex-start', gap: 12 }}>
                  <div style={{ width: 38, height: 38, borderRadius: 9, background: 'var(--surface-1)', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--ink-3)', flexShrink: 0 }}>
                    <IconBuilding />
                  </div>
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div style={{ fontWeight: 500, fontSize: 14, marginBottom: 5, color: 'var(--ink-1)', letterSpacing: '-0.01em' }}>{c.name}</div>
                    <div style={{ fontSize: 12, color: 'var(--ink-3)', marginBottom: 3, display: 'flex', alignItems: 'center', gap: 5 }}>
                      <IconPin /> {c.address}
                    </div>
                    <div style={{ fontSize: 12, color: 'var(--ink-3)', marginBottom: 10, display: 'flex', alignItems: 'center', gap: 5 }}>
                      <IconClock /> {c.working_hours}
                    </div>
                    <div style={{ display: 'flex', gap: 6 }}>
                      <span className="badge badge-neutral" style={{ fontSize: 11 }}>{c.city}</span>
                      <span className="badge badge-neutral" style={{ fontSize: 11 }}>{c.price_count} цен</span>
                    </div>
                  </div>
                </div>
              </div>
            ))}
            {filtered.length === 0 && <div className="empty" style={{ gridColumn: '1/-1' }}>Клиники не найдены.</div>}
          </div>
        )}

        {!loading && view === 'map' && (
          <div style={{ borderRadius: 'var(--r-md)', overflow: 'hidden', border: '1px solid var(--border-md)', height: 520 }}>
            <MapContainer center={mapCenter} zoom={selectedCity === 'Все города' ? 5 : 12} style={{ height: '100%', width: '100%' }} key={selectedCity}>
              <TileLayer
                attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
                url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
              />
              {filtered.map(c => (
                <Marker key={c.clinic_id} position={[c.lat, c.lon]}>
                  <Popup>
                    <div style={{ minWidth: 170 }}>
                      <div style={{ fontWeight: 600, marginBottom: 4, fontSize: 13 }}>{c.name}</div>
                      <div style={{ fontSize: 12, color: '#555', marginBottom: 2 }}>{c.address}</div>
                      <div style={{ fontSize: 12, color: '#555', marginBottom: 8 }}>{c.phone}</div>
                      <button onClick={() => setSelected(c)} style={{ background: 'var(--accent)', color: '#fff', border: 'none', borderRadius: 6, padding: '5px 12px', fontSize: 12, cursor: 'pointer', fontFamily: 'inherit' }}>
                        Подробнее
                      </button>
                    </div>
                  </Popup>
                </Marker>
              ))}
            </MapContainer>
          </div>
        )}
      </div>

      {selected && <ClinicModal clinic={selected} onClose={() => setSelected(null)} />}
      <Footer />
    </>
  )
}