import { useState, useEffect } from 'react'
import { api } from '../api'
import Navbar from '../components/Navbar'
import Footer from '../components/Footer'

export default function AdminPage() {
  const [items, setItems] = useState([])
  const [services, setServices] = useState([])
  const [assignments, setAssignments] = useState({})
  const [loading, setLoading] = useState(true)
  const [resolving, setResolving] = useState({})
  const [uploading, setUploading] = useState(false)
  const [selectedFile, setSelectedFile] = useState(null)
  const [clinicId, setClinicId] = useState('clinic_06')
  const [sourceYear, setSourceYear] = useState('2026')
  const [uploadMessage, setUploadMessage] = useState(null)

  async function load() {
    setLoading(true)
    try {
      const [unmatched, suggest] = await Promise.all([
        api.unmatched(),
        api.suggest('a'),
      ])
      setItems(Array.isArray(unmatched) ? unmatched : unmatched?.items || [])
      setServices(Array.isArray(suggest) ? suggest : [])
    } catch (e) { console.error(e) }
    setLoading(false)
  }

  useEffect(() => { load() }, [])

  async function handleUpload(e) {
    e.preventDefault()
    if (!selectedFile) {
      setUploadMessage({ type: 'error', text: 'Сначала выберите файл.' })
      return
    }

    setUploading(true)
    setUploadMessage(null)

    try {
      const result = await api.ingestDocument(selectedFile, clinicId, Number(sourceYear) || 2026)
      setUploadMessage({
        type: 'success',
        text: `Загрузка завершена. Добавлено ${result.records_added} строк, ${result.unmatched_count} ожидают проверки.`,
      })
      e.target.reset()
      setSelectedFile(null)
      await load()
    } catch (e) {
      setUploadMessage({ type: 'error', text: e.message || 'Ошибка загрузки.' })
    } finally {
      setUploading(false)
    }
  }

  async function resolve(item) {
    const service_id = assignments[item.id]
    if (!service_id) return alert('Сначала выберите ID услуги.')
    setResolving(r => ({ ...r, [item.id]: true }))
    try {
      await api.resolveUnmatched(item.id, service_id)
      setItems(prev => prev.filter(i => i.id !== item.id))
    } catch (e) { alert('Ошибка сопоставления: ' + e.message) }
    setResolving(r => ({ ...r, [item.id]: false }))
  }

  async function ignore(item) {
    setResolving(r => ({ ...r, [item.id]: true }))
    try {
      await api.ignoreUnmatched(item.id)
      setItems(prev => prev.filter(i => i.id !== item.id))
    } catch (e) { alert('Ошибка: ' + e.message) }
    setResolving(r => ({ ...r, [item.id]: false }))
  }

  return (
    <>
      <Navbar />
      <div className="page" style={{ paddingTop: 28 }}>

        {/* Баннер */}
        <div className="alert-banner">
          <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
            <svg width="18" height="18" fill="none" stroke="currentColor" strokeWidth="1.5" viewBox="0 0 24 24"><path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>
            <span style={{ fontSize: 15, fontWeight: 500 }}>{items.length} элементов ожидают проверки</span>
          </div>
          <button className="alert-banner-btn" onClick={load}>Обновить очередь</button>
        </div>

        <div className="card" style={{ marginBottom: 20 }}>
          <div style={{ fontSize: 15, fontWeight: 600, marginBottom: 6 }}>Загрузить прайс-документ</div>
          <div style={{ fontSize: 13, color: '#666', marginBottom: 16 }}>
            Загрузите файл с ценами для добавления новых данных. Если название услуги не распознано, оно попадёт в очередь на ручную проверку.
          </div>

          <form onSubmit={handleUpload} style={{ display: 'grid', gap: 12, maxWidth: 620 }}>
            <div className="admin-form-grid">
              <label style={{ display: 'grid', gap: 6, fontSize: 13, color: '#444' }}>
                <span>ID клиники</span>
                <input
                  value={clinicId}
                  onChange={e => setClinicId(e.target.value)}
                  placeholder="clinic_06"
                  style={{ border: '1px solid #e0e0e0', borderRadius: 8, padding: '9px 12px', fontSize: 14 }}
                />
              </label>
              <label style={{ display: 'grid', gap: 6, fontSize: 13, color: '#444' }}>
                <span>Год источника</span>
                <input
                  type="number"
                  value={sourceYear}
                  onChange={e => setSourceYear(e.target.value)}
                  style={{ border: '1px solid #e0e0e0', borderRadius: 8, padding: '9px 12px', fontSize: 14 }}
                />
              </label>
            </div>

            <label style={{ display: 'grid', gap: 6, fontSize: 13, color: '#444' }}>
              <span>Файл</span>
              <input
                type="file"
                accept=".xlsx,.xls,.pdf,.docx,.doc"
                onChange={e => setSelectedFile(e.target.files?.[0] || null)}
                style={{ fontSize: 14 }}
              />
            </label>

            <div className="admin-actions">
              <button
                type="submit"
                disabled={uploading || !selectedFile}
                style={{
                  background: uploading || !selectedFile ? '#DDE4E7' : '#334D58',
                  color: '#fff',
                  border: 'none',
                  borderRadius: 100,
                  padding: '10px 24px',
                  fontSize: 14,
                  fontWeight: 500,
                  cursor: uploading || !selectedFile ? 'not-allowed' : 'pointer',
                  transition: 'background 0.15s',
                }}
              >
                {uploading ? 'Загрузка...' : '↑ Загрузить и обработать'}
              </button>
              {uploadMessage && (
                <span style={{ fontSize: 13, color: uploadMessage.type === 'error' ? '#775351' : '#5C6B4D' }}>
                  {uploadMessage.text}
                </span>
              )}
            </div>
          </form>
        </div>

        {loading && <div className="loading">Загрузка очереди...</div>}

        {!loading && items.length === 0 && (
          <div className="empty">Нет несопоставленных элементов. Очередь пуста.</div>
        )}

        {!loading && items.length > 0 && (
          <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
            <div className="table-shell">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Исходное название услуги</th>
                  <th>Клиника</th>
                  <th>Назначение</th>
                  <th>Действие</th>
                </tr>
              </thead>
              <tbody>
                {items.map(item => (
                  <tr key={item.id}>
                    <td style={{ fontWeight: 500 }}>{item.service_name_raw || item.raw_name || item.name}</td>
                    <td style={{ color: '#555' }}>{item.clinic_name || item.clinic_id}</td>
                    <td style={{ minWidth: 220 }}>
                      <select
                        className="resolve-select"
                        value={assignments[item.id] || ''}
                        onChange={e => setAssignments(a => ({ ...a, [item.id]: e.target.value }))}
                      >
                        <option value="">Выберите ID услуги...</option>
                        {services.map(s => (
                          <option key={s.id} value={s.id}>{s.name_ru} ({s.id})</option>
                        ))}
                      </select>
                    </td>
                    <td>
                      <div style={{ display: 'flex', gap: 8 }}>
                        <button
                          className="resolve-btn"
                          disabled={resolving[item.id]}
                          onClick={() => resolve(item)}
                        >
                          {resolving[item.id] ? '...' : 'Принять'}
                        </button>
                        <button
                          onClick={() => ignore(item)}
                          disabled={resolving[item.id]}
                          style={{ background: 'none', border: '1px solid #e0e0e0', borderRadius: 8, padding: '8px 14px', fontSize: 13, color: '#888' }}
                        >
                          Игнорировать
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            </div>
            <div style={{ padding: '12px 16px', fontSize: 13, color: '#888', borderTop: '1px solid #f0f0f0' }}>
              Показано {items.length} элементов ожидающих проверки
            </div>
          </div>
        )}
      </div>
      <Footer />
    </>
  )
}