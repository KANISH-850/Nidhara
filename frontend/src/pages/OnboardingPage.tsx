import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { apiFetch, ApiError } from '../services/api'
import { useAuthStore } from '../stores/authStore'
import { MobileLayout } from '../components/MobileLayout'

export const OnboardingPage: React.FC = () => {
  const navigate = useNavigate()
  const { user, setUser } = useAuthStore()
  const [name, setName] = useState('')
  const [category, setCategory] = useState('Textile & Garments')
  const [location, setLocation] = useState('')
  const [months, setMonths] = useState(12)
  const [employees, setEmployees] = useState(2)
  const [objective, setObjective] = useState('working_capital')
  const [udyam, setUdyam] = useState('')
  const [consentDocs, setConsentDocs] = useState(true)
  const [consentAI, setConsentAI] = useState(true)
  const [consentExtAI, setConsentExtAI] = useState(false)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!consentDocs) {
      setError('Document collection consent is required to use NIDHARA.')
      return
    }
    setLoading(true)
    setError('')
    try {
      const res = await apiFetch<{ id: string; name: string }>('/api/business/onboarding', {
        method: 'POST',
        body: JSON.stringify({
          name,
          category,
          location,
          operating_duration_months: Number(months),
          employees_count: Number(employees),
          financing_objective: objective,
          udyam_number_masked: udyam || null,
          consent_document_collection: consentDocs,
          consent_ai_processing: consentAI,
          consent_external_ai: consentExtAI,
        }),
      })
      if (user) {
        setUser({ ...user, business_id: res.id, business_name: res.name, onboarding_completed: true })
      }
      navigate('/dashboard')
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to save business profile')
    } finally {
      setLoading(false)
    }
  }

  return (
    <MobileLayout title="Business Onboarding" hideNav>
      <form onSubmit={handleSubmit} className="space-y-4 bg-white p-5 rounded-3xl border border-[#E5E7EB]">
        <div>
          <h2 className="text-base font-bold text-[#0F2942]">Tell us about your business</h2>
          <p className="text-xs text-[#4A5D73]">This helps NIDHARA match schemes & organize your evidence.</p>
        </div>

        {error && <div className="p-3 rounded-xl bg-red-50 text-xs text-red-700">{error}</div>}

        <div>
          <label className="block text-xs font-semibold text-[#0F2942] mb-1">Business Name</label>
          <input
            type="text"
            required
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="e.g. Sri Murugan Textiles"
            className="w-full px-3 py-2.5 rounded-xl border border-[#D1D5DB] text-sm"
          />
        </div>

        <div>
          <label className="block text-xs font-semibold text-[#0F2942] mb-1">Business Category</label>
          <select
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className="w-full px-3 py-2.5 rounded-xl border border-[#D1D5DB] text-sm bg-white"
          >
            <option value="Textile & Garments">Textile & Garments</option>
            <option value="Kirana / Grocery">Kirana / Grocery</option>
            <option value="Retail Shop">Retail Shop</option>
            <option value="Tailoring">Tailoring</option>
            <option value="Micro-Manufacturing">Micro-Manufacturing</option>
            <option value="Service Business">Service Business</option>
          </select>
        </div>

        <div>
          <label className="block text-xs font-semibold text-[#0F2942] mb-1">Location (City, State)</label>
          <input
            type="text"
            required
            value={location}
            onChange={(e) => setLocation(e.target.value)}
            placeholder="e.g. Tiruppur, Tamil Nadu"
            className="w-full px-3 py-2.5 rounded-xl border border-[#D1D5DB] text-sm"
          />
        </div>

        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className="block text-xs font-semibold text-[#0F2942] mb-1">Months Operating</label>
            <input
              type="number"
              min={0}
              value={months}
              onChange={(e) => setMonths(Number(e.target.value))}
              className="w-full px-3 py-2.5 rounded-xl border border-[#D1D5DB] text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-[#0F2942] mb-1">Employees</label>
            <input
              type="number"
              min={1}
              value={employees}
              onChange={(e) => setEmployees(Number(e.target.value))}
              className="w-full px-3 py-2.5 rounded-xl border border-[#D1D5DB] text-sm"
            />
          </div>
        </div>

        <div>
          <label className="block text-xs font-semibold text-[#0F2942] mb-1">Primary Financing Objective</label>
          <select
            value={objective}
            onChange={(e) => setObjective(e.target.value)}
            className="w-full px-3 py-2.5 rounded-xl border border-[#D1D5DB] text-sm bg-white"
          >
            <option value="working_capital">Working Capital</option>
            <option value="business_expansion">Business Expansion</option>
            <option value="equipment_purchase">Equipment Purchase</option>
            <option value="inventory_purchase">Inventory Purchase</option>
            <option value="government_scheme">Government Scheme Support</option>
          </select>
        </div>

        <div>
          <label className="block text-xs font-semibold text-[#0F2942] mb-1">Udyam Number (Optional, masked)</label>
          <input
            type="text"
            value={udyam}
            onChange={(e) => setUdyam(e.target.value)}
            placeholder="UDYAM-TN-00-0000000"
            className="w-full px-3 py-2.5 rounded-xl border border-[#D1D5DB] text-sm"
          />
        </div>

        <div className="p-3.5 rounded-2xl bg-[#ECFDF5] border border-[#A7F3D0] space-y-2.5">
          <div className="text-xs font-bold text-[#0F2942]">Consent & Privacy</div>
          <label className="flex items-start gap-2 text-xs text-[#4A5D73]">
            <input type="checkbox" checked={consentDocs} onChange={(e) => setConsentDocs(e.target.checked)} className="mt-0.5" />
            <span>I consent to storing my business receipts and financial records securely.</span>
          </label>
          <label className="flex items-start gap-2 text-xs text-[#4A5D73]">
            <input type="checkbox" checked={consentAI} onChange={(e) => setConsentAI(e.target.checked)} className="mt-0.5" />
            <span>I consent to local OCR & EvidenceGraph processing.</span>
          </label>
          <label className="flex items-start gap-2 text-xs text-[#4A5D73]">
            <input type="checkbox" checked={consentExtAI} onChange={(e) => setConsentExtAI(e.target.checked)} className="mt-0.5" />
            <span>Optional: Allow external Gemini AI assistance when configured.</span>
          </label>
        </div>

        <button
          type="submit"
          disabled={loading}
          className="w-full py-3.5 rounded-2xl bg-[#15803D] text-white font-bold text-sm"
        >
          {loading ? 'Saving...' : 'Complete Onboarding'}
        </button>
      </form>
    </MobileLayout>
  )
}
