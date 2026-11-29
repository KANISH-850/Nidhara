import React, { useEffect } from 'react'
import { Navigate, Route, Routes } from 'react-router-dom'
import { apiFetch } from './services/api'
import { useAuthStore, UserInfo } from './stores/authStore'
import { WelcomePage } from './pages/WelcomePage'
import { AuthPage } from './pages/AuthPage'
import { OnboardingPage } from './pages/OnboardingPage'
import { DashboardPage } from './pages/DashboardPage'
import { VoiceAssistantPage } from './pages/VoiceAssistantPage'
import { TransactionsPage } from './pages/TransactionsPage'
import { DocumentsPage } from './pages/DocumentsPage'
import { EvidenceGraphPage } from './pages/EvidenceGraphPage'
import { SchemesPage } from './pages/SchemesPage'
import { DossierPage } from './pages/DossierPage'
import { MorePage } from './pages/MorePage'
import { AdminPage } from './pages/AdminPage'

const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, loading } = useAuthStore()
  if (loading) {
    return (
      <div className="min-h-screen bg-[#FAF8F5] flex items-center justify-center text-sm font-semibold text-[#15803D]">
        Loading NIDHARA...
      </div>
    )
  }
  if (!user) return <Navigate to="/welcome" replace />
  return <>{children}</>
}

export default function App() {
  const setUser = useAuthStore((s) => s.setUser)

  useEffect(() => {
    apiFetch<UserInfo>('/api/auth/me')
      .then((u) => setUser(u))
      .catch(() => setUser(null))
  }, [setUser])

  return (
    <Routes>
      <Route path="/welcome" element={<WelcomePage />} />
      <Route path="/auth" element={<AuthPage />} />
      <Route
        path="/onboarding"
        element={
          <ProtectedRoute>
            <OnboardingPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/dashboard"
        element={
          <ProtectedRoute>
            <DashboardPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/voice"
        element={
          <ProtectedRoute>
            <VoiceAssistantPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/transactions"
        element={
          <ProtectedRoute>
            <TransactionsPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/documents"
        element={
          <ProtectedRoute>
            <DocumentsPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/evidence"
        element={
          <ProtectedRoute>
            <EvidenceGraphPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/schemes"
        element={
          <ProtectedRoute>
            <SchemesPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/dossier"
        element={
          <ProtectedRoute>
            <DossierPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/more"
        element={
          <ProtectedRoute>
            <MorePage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/admin"
        element={
          <ProtectedRoute>
            <AdminPage />
          </ProtectedRoute>
        }
      />
      <Route path="*" element={<Navigate to="/dashboard" replace />} />
    </Routes>
  )
}
