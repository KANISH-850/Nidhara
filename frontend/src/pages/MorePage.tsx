import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Bot, LogOut, Shield, Play, Network, FileSpreadsheet } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { apiFetch } from '../services/api'
import { useAuthStore } from '../stores/authStore'
import { MobileLayout } from '../components/MobileLayout'

export const MorePage: React.FC = () => {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const qc = useQueryClient()
  const { user, logout } = useAuthStore()
  const [runningAgents, setRunningAgents] = useState(false)

  const { data: agentRuns = [] } = useQuery({
    queryKey: ['agent-runs'],
    queryFn: () => apiFetch<Array<{ id: string; agent_name: string; status: string; summary: string }>>('/api/agents/runs'),
  })

  const handleOrchestrate = async () => {
    setRunningAgents(true)
    try {
      await apiFetch('/api/agents/orchestrate', { method: 'POST' })
      qc.invalidateQueries({ queryKey: ['agent-runs'] })
    } finally {
      setRunningAgents(false)
    }
  }

  const handleLogout = async () => {
    await apiFetch('/api/auth/logout', { method: 'POST' })
    logout()
    navigate('/welcome')
  }

  return (
    <MobileLayout title={t('more_title')}>
      <div className="space-y-4">
        <div className="bg-white rounded-3xl p-4 border border-[#E5E7EB]">
          <div className="text-sm font-extrabold text-[#0F2942]">{user?.full_name}</div>
          <div className="text-xs text-[#4A5D73]">
            {user?.email} • {user?.role ? t(`role_${user.role}`, user.role) : ''}
          </div>
        </div>

        {/* 4-Agent Orchestration */}
        <div className="bg-white rounded-3xl p-4 border border-[#A7F3D0] space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Bot className="w-5 h-5 text-[#15803D]" />
              <h3 className="text-sm font-bold text-[#0F2942]">{t('ai_pipeline')}</h3>
            </div>
            <button
              onClick={handleOrchestrate}
              disabled={runningAgents}
              className="px-3 py-1.5 rounded-xl bg-[#15803D] text-white text-xs font-bold flex items-center gap-1"
            >
              <Play className="w-3.5 h-3.5" />
              <span>{runningAgents ? t('running') : t('run_all')}</span>
            </button>
          </div>
          {agentRuns.slice(0, 4).map((r) => (
            <div key={r.id} className="p-2.5 rounded-xl bg-[#FAF8F5] text-xs">
              <div className="font-bold text-[#0F2942]">{r.agent_name} — {r.status}</div>
              <div className="text-[11px] text-[#4A5D73]">{r.summary}</div>
            </div>
          ))}
        </div>

        <div className="space-y-2">
          <button
            onClick={() => navigate('/evidence')}
            className="w-full p-3.5 rounded-2xl bg-white border border-[#E5E7EB] flex items-center gap-3 text-xs font-bold text-[#0F2942]"
          >
            <Network className="w-4 h-4 text-[#15803D]" />
            <span>{t('evidence_link')}</span>
          </button>

          <button
            onClick={() => navigate('/dossier')}
            className="w-full p-3.5 rounded-2xl bg-white border border-[#E5E7EB] flex items-center gap-3 text-xs font-bold text-[#0F2942]"
          >
            <FileSpreadsheet className="w-4 h-4 text-[#15803D]" />
            <span>{t('dossier_link')}</span>
          </button>

          {(user?.role === 'ADMIN' || user?.role === 'REVIEWER') && (
            <button
              onClick={() => navigate('/admin')}
              className="w-full p-3.5 rounded-2xl bg-[#FFF7ED] border border-[#FED7AA] flex items-center gap-3 text-xs font-bold text-[#EA580C]"
            >
              <Shield className="w-4 h-4" />
              <span>{t('admin_link')}</span>
            </button>
          )}

          <button
            onClick={handleLogout}
            className="w-full p-3.5 rounded-2xl bg-white border border-red-200 flex items-center gap-3 text-xs font-bold text-red-600"
          >
            <LogOut className="w-4 h-4" />
            <span>{t('logout')}</span>
          </button>
        </div>
      </div>
    </MobileLayout>
  )
}
