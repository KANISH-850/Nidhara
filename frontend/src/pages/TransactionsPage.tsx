import React, { useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Plus, Trash2, Search } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { apiFetch, formatINR } from '../services/api'
import { MobileLayout } from '../components/MobileLayout'
import { tCategory, tEvidenceStatus, tPayment } from '../utils/localization'

interface Tx {
  id: string
  tx_type: string
  category: string
  amount: number
  tx_date: string
  payment_method: string
  evidence_status: string
  description?: string
}

export const TransactionsPage: React.FC = () => {
  const { t } = useTranslation()
  const qc = useQueryClient()
  const [search, setSearch] = useState('')
  const [showAdd, setShowAdd] = useState(false)
  const [txType, setTxType] = useState<'income' | 'expense' | 'special'>('income')
  const [category, setCategory] = useState('Product sales')
  const [amount, setAmount] = useState('')
  const [paymentMethod, setPaymentMethod] = useState('cash')
  const [description, setDescription] = useState('')

  const { data: txs = [], isLoading } = useQuery({
    queryKey: ['transactions', search],
    queryFn: () => apiFetch<Tx[]>(`/api/transactions${search ? `?search=${encodeURIComponent(search)}` : ''}`),
  })

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault()
    await apiFetch('/api/transactions', {
      method: 'POST',
      body: JSON.stringify({
        tx_type: txType,
        category,
        special_classification: txType === 'special' ? 'personal_transfer' : null,
        amount: Number(amount),
        payment_method: paymentMethod,
        description,
      }),
    })
    setAmount('')
    setDescription('')
    setShowAdd(false)
    qc.invalidateQueries({ queryKey: ['transactions'] })
    qc.invalidateQueries({ queryKey: ['dashboard'] })
  }

  const handleVoid = async (id: string) => {
    await apiFetch(`/api/transactions/${id}`, { method: 'DELETE' })
    qc.invalidateQueries({ queryKey: ['transactions'] })
    qc.invalidateQueries({ queryKey: ['dashboard'] })
  }

  return (
    <MobileLayout title={t('bookkeeping_title')}>
      <div className="space-y-4">
        <div className="flex gap-2">
          <div className="flex-1 relative">
            <Search className="w-4 h-4 text-[#4A5D73] absolute left-3 top-3" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search transactions..."
              className="w-full pl-9 pr-3 py-2.5 rounded-2xl bg-white border border-[#E5E7EB] text-xs"
            />
          </div>
          <button
            onClick={() => setShowAdd(!showAdd)}
            className="px-4 py-2.5 rounded-2xl bg-[#15803D] text-white text-xs font-bold flex items-center gap-1"
          >
            <Plus className="w-4 h-4" />
            <span>Add</span>
          </button>
        </div>

        {showAdd && (
          <form onSubmit={handleAdd} className="bg-white rounded-3xl p-4 border border-[#A7F3D0] space-y-3">
            <div className="grid grid-cols-3 gap-2">
              {(['income', 'expense', 'special'] as const).map((t) => (
                <button
                  type="button"
                  key={t}
                  onClick={() => {
                    setTxType(t)
                    setCategory(t === 'income' ? 'Product sales' : t === 'expense' ? 'Inventory' : 'Personal transfer')
                  }}
                  className={`py-2 rounded-xl text-xs font-bold capitalize ${
                    txType === t ? 'bg-[#15803D] text-white' : 'bg-[#FAF8F5] text-[#4A5D73]'
                  }`}
                >
                  {t}
                </button>
              ))}
            </div>
            <input
              type="number"
              required
              min={1}
              value={amount}
              onChange={(e) => setAmount(e.target.value)}
              placeholder="Amount (INR)"
              className="w-full px-3 py-2.5 rounded-xl border border-[#D1D5DB] text-sm"
            />
            <div className="grid grid-cols-2 gap-2">
              <input
                type="text"
                required
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                placeholder="Category"
                className="w-full px-3 py-2.5 rounded-xl border border-[#D1D5DB] text-xs"
              />
              <select
                value={paymentMethod}
                onChange={(e) => setPaymentMethod(e.target.value)}
                className="w-full px-3 py-2.5 rounded-xl border border-[#D1D5DB] text-xs bg-white"
              >
                <option value="cash">Cash</option>
                <option value="upi">UPI</option>
                <option value="bank">Bank</option>
              </select>
            </div>
            <input
              type="text"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Description (optional)"
              className="w-full px-3 py-2.5 rounded-xl border border-[#D1D5DB] text-xs"
            />
            <button type="submit" className="w-full py-2.5 rounded-xl bg-[#15803D] text-white text-xs font-bold">
              Save Transaction
            </button>
          </form>
        )}

        <div className="bg-white rounded-3xl p-4 border border-[#E5E7EB] divide-y divide-[#F3F4F6]">
          {isLoading ? (
            <p className="text-xs text-[#4A5D73] py-6 text-center">Loading...</p>
          ) : txs.length === 0 ? (
            <p className="text-xs text-[#4A5D73] py-6 text-center">No transactions found.</p>
          ) : (
            txs.map((tx) => (
              <div key={tx.id} className="py-3 flex items-center justify-between gap-2">
                <div className="min-w-0">
                  <div className="text-xs font-bold text-[#0F2942]">{tCategory(t, tx.category)}</div>
                  <div className="text-[11px] text-[#4A5D73] truncate">
                    {tx.tx_date} • {tPayment(t, tx.payment_method)} • {tx.description || tEvidenceStatus(t, tx.evidence_status)}
                  </div>
                </div>
                <div className="flex items-center gap-2.5 shrink-0">
                  <span className={`text-xs font-extrabold ${tx.tx_type === 'income' ? 'text-[#15803D]' : 'text-[#EA580C]'}`}>
                    {tx.tx_type === 'expense' ? '-' : '+'}
                    {formatINR(tx.amount)}
                  </span>
                  <button onClick={() => handleVoid(tx.id)} className="text-[#9CA3AF] hover:text-red-600" aria-label="Void transaction">
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </MobileLayout>
  )
}
