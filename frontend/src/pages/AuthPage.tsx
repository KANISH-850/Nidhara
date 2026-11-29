import React, { useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { apiFetch, ApiError } from '../services/api'
import { useAuthStore, UserInfo } from '../stores/authStore'

export const AuthPage: React.FC = () => {
  const { t, i18n } = useTranslation()
  const [params] = useSearchParams()
  const [mode, setMode] = useState<'login' | 'register'>(
    params.get('mode') === 'register' ? 'register' : 'login'
  )
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [fullName, setFullName] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const navigate = useNavigate()
  const setUser = useAuthStore((s) => s.setUser)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      const endpoint = mode === 'register' ? '/api/auth/register' : '/api/auth/login'
      const body =
        mode === 'register'
          ? { email, password, full_name: fullName, preferred_language: i18n.language }
          : { email, password }
      const user = await apiFetch<UserInfo>(endpoint, {
        method: 'POST',
        body: JSON.stringify(body),
      })
      setUser(user)
      if (!user.onboarding_completed) {
        navigate('/onboarding')
      } else {
        navigate('/dashboard')
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Authentication failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-[#FAF8F5] flex justify-center p-6">
      <div className="w-full max-w-md flex flex-col justify-center">
        <div className="bg-white rounded-3xl p-6 border border-[#E5E7EB] shadow-sm">
          <div className="flex items-center gap-2.5 mb-6">
            <div className="w-9 h-9 rounded-xl bg-[#15803D] flex items-center justify-center text-white font-bold">
              N
            </div>
            <div>
              <h1 className="text-lg font-extrabold text-[#0F2942]">
                {mode === 'register' ? t('register') : t('login')}
              </h1>
              <p className="text-xs text-[#4A5D73]">NIDHARA MSME Account</p>
            </div>
          </div>

          {error && (
            <div className="mb-4 p-3 rounded-xl bg-red-50 border border-red-200 text-xs text-red-700">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === 'register' && (
              <div>
                <label className="block text-xs font-semibold text-[#0F2942] mb-1">Full Name</label>
                <input
                  type="text"
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="e.g. Murugan S."
                  className="w-full px-3.5 py-2.5 rounded-xl border border-[#D1D5DB] text-sm focus:outline-none focus:border-[#15803D]"
                />
              </div>
            )}

            <div>
              <label className="block text-xs font-semibold text-[#0F2942] mb-1">Email</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="owner@business.in"
                className="w-full px-3.5 py-2.5 rounded-xl border border-[#D1D5DB] text-sm focus:outline-none focus:border-[#15803D]"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-[#0F2942] mb-1">Password</label>
              <input
                type="password"
                required
                minLength={6}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••"
                className="w-full px-3.5 py-2.5 rounded-xl border border-[#D1D5DB] text-sm focus:outline-none focus:border-[#15803D]"
              />
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full py-3 rounded-xl bg-[#15803D] text-white font-bold text-sm active:scale-[0.99] transition disabled:opacity-60"
            >
              {loading ? 'Please wait...' : mode === 'register' ? t('register') : t('login')}
            </button>
          </form>

          <div className="mt-5 text-center">
            <button
              onClick={() => setMode(mode === 'register' ? 'login' : 'register')}
              className="text-xs font-semibold text-[#15803D]"
            >
              {mode === 'register' ? 'Already have an account? Log In' : 'New to NIDHARA? Create Account'}
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
