import React from 'react'
import { useQuery } from '@tanstack/react-query'
import { CheckCircle2, Circle, ExternalLink } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { apiFetch } from '../services/api'
import { MobileLayout } from '../components/MobileLayout'
import { ProgressRing } from '../components/ProgressRing'

interface ReadinessData {
  readiness_score: number
  note: string
  stages: Array<{ stage: number; title: string; completed: boolean }>
}

interface SchemeItem {
  id: string
  code?: string
  name: string
  administering_org: string
  scheme_type: string
  purpose: string
  official_url: string
  match_status: string
  missing_documents: string[]
}

export const SchemesPage: React.FC = () => {
  const { t } = useTranslation()
  const { data: readiness } = useQuery({
    queryKey: ['readiness'],
    queryFn: () => apiFetch<ReadinessData>('/api/schemes/readiness'),
  })

  const { data: schemes = [] } = useQuery({
    queryKey: ['schemes'],
    queryFn: () => apiFetch<SchemeItem[]>('/api/schemes'),
  })

  const translateDocType = (doc: string) => t(`doc_${doc}`, doc)

  return (
    <MobileLayout title={t('schemes_title')}>
      <div className="space-y-4">
        {/* Credit Journey */}
        <div className="bg-white rounded-3xl p-4 border border-[#E5E7EB]">
          <div className="flex items-center justify-between mb-3">
            <div>
              <h2 className="text-sm font-bold text-[#0F2942]">{t('credit_journey')}</h2>
              <p className="text-[11px] text-[#4A5D73] max-w-[210px]">{t('readiness_note')}</p>
            </div>
            <ProgressRing percent={readiness?.readiness_score ?? 0} size={74} />
          </div>

          <div className="space-y-2.5 mt-4">
            {readiness?.stages.map((st) => (
              <div key={st.stage} className="flex items-center gap-3">
                {st.completed ? (
                  <CheckCircle2 className="w-5 h-5 text-[#15803D] shrink-0" />
                ) : (
                  <Circle className="w-5 h-5 text-[#D1D5DB] shrink-0" />
                )}
                <span className={`text-xs font-semibold ${st.completed ? 'text-[#0F2942]' : 'text-[#4A5D73]'}`}>
                  {st.stage}. {t(`stage_${st.stage}`, st.title)}
                </span>
              </div>
            ))}
          </div>
        </div>

        {/* Schemes Directory */}
        <div className="space-y-3">
          <h3 className="text-sm font-bold text-[#0F2942]">{t('matched_schemes')}</h3>
          {schemes.map((s) => (
            <div key={s.id} className="bg-white rounded-3xl p-4 border border-[#E5E7EB] space-y-2">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <h4 className="text-xs font-extrabold text-[#0F2942]">{s.code ? t(`scheme_${s.code}_name`, s.name) : s.name}</h4>
                  <p className="text-[11px] text-[#4A5D73]">{s.code ? t(`scheme_${s.code}_org`, s.administering_org) : s.administering_org}</p>
                </div>
                <span
                  className={`text-[10px] px-2 py-0.5 rounded-full font-bold shrink-0 ${
                    s.match_status === 'potentially_relevant'
                      ? 'bg-[#ECFDF5] text-[#15803D]'
                      : 'bg-[#FFF7ED] text-[#EA580C]'
                  }`}
                >
                  {s.match_status === 'potentially_relevant' ? t('relevant') : t('needs_docs')}
                </span>
              </div>
              <p className="text-xs text-[#4A5D73]">{s.code ? t(`scheme_${s.code}_purpose`, s.purpose) : s.purpose}</p>
              {s.missing_documents.length > 0 && (
                <div className="text-[11px] text-[#EA580C] font-medium">
                  {t('missing_label')}: {s.missing_documents.map(translateDocType).join(', ')}
                </div>
              )}
              <a
                href={s.official_url}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1 text-xs font-bold text-[#15803D]"
              >
                <span>{t('official_portal')}</span>
                <ExternalLink className="w-3.5 h-3.5" />
              </a>
            </div>
          ))}
        </div>
      </div>
    </MobileLayout>
  )
}
