import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { session } from './api'
import Layout from './components/Layout'
import { ToastProvider } from './components/ui'
import './index.css'
import Agents from './pages/Agents'
import Analytics from './pages/Analytics'
import BorrowerProfile from './pages/BorrowerProfile'
import Borrowers from './pages/Borrowers'
import CaseDetail from './pages/CaseDetail'
import Cases from './pages/Cases'
import Dashboard from './pages/Dashboard'
import Login from './pages/Login'

/** Sends signed-out visitors to the login page and agents to their own work queue. */
function Guard({ manager, children }) {
  const user = session.get()?.user
  if (!user) return <Navigate to="/login" replace />
  if (manager && user.role !== 'manager') return <Navigate to="/cases" replace />
  return children
}

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <BrowserRouter>
      <ToastProvider>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route element={<Guard><Layout /></Guard>}>
            <Route path="/dashboard" element={<Guard manager><Dashboard /></Guard>} />
            <Route path="/borrowers" element={<Borrowers />} />
            <Route path="/borrowers/:code" element={<BorrowerProfile />} />
            <Route path="/cases" element={<Cases />} />
            <Route path="/cases/:id" element={<CaseDetail />} />
            <Route path="/agents" element={<Guard manager><Agents /></Guard>} />
            <Route path="/analytics" element={<Guard manager><Analytics /></Guard>} />
            <Route path="*" element={<Navigate to="/dashboard" replace />} />
          </Route>
        </Routes>
      </ToastProvider>
    </BrowserRouter>
  </StrictMode>,
)
