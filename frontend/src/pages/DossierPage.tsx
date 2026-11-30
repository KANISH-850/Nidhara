import React, { useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Download, FileSpreadsheet, Sparkles } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { apiFetch, formatINR } from '../services/api'
import { MobileLayout } from '../components/MobileLayout'

export const DossierPage: React.FC = () => {
  const { t } = useTranslation()
  const qc = useQueryClient()
  const [generating, setGenerating] = useState(false)

  const { data: dossier, isLoading } = useQuery({
    queryKey: ['dossier-latest'],
    queryFn: () => apiFetch<any>('/api/dossier/latest'),
  })

  const handleGenerate = async () => {
    setGenerating(true)
    try {
      await apiFetch('/api/dossier/generate', { method: 'POST' })
      qc.invalidateQueries({ queryKey: ['dossier-latest'] })
      qc.invalidateQueries({ queryKey: ['readiness'] })
    } finally {
      setGenerating(false)
    }
  }

  return (
    <MobileLayout title={t('dossier_title')}>
      <div className="space-y-4">
        <div className="grid grid-cols-2 gap-2.5">
          <button
            onClick={handleGenerate}
            disabled={generating}
            className="py-3 px-3 rounded-2xl bg-[#15803D] text-white text-xs font-bold flex items-center justify-center gap-1.5"
          >
            <Sparkles className="w-4 h-4" />
            <span>{generating ? 'Generating...' : 'Generate Snapshot'}</span>
          </button>
          <a
            href="/api/dossier/export/pdf"
            className="py-3 px-3 rounded-2xl bg-[#0F2942] text-white text-xs font-bold flex items-center justify-center gap-1.5"
          >
            <Download className="w-4 h-4" />
            <span>Download PDF</span>
          </a>
        </div>

        <a
          href="/api/dossier/export/csv"
          className="w-full py-2.5 px-3 rounded-2xl bg-white border border-[#E5E7EB] text-[#0F2942] text-xs font-bold flex items-center justify-center gap-1.5"
        >
          <FileSpreadsheet className="w-4 h-4 text-[#15803D]" />
          <span>Export Transactions CSV</span>
        </a>

        {isLoading ? (
          <div className="h-40 rounded-3xl bg-white animate-pulse" />
        ) : dossier ? (
          <div className="bg-white rounded-3xl p-4 border border-[#E5E7EB] space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-bold text-[#0F2942]">{dossier.business?.name}</h3>
              {dossier.version && (
                <span className="text-[10px] px-2 py-0.5 rounded-full bg-[#ECFDF5] text-[#15803D] font-bold">
                  v{dossier.version}
                </span>
              )}
            </div>
            <div className="grid grid-cols-2 gap-2 text-xs">
              <div className="p-3 rounded-2xl bg-[#FAF8F5]">
                <div className="text-[#4A5D73]">Business Revenue</div>
                <div className="font-extrabold text-[#0F2942] mt-0.5">
                  {formatINR(dossier.financial_summary?.recorded_business_revenue)}
                </div>
              </div>
              <div className="p-3 rounded-2xl bg-[#ECFDF5]">
                <div className="text-[#15803D]">Income Floor</div>
                <div className="font-extrabold text-[#0F2942] mt-0.5">
                  {formatINR(dossier.income_floor?.evidence_supported_revenue)}
                </div>
              </div>
            </div>
            <div className="p-3 rounded-2xl bg-[#FFF7ED] border border-[#FED7AA] text-[11px] text-[#0F2942]">
              {dossier.disclaimer}
            </div>
          </div>
        ) : null}
      </div>
    </MobileLayout>
  )
}
