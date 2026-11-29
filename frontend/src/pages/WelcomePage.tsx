import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { Mic, ShieldCheck, Sparkles, ArrowRight } from 'lucide-react'
import { apiFetch } from '../services/api'
import { useAuthStore, UserInfo } from '../stores/authStore'

export const WelcomePage: React.FC = () => {
  const { t, i18n } = useTranslation()
  const navigate = useNavigate()
  const setUser = useAuthStore((s) => s.setUser)
  const [demoLoading, setDemoLoading] = useState(false)

  const setLang = (lang: string) => {
    i18n.changeLanguage(lang)
    localStorage.setItem('nidhara_lang', lang)
  }

  const handleDemo = async () => {
    setDemoLoading(true)
    try {
      const user = await apiFetch<UserInfo>('/api/demo/start', { method: 'POST' })
      setUser(user)
      navigate('/dashboard')
    } catch {
      navigate('/auth')
    } finally {
      setDemoLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-[#FAF8F5] flex justify-center">
      <div className="w-full max-w-md min-h-screen flex flex-col justify-between p-6">
        <div>
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2.5">
              <div className="w-10 h-10 rounded-2xl bg-[#15803D] flex items-center justify-center text-white font-bold text-lg shadow-sm">
                N
              </div>
              <span className="text-lg font-extrabold text-[#0F2942] tracking-tight">{t('app_name')}</span>
            </div>
            <div className="flex gap-1.5">
              {[
                { code: 'en', label: 'EN' },
                { code: 'ta', label: 'தமிழ்' },
                { code: 'hi', label: 'हिन्दी' },
              ].map((l) => (
                <button
                  key={l.code}
                  onClick={() => setLang(l.code)}
                  className={`px-2.5 py-1 rounded-full text-xs font-semibold transition ${
                    i18n.language === l.code
                      ? 'bg-[#15803D] text-white'
                      : 'bg-white border border-[#E5E7EB] text-[#4A5D73]'
                  }`}
                >
                  {l.label}
                </button>
              ))}
            </div>
          </div>

          <div className="mt-10 bg-[#ECFDF5] border border-[#A7F3D0] rounded-3xl p-6">
            <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-white text-[#15803D] text-xs font-semibold mb-4">
              <Sparkles className="w-3.5 h-3.5" />
              <span>TALK → SCAN → ANALYSE → PREPARE</span>
            </div>
            <h1 className="text-2xl font-extrabold text-[#0F2942] leading-snug">
              {t('welcome_title')}
            </h1>
            <p className="text-sm text-[#4A5D73] mt-3 leading-relaxed">
              {t('welcome_subtitle')}
            </p>

            <div className="mt-6 grid grid-cols-2 gap-3">
              <div className="bg-white rounded-2xl p-3.5 border border-[#D1FAE5]">
                <Mic className="w-5 h-5 text-[#15803D] mb-1.5" />
                <div className="text-xs font-bold text-[#0F2942]">Voice-First</div>
                <div className="text-[11px] text-[#4A5D73]">EN, தமிழ், हिन्दी</div>
              </div>
              <div className="bg-white rounded-2xl p-3.5 border border-[#D1FAE5]">
                <ShieldCheck className="w-5 h-5 text-[#EA580C] mb-1.5" />
                <div className="text-xs font-bold text-[#0F2942]">EvidenceGraph</div>
                <div className="text-[11px] text-[#4A5D73]">No double-counting</div>
              </div>
            </div>
          </div>
        </div>

        <div className="space-y-3 mt-8">
          <button
            onClick={() => navigate('/auth?mode=register')}
            className="w-full py-3.5 rounded-2xl bg-[#15803D] text-white font-bold text-sm shadow-sm flex items-center justify-center gap-2 active:scale-[0.99] transition"
          >
            <span>{t('get_started')}</span>
            <ArrowRight className="w-4 h-4" />
          </button>

          <button
            onClick={() => navigate('/auth?mode=login')}
            className="w-full py-3.5 rounded-2xl bg-white border border-[#E5E7EB] text-[#0F2942] font-bold text-sm active:scale-[0.99] transition"
          >
            {t('login')}
          </button>

          <button
            onClick={handleDemo}
            disabled={demoLoading}
            className="w-full py-3 rounded-2xl bg-[#FFF7ED] border border-[#FED7AA] text-[#EA580C] font-bold text-xs active:scale-[0.99] transition"
          >
            {demoLoading ? 'Loading Synthetic Demo...' : t('demo_mode')}
          </button>
        </div>
      </div>
    </div>
  )
}
