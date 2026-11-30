import React, { useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Upload, CheckCircle2, AlertTriangle, FileText } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { apiFetch, ApiError, formatINR } from '../services/api'
import { MobileLayout } from '../components/MobileLayout'

interface DocItem {
  id: string
  filename: string
  doc_type: string
  status: string
  extracted_text?: string
  extracted_fields: Record<string, any>
  is_duplicate_file: boolean
  created_at: string
}

export const DocumentsPage: React.FC = () => {
  const { t } = useTranslation()
  const qc = useQueryClient()
  const [docType, setDocType] = useState('receipt')
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState('')
  const [selectedDoc, setSelectedDoc] = useState<DocItem | null>(null)
  const [editAmount, setEditAmount] = useState('')
  const [editTxType, setEditTxType] = useState('expense')

  const { data: docs = [] } = useQuery({
    queryKey: ['documents'],
    queryFn: () => apiFetch<DocItem[]>('/api/documents'),
  })

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return
    setUploading(true)
    setError('')
    try {
      const form = new FormData()
      form.append('file', file)
      form.append('doc_type', docType)
      const doc = await apiFetch<DocItem>('/api/documents/upload', { method: 'POST', body: form })
      qc.invalidateQueries({ queryKey: ['documents'] })
      setSelectedDoc(doc)
      setEditAmount(String(doc.extracted_fields?.amount || ''))
      setEditTxType(doc.extracted_fields?.tx_type || 'expense')
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Upload failed')
    } finally {
      setUploading(false)
    }
  }

  const handleConfirm = async () => {
    if (!selectedDoc || !editAmount) return
    await apiFetch(`/api/documents/${selectedDoc.id}/confirm`, {
      method: 'POST',
      body: JSON.stringify({
        tx_type: editTxType,
        category: editTxType === 'income' ? 'Product sales' : 'Inventory',
        amount: Number(editAmount),
        payment_method: selectedDoc.extracted_fields?.payment_method || 'cash',
        reference_id: selectedDoc.extracted_fields?.reference_id || null,
      }),
    })
    setSelectedDoc(null)
    qc.invalidateQueries({ queryKey: ['documents'] })
    qc.invalidateQueries({ queryKey: ['dashboard'] })
  }

  return (
    <MobileLayout title={t('documents_title')}>
      <div className="space-y-4">
        <div className="bg-white rounded-3xl p-4 border border-[#E5E7EB] space-y-3">
          <label className="block text-xs font-bold text-[#0F2942]">{t('doc_type')}</label>
          <select
            value={docType}
            onChange={(e) => setDocType(e.target.value)}
            className="w-full px-3 py-2.5 rounded-xl border border-[#D1D5DB] text-xs bg-white"
          >
            <option value="receipt">Purchase Receipt</option>
            <option value="sales_invoice">Sales Invoice</option>
            <option value="upi_record">UPI Transaction Export</option>
            <option value="bank_statement">Bank Statement</option>
            <option value="electricity_bill">Electricity / Utility Bill</option>
          </select>

          <label className="flex flex-col items-center justify-center border-2 border-dashed border-[#A7F3D0] bg-[#ECFDF5] rounded-2xl p-6 cursor-pointer">
            <Upload className="w-7 h-7 text-[#15803D] mb-2" />
            <span className="text-xs font-bold text-[#0F2942]">
              {uploading ? 'Running Local OCR...' : 'Tap to Capture or Upload (JPG, PNG, PDF, CSV)'}
            </span>
            <input type="file" accept=".jpg,.jpeg,.png,.pdf,.csv" onChange={handleUpload} className="hidden" />
          </label>

          {error && <div className="p-2.5 rounded-xl bg-red-50 text-xs text-red-700">{error}</div>}
        </div>

        {selectedDoc && (
          <div className="bg-white rounded-3xl p-4 border border-[#A7F3D0] space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-bold text-[#0F2942]">{t('review_extracted')}</h3>
              {selectedDoc.is_duplicate_file && (
                <span className="text-[10px] px-2 py-0.5 rounded-full bg-[#FFF7ED] text-[#EA580C] font-bold">
                  Duplicate File
                </span>
              )}
            </div>
            {/* Structured Summary Card */}
            <div className="grid grid-cols-2 gap-2 text-[11px] bg-[#FAF8F5] p-3 rounded-2xl border border-[#E5E7EB]">
              <div><span className="text-[#4A5D73]">Merchant:</span> <span className="font-bold text-[#0F2942]">{selectedDoc.extracted_fields?.merchant_name || '—'}</span></div>
              <div><span className="text-[#4A5D73]">Invoice #:</span> <span className="font-bold text-[#0F2942]">{selectedDoc.extracted_fields?.invoice_number || '—'}</span></div>
              <div><span className="text-[#4A5D73]">Date:</span> <span className="font-bold text-[#0F2942]">{selectedDoc.extracted_fields?.document_date || '—'}</span></div>
              <div><span className="text-[#4A5D73]">GSTIN:</span> <span className="font-bold text-[#0F2942]">{selectedDoc.extracted_fields?.gstin || '—'}</span></div>
            </div>
            {Array.isArray(selectedDoc.extracted_fields?.line_items) && selectedDoc.extracted_fields.line_items.length > 0 && (
              <div className="overflow-x-auto border border-[#E5E7EB] rounded-2xl">
                <table className="w-full text-[11px] text-left">
                  <thead className="bg-[#ECFDF5] text-[#15803D]">
                    <tr><th className="p-2">Item</th><th className="p-2">Qty</th><th className="p-2">Price</th><th className="p-2">Amount</th></tr>
                  </thead>
                  <tbody className="divide-y divide-[#F3F4F6]">
                    {selectedDoc.extracted_fields.line_items.map((li: any, idx: number) => (
                      <tr key={idx}><td className="p-2 font-medium">{li.description}</td><td className="p-2">{li.quantity}</td><td className="p-2">{formatINR(li.unit_price)}</td><td className="p-2 font-bold">{formatINR(li.amount)}</td></tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
            <div className="text-xs text-[#4A5D73] bg-[#FAF8F5] p-2.5 rounded-xl max-h-24 overflow-y-auto">
              {selectedDoc.extracted_text || 'No embedded text detected. Enter amount manually below.'}
            </div>
            <div className="grid grid-cols-2 gap-2">
              <select
                value={editTxType}
                onChange={(e) => setEditTxType(e.target.value)}
                className="px-3 py-2 rounded-xl border border-[#D1D5DB] text-xs bg-white"
              >
                <option value="income">Income</option>
                <option value="expense">Expense</option>
              </select>
              <input
                type="number"
                value={editAmount}
                onChange={(e) => setEditAmount(e.target.value)}
                placeholder="Amount (INR)"
                className="px-3 py-2 rounded-xl border border-[#D1D5DB] text-xs"
              />
            </div>
            <button
              onClick={handleConfirm}
              disabled={!editAmount}
              className="w-full py-2.5 rounded-xl bg-[#15803D] text-white text-xs font-bold disabled:opacity-50"
            >
              {t('confirm_add_ledger')}
            </button>
          </div>
        )}

        <div className="bg-white rounded-3xl p-4 border border-[#E5E7EB] space-y-2">
          <h3 className="text-sm font-bold text-[#0F2942]">{t('uploaded_documents')} ({docs.length})</h3>
          {docs.length === 0 ? (
            <p className="text-xs text-[#4A5D73] py-4 text-center">No documents uploaded yet.</p>
          ) : (
            docs.map((d) => (
              <div
                key={d.id}
                onClick={() => {
                  setSelectedDoc(d)
                  setEditAmount(String(d.extracted_fields?.amount || ''))
                  setEditTxType(d.extracted_fields?.tx_type || 'expense')
                }}
                className="p-3 rounded-2xl bg-[#FAF8F5] border border-[#E5E7EB] flex items-center justify-between cursor-pointer"
              >
                <div className="flex items-center gap-2.5 min-w-0">
                  <FileText className="w-4 h-4 text-[#15803D] shrink-0" />
                  <div className="min-w-0">
                    <div className="text-xs font-bold text-[#0F2942] truncate">{d.filename}</div>
                    <div className="text-[11px] text-[#4A5D73]">
                      {d.doc_type} • {d.extracted_fields?.amount ? formatINR(d.extracted_fields.amount) : 'Needs review'}
                    </div>
                  </div>
                </div>
                {d.status === 'confirmed' ? (
                  <CheckCircle2 className="w-4 h-4 text-[#15803D] shrink-0" />
                ) : (
                  <AlertTriangle className="w-4 h-4 text-[#EA580C] shrink-0" />
                )}
              </div>
            ))
          )}
        </div>
      </div>
    </MobileLayout>
  )
}
