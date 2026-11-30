import React from 'react'
import { useQuery } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { Mic, Camera, TrendingUp, TrendingDown, ShieldCheck, ArrowRight, Network, FileSpreadsheet } from 'lucide-react'
import { apiFetch, formatINR } from '../services/api'
import { useAuthStore } from '../stores/authStore'
import { MobileLayout } from '../components/MobileLayout'
import { ProgressRing } from '../components/ProgressRing'
import { tCategory, tEvidenceStatus, tPayment } from '../utils/localization'

interface DashboardData {
  business: { id: string; name: string; category: string; location: string; is_demo: boolean }
  summary: {
    recorded_business_revenue: number
    recorded_business_expenses: number
    recorded_net_cash_flow: number
    business_operating_result: number
    transaction_count: number
    document_count: number
  }
  recent_transactions: Array<{
    id: string
    tx_type: string
    category: string
    amount: number
    tx_date: string
    payment_method: string
    evidence_status: string
    description?: string
  }>
}

export const DashboardPage: React.FC = () => {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const user = useAuthStore((s) => s.user)

  const { data: dash, isLoading } = useQuery({
    queryKey: ['dashboard'],
    queryFn: () => apiFetch<DashboardData>('/api/transactions/dashboard'),
  })

  const { data: readiness } = useQuery({
    queryKey: ['readiness'],
    queryFn: () => apiFetch<{ readiness_score: number }>('/api/schemes/readiness'),
  })

  const { data: evidence } = useQuery({
    queryKey: ['evidence-summary'],
    queryFn: () => apiFetch<{ evidence_supported_revenue: number; status: string }>('/api/evidence/graph'),
  })

  return (
    <MobileLayout>
      <div className="space-y-4">
        {dash?.business.is_demo && (
          <div className="px-3.5 py-2 rounded-2xl bg-[#FFF7ED] border border-[#FED7AA] text-[11px] font-semibold text-[#EA580C]">
            {t('demo_banner')}
          </div>
        )}

        {/* Greeting & Readiness Card */}
        <div className="bg-[#ECFDF5] border border-[#A7F3D0] rounded-3xl p-4 flex items-center justify-between gap-3">
          <div className="flex-1 min-w-0">
            <p className="text-xs font-medium text-[#15803D]">
              {t('greeting')}, {user?.full_name?.split(' ')[0]}
            </p>
            <h2 className="text-base font-extrabold text-[#0F2942] truncate">
              {dash?.business.name || 'Your Business'}
            </h2>
            <p className="text-[11px] text-[#4A5D73] truncate">
              {dash?.business.category} • {dash?.business.location}
            </p>
            <button
              onClick={() => navigate('/schemes')}
              className="mt-2.5 inline-flex items-center gap-1 text-xs font-bold text-[#15803D]"
            >
              <span>{t('view_credit_journey')}</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>
          <ProgressRing percent={readiness?.readiness_score ?? 0} size={86} label={t('readiness_score')} />
        </div>

        {/* Quick Actions: TALK & SCAN */}
        <div className="grid grid-cols-2 gap-3">
          <button
            onClick={() => navigate('/voice')}
            className="bg-[#15803D] text-white rounded-2xl p-3.5 flex items-center gap-3 shadow-sm active:scale-[0.98] transition text-left"
          >
            <div className="w-10 h-10 rounded-xl bg-white/15 flex items-center justify-center shrink-0">
              <Mic className="w-5 h-5" />
            </div>
            <div>
              <div className="text-xs font-bold">{t('quick_talk')}</div>
              <div className="text-[10px] text-white/80">Voice / Text AI</div>
            </div>
          </button>

          <button
            onClick={() => navigate('/documents')}
            className="bg-white border border-[#E5E7EB] text-[#0F2942] rounded-2xl p-3.5 flex items-center gap-3 shadow-sm active:scale-[0.98] transition text-left"
          >
            <div className="w-10 h-10 rounded-xl bg-[#FFF7ED] text-[#EA580C] flex items-center justify-center shrink-0">
              <Camera className="w-5 h-5" />
            </div>
            <div>
              <div className="text-xs font-bold">{t('quick_scan')}</div>
              <div className="text-[10px] text-[#4A5D73]">OCR & Receipts</div>
            </div>
          </button>
        </div>

        {/* Financial Summary Grid */}
        {isLoading ? (
          <div className="h-28 rounded-3xl bg-white border border-[#E5E7EB] animate-pulse" />
        ) : (
          <div className="grid grid-cols-2 gap-3">
            <div className="bg-white rounded-2xl p-3.5 border border-[#E5E7EB]">
              <div className="flex items-center gap-1.5 text-[11px] font-semibold text-[#4A5D73]">
                <TrendingUp className="w-3.5 h-3.5 text-[#15803D]" />
                <span>{t('income_summary')}</span>
              </div>
              <div className="text-lg font-extrabold text-[#0F2942] mt-1">
                {formatINR(dash?.summary.recorded_business_revenue)}
              </div>
            </div>

            <div className="bg-white rounded-2xl p-3.5 border border-[#E5E7EB]">
              <div className="flex items-center gap-1.5 text-[11px] font-semibold text-[#4A5D73]">
                <TrendingDown className="w-3.5 h-3.5 text-[#EA580C]" />
                <span>{t('expense_summary')}</span>
              </div>
              <div className="text-lg font-extrabold text-[#0F2942] mt-1">
                {formatINR(dash?.summary.recorded_business_expenses)}
              </div>
            </div>

            <div
              onClick={() => navigate('/evidence')}
              role="button"
              tabIndex={0}
              className="col-span-2 bg-white rounded-2xl p-4 border border-[#A7F3D0] flex items-center justify-between"
            >
              <div>
                <div className="flex items-center gap-1.5 text-xs font-bold text-[#15803D]">
                  <ShieldCheck className="w-4 h-4" />
                  <span>{t('evidence_floor')}</span>
                </div>
                <div className="text-xl font-extrabold text-[#0F2942] mt-0.5">
                  {formatINR(evidence?.evidence_supported_revenue)}
                </div>
                <div className="text-[11px] text-[#4A5D73]">
                  {t('dedup_corroborated')} • {t('net_cash_flow')}: {formatINR(dash?.summary.recorded_net_cash_flow)}
                </div>
              </div>
              <Network className="w-6 h-6 text-[#15803D]" />
            </div>
          </div>
        )}

        {/* Quick Links to Bookkeeping & Dossier */}
        <div className="grid grid-cols-2 gap-3">
          <button
            onClick={() => navigate('/transactions')}
            className="bg-white border border-[#E5E7EB] rounded-2xl p-3 text-left flex items-center justify-between"
          >
            <span className="text-xs font-bold text-[#0F2942]">{t('bookkeeping_count')} ({dash?.summary.transaction_count ?? 0})</span>
            <ArrowRight className="w-4 h-4 text-[#4A5D73]" />
          </button>
          <button
            onClick={() => navigate('/dossier')}
            className="bg-white border border-[#E5E7EB] rounded-2xl p-3 text-left flex items-center justify-between"
          >
            <span className="text-xs font-bold text-[#0F2942]">{t('dossier_pdf')}</span>
            <FileSpreadsheet className="w-4 h-4 text-[#15803D]" />
          </button>
        </div>

        {/* Recent Activity */}
        <div className="bg-white rounded-3xl p-4 border border-[#E5E7EB]">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-bold text-[#0F2942]">{t('recent_activity')}</h3>
            <button onClick={() => navigate('/transactions')} className="text-xs font-semibold text-[#15803D]">
              {t('see_all')}
            </button>
          </div>
          {dash?.recent_transactions.length === 0 ? (
            <p className="text-xs text-[#4A5D73] py-4 text-center">
              {t('no_transactions')}
            </p>
          ) : (
            <div className="divide-y divide-[#F3F4F6]">
              {dash?.recent_transactions.map((tx) => (
                <div key={tx.id} className="py-2.5 flex items-center justify-between gap-2">
                  <div className="min-w-0">
                    <div className="text-xs font-bold text-[#0F2942] truncate">{tCategory(t, tx.category)}</div>
                    <div className="text-[11px] text-[#4A5D73] truncate">
                      {tx.tx_date} • {tPayment(t, tx.payment_method)} • {tEvidenceStatus(t, tx.evidence_status)}
                    </div>
                  </div>
                  <div
                    className={`text-xs font-extrabold shrink-0 ${
                      tx.tx_type === 'income'
                        ? 'text-[#15803D]'
                        : tx.tx_type === 'expense'
                        ? 'text-[#EA580C]'
                        : 'text-[#4A5D73]'
                    }`}
                  >
                    {tx.tx_type === 'expense' ? '-' : '+'}
                    {formatINR(tx.amount)}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </MobileLayout>
  )
}
