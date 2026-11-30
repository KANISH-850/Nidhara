import React from 'react'
import { NavLink, useNavigate } from 'react-router-dom'
import { Home, Landmark, Mic, FileText, Menu, Globe } from 'lucide-react'
import { useTranslation } from 'react-i18next'

interface MobileLayoutProps {
  title?: string
  children: React.ReactNode
  hideNav?: boolean
}

export const MobileLayout: React.FC<MobileLayoutProps> = ({ title, children, hideNav = false }) => {
  const { t, i18n } = useTranslation()
  const navigate = useNavigate()

  const cycleLanguage = () => {
    const order = ['en', 'ta', 'hi']
    const next = order[(order.indexOf(i18n.language) + 1) % order.length]
    i18n.changeLanguage(next)
    localStorage.setItem('nidhara_lang', next)
  }

  const langLabel = i18n.language === 'ta' ? 'தமிழ்' : i18n.language === 'hi' ? 'हिन्दी' : 'EN'

  return (
    <div className="min-h-screen bg-[#FAF8F5] flex justify-center">
      <div className="w-full max-w-md min-h-screen bg-[#FAF8F5] flex flex-col relative shadow-sm">
        {/* Top Header */}
        <header className="sticky top-0 z-30 bg-[#FAF8F5]/95 backdrop-blur border-b border-[#E5E7EB] px-4 py-3 flex items-center justify-between">
          <div className="flex items-center gap-2.5" onClick={() => navigate('/dashboard')} role="button" tabIndex={0}>
            <div className="w-8 h-8 rounded-xl bg-[#15803D] flex items-center justify-center text-white font-bold text-sm shadow-sm">
              N
            </div>
            <div>
              <h1 className="text-sm font-bold text-[#0F2942] leading-tight">
                {title || t('app_name')}
              </h1>
              <p className="text-[10px] text-[#4A5D73] leading-tight">{t('header_subtitle')}</p>
            </div>
          </div>

          <button
            onClick={cycleLanguage}
            className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-full bg-[#ECFDF5] border border-[#A7F3D0] text-xs font-semibold text-[#15803D] active:scale-95 transition"
            aria-label="Switch language"
          >
            <Globe className="w-3.5 h-3.5" />
            <span>{langLabel}</span>
          </button>
        </header>

        {/* Main Content */}
        <main className={`flex-1 px-4 py-4 ${hideNav ? '' : 'pb-24'}`}>
          {children}
        </main>

        {/* Bottom Navigation */}
        {!hideNav && (
          <nav className="fixed bottom-0 left-1/2 -translate-x-1/2 w-full max-w-md bg-white border-t border-[#E5E7EB] px-2 py-1.5 safe-pb z-40 flex items-center justify-around">
            <NavLink
              to="/dashboard"
              className={({ isActive }) =>
                `flex flex-col items-center gap-0.5 px-3 py-1 rounded-xl text-[11px] font-medium ${
                  isActive ? 'text-[#15803D] font-semibold' : 'text-[#4A5D73]'
                }`
              }
            >
              <Home className="w-5 h-5" />
              <span>{t('nav_home')}</span>
            </NavLink>

            <NavLink
              to="/schemes"
              className={({ isActive }) =>
                `flex flex-col items-center gap-0.5 px-3 py-1 rounded-xl text-[11px] font-medium ${
                  isActive ? 'text-[#15803D] font-semibold' : 'text-[#4A5D73]'
                }`
              }
            >
              <Landmark className="w-5 h-5" />
              <span>{t('nav_schemes')}</span>
            </NavLink>

            <button
              onClick={() => navigate('/voice')}
              className="-mt-6 w-14 h-14 rounded-full bg-[#15803D] text-white shadow-lg flex flex-col items-center justify-center border-4 border-[#FAF8F5] active:scale-95 transition"
              aria-label={t('nav_voice')}
            >
              <Mic className="w-6 h-6" />
            </button>

            <NavLink
              to="/documents"
              className={({ isActive }) =>
                `flex flex-col items-center gap-0.5 px-3 py-1 rounded-xl text-[11px] font-medium ${
                  isActive ? 'text-[#15803D] font-semibold' : 'text-[#4A5D73]'
                }`
              }
            >
              <FileText className="w-5 h-5" />
              <span>{t('nav_docs')}</span>
            </NavLink>

            <NavLink
              to="/more"
              className={({ isActive }) =>
                `flex flex-col items-center gap-0.5 px-3 py-1 rounded-xl text-[11px] font-medium ${
                  isActive ? 'text-[#15803D] font-semibold' : 'text-[#4A5D73]'
                }`
              }
            >
              <Menu className="w-5 h-5" />
              <span>{t('nav_more')}</span>
            </NavLink>
          </nav>
        )}
      </div>
    </div>
  )
}
