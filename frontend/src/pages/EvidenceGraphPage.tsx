import React from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { RefreshCw, ShieldCheck, AlertCircle, GitMerge } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { apiFetch, formatINR } from '../services/api'
import { MobileLayout } from '../components/MobileLayout'

interface EvidenceData {
  calculation_version: string
  status: string
  evidence_supported_revenue: number
  documented_operating_expenses: number
  included_events: Array<{
    economic_event_id: string
    canonical_amount: number
    event_date: string
    corroboration_status: string
    supporting_sources_count: number
    explanation: string
  }>
  excluded_records: Array<{
    transaction_id: string
    amount: number
    reason: string
  }>
  assumptions: string[]
  graph: {
    nodes: Array<{ id: string; node_type: string; label: string }>
    edges: Array<{ id: string; relation_type: string; note: string }>
  }
}

export const EvidenceGraphPage: React.FC = () => {
  const { t } = useTranslation()
  const qc = useQueryClient()
  const { data, isLoading } = useQuery({
    queryKey: ['evidence-graph'],
    queryFn: () => apiFetch<EvidenceData>('/api/evidence/graph'),
  })

  const handleReconcile = async () => {
    await apiFetch('/api/evidence/reconcile', { method: 'POST' })
    qc.invalidateQueries({ queryKey: ['evidence-graph'] })
    qc.invalidateQueries({ queryKey: ['evidence-summary'] })
  }

  return (
    <MobileLayout title={t('evidence_title')}>
      <div className="space-y-4">
        <div className="bg-[#ECFDF5] border border-[#A7F3D0] rounded-3xl p-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-1.5 text-xs font-bold text-[#15803D]">
              <ShieldCheck className="w-4 h-4" />
              <span>Evidence-Supported Income Floor</span>
            </div>
            <button onClick={handleReconcile} className="p-1.5 rounded-full bg-white text-[#15803D]">
              <RefreshCw className="w-3.5 h-3.5" />
            </button>
          </div>
          <div className="text-2xl font-extrabold text-[#0F2942] mt-1">
            {isLoading ? '...' : formatINR(data?.evidence_supported_revenue)}
          </div>
          <p className="text-[11px] text-[#4A5D73] mt-1">
            Documented Operating Expenses: {formatINR(data?.documented_operating_expenses)} • Graph:{' '}
            {data?.graph.nodes.length ?? 0} nodes, {data?.graph.edges.length ?? 0} edges
          </p>
        </div>

        {/* Included Economic Events */}
        <div className="bg-white rounded-3xl p-4 border border-[#E5E7EB] space-y-2.5">
          <h3 className="text-sm font-bold text-[#0F2942] flex items-center gap-1.5">
            <GitMerge className="w-4 h-4 text-[#15803D]" />
            <span>Replayable Proof — Included Events</span>
          </h3>
          {data?.included_events.length === 0 ? (
            <p className="text-xs text-[#4A5D73]">Insufficient evidence. Record or upload income to build your proof.</p>
          ) : (
            data?.included_events.map((ev) => (
              <div key={ev.economic_event_id} className="p-3 rounded-2xl bg-[#FAF8F5] border border-[#E5E7EB]">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-extrabold text-[#15803D]">{formatINR(ev.canonical_amount)}</span>
                  <span className="text-[10px] px-2 py-0.5 rounded-full bg-[#ECFDF5] text-[#15803D] font-bold">
                    {ev.corroboration_status} ({ev.supporting_sources_count}x)
                  </span>
                </div>
                <p className="text-[11px] text-[#4A5D73] mt-1">{ev.explanation}</p>
              </div>
            ))
          )}
        </div>

        {/* Excluded Records */}
        {data && data.excluded_records.length > 0 && (
          <div className="bg-white rounded-3xl p-4 border border-[#FED7AA] space-y-2">
            <h3 className="text-sm font-bold text-[#0F2942] flex items-center gap-1.5">
              <AlertCircle className="w-4 h-4 text-[#EA580C]" />
              <span>Excluded / Deduplicated Records</span>
            </h3>
            {data.excluded_records.map((ex, i) => (
              <div key={i} className="p-2.5 rounded-xl bg-[#FFF7ED] text-[11px] text-[#0F2942]">
                <span className="font-bold">{formatINR(ex.amount)}:</span> {ex.reason}
              </div>
            ))}
          </div>
        )}
      </div>
    </MobileLayout>
  )
}
