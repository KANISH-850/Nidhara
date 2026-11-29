import React from 'react'
import { useQuery } from '@tanstack/react-query'
import { apiFetch } from '../services/api'
import { MobileLayout } from '../components/MobileLayout'

export const AdminPage: React.FC = () => {
  const { data: stats, error } = useQuery({
    queryKey: ['admin-stats'],
    queryFn: () => apiFetch<any>('/api/admin/stats'),
  })

  const { data: businesses = [] } = useQuery({
    queryKey: ['admin-businesses'],
    queryFn: () => apiFetch<any[]>('/api/admin/businesses'),
    enabled: !error,
  })

  return (
    <MobileLayout title="Admin & Reviewer Portal">
      {error ? (
        <div className="p-4 rounded-2xl bg-red-50 border border-red-200 text-xs text-red-700">
          Access denied. Administrative or Reviewer role required.
        </div>
      ) : (
        <div className="space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <div className="bg-white p-3.5 rounded-2xl border border-[#E5E7EB]">
              <div className="text-[11px] text-[#4A5D73]">Businesses</div>
              <div className="text-lg font-extrabold text-[#0F2942]">{stats?.total_businesses ?? 0}</div>
            </div>
            <div className="bg-white p-3.5 rounded-2xl border border-[#E5E7EB]">
              <div className="text-[11px] text-[#4A5D73]">Documents</div>
              <div className="text-lg font-extrabold text-[#0F2942]">{stats?.total_documents ?? 0}</div>
            </div>
          </div>

          <div className="bg-white rounded-3xl p-4 border border-[#E5E7EB] space-y-2">
            <h3 className="text-sm font-bold text-[#0F2942]">Registered MSMEs</h3>
            {businesses.map((b) => (
              <div key={b.id} className="p-2.5 rounded-xl bg-[#FAF8F5] text-xs">
                <div className="font-bold text-[#0F2942]">{b.name}</div>
                <div className="text-[11px] text-[#4A5D73]">{b.category} • {b.location}</div>
              </div>
            ))}
          </div>
        </div>
      )}
    </MobileLayout>
  )
}
