import { BrowserRouter, Routes, Route } from 'react-router-dom'
import './styles/global.css'
import SearchPage from './pages/SearchPage'
import ResultsPage from './pages/ResultsPage'
import ComparePage from './pages/ComparePage'
import StatsPage from './pages/StatsPage'
import AdminPage from './pages/AdminPage'
import ClinicsPage from './pages/ClinicsPage'

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<SearchPage />} />
        <Route path="/results" element={<ResultsPage />} />
        <Route path="/compare/:id" element={<ComparePage />} />
        <Route path="/stats" element={<StatsPage />} />
        <Route path="/admin" element={<AdminPage />} />
        <Route path="/clinics" element={<ClinicsPage />} />
      </Routes>
    </BrowserRouter>
  )
}