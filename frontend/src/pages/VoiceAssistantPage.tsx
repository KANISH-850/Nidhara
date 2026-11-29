import React, { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { useQueryClient } from '@tanstack/react-query'
import { Mic, MicOff, Send, CheckCircle2, AlertCircle } from 'lucide-react'
import { apiFetch, formatINR } from '../services/api'
import { MobileLayout } from '../components/MobileLayout'

interface Proposal {
  tx_type: 'income' | 'expense' | 'special'
  category: string
  amount: number
  payment_method: string
  description: string
  tx_date: string
}

interface InterpretResponse {
  intent: string
  provider: string
  reply_text: string
  proposals: Proposal[]
  requires_confirmation: boolean
}

export const VoiceAssistantPage: React.FC = () => {
  const { t, i18n } = useTranslation()
  const qc = useQueryClient()
  const [transcript, setTranscript] = useState('')
  const [listening, setListening] = useState(false)
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<InterpretResponse | null>(null)
  const [savedMsg, setSavedMsg] = useState('')
  const [error, setError] = useState('')

  const startListening = () => {
    const SpeechRecognition = (window as unknown as { SpeechRecognition?: any; webkitSpeechRecognition?: any }).SpeechRecognition
      || (window as unknown as { webkitSpeechRecognition?: any }).webkitSpeechRecognition
    if (!SpeechRecognition) {
      setError('Browser Speech Recognition is unavailable here. Please type your transaction below.')
      return
    }
    setError('')
    const recognition = new SpeechRecognition()
    recognition.lang = i18n.language === 'ta' ? 'ta-IN' : i18n.language === 'hi' ? 'hi-IN' : 'en-IN'
    recognition.interimResults = false
    recognition.onstart = () => setListening(true)
    recognition.onend = () => setListening(false)
    recognition.onerror = () => {
      setListening(false)
      setError('Microphone permission denied or unavailable. Use the text box below.')
    }
    recognition.onresult = (event: any) => {
      const text = event.results[0][0].transcript
      setTranscript(text)
    }
    recognition.start()
  }

  const handleInterpret = async (e?: React.FormEvent) => {
    if (e) e.preventDefault()
    if (!transcript.trim()) return
    setLoading(true)
    setSavedMsg('')
    setError('')
    try {
      const res = await apiFetch<InterpretResponse>('/api/voice/interpret', {
        method: 'POST',
        body: JSON.stringify({ transcript, language: i18n.language }),
      })
      setResult(res)
    } catch {
      setError('Failed to process input')
    } finally {
      setLoading(false)
    }
  }

  const handleConfirm = async () => {
    if (!result?.proposals.length) return
    setLoading(true)
    try {
      const res = await apiFetch<{ saved_count: number }>('/api/voice/confirm', {
        method: 'POST',
        body: JSON.stringify({ proposals: result.proposals }),
      })
      setSavedMsg(`Saved ${res.saved_count} transaction(s) to your business ledger.`)
      setResult(null)
      setTranscript('')
      qc.invalidateQueries({ queryKey: ['dashboard'] })
      qc.invalidateQueries({ queryKey: ['evidence-summary'] })
    } catch {
      setError('Failed to save transactions')
    } finally {
      setLoading(false)
    }
  }

  return (
    <MobileLayout title="Voice Assistant">
      <div className="space-y-4">
        <div className="bg-[#ECFDF5] border border-[#A7F3D0] rounded-3xl p-5 text-center">
          <p className="text-xs font-semibold text-[#15803D] mb-4">{t('voice_prompt')}</p>
          <button
            onClick={startListening}
            className={`w-20 h-20 rounded-full mx-auto flex items-center justify-center text-white shadow-lg transition ${
              listening ? 'bg-[#EA580C] animate-pulse' : 'bg-[#15803D] active:scale-95'
            }`}
            aria-label="Start voice recording"
          >
            {listening ? <MicOff className="w-8 h-8" /> : <Mic className="w-8 h-8" />}
          </button>
          <p className="text-xs font-bold text-[#0F2942] mt-3">
            {listening ? t('voice_listening') : 'Tap Mic or Type Below'}
          </p>
        </div>

        {error && (
          <div className="p-3 rounded-2xl bg-[#FFF7ED] border border-[#FED7AA] text-xs text-[#EA580C] flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {savedMsg && (
          <div className="p-3 rounded-2xl bg-[#ECFDF5] border border-[#A7F3D0] text-xs text-[#15803D] font-semibold flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 shrink-0" />
            <span>{savedMsg}</span>
          </div>
        )}

        <form onSubmit={handleInterpret} className="bg-white rounded-3xl p-4 border border-[#E5E7EB] space-y-3">
          <textarea
            rows={3}
            value={transcript}
            onChange={(e) => setTranscript(e.target.value)}
            placeholder={t('voice_placeholder')}
            className="w-full p-3 rounded-2xl border border-[#D1D5DB] text-sm focus:outline-none focus:border-[#15803D]"
          />
          <button
            type="submit"
            disabled={loading || !transcript.trim()}
            className="w-full py-3 rounded-2xl bg-[#15803D] text-white font-bold text-sm flex items-center justify-center gap-2 disabled:opacity-50"
          >
            <Send className="w-4 h-4" />
            <span>{loading ? 'Processing...' : 'Analyze Input'}</span>
          </button>
        </form>

        {result && (
          <div className="bg-white rounded-3xl p-4 border border-[#A7F3D0] space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold text-[#0F2942]">Assistant Response</span>
              <span className="text-[10px] px-2 py-0.5 rounded-full bg-[#ECFDF5] text-[#15803D] font-semibold">
                {result.provider === 'gemini' ? 'Gemini AI' : 'Local Deterministic'}
              </span>
            </div>
            <p className="text-xs text-[#4A5D73]">{result.reply_text}</p>

            {result.proposals.length > 0 && (
              <div className="space-y-2 pt-2">
                {result.proposals.map((p, idx) => (
                  <div key={idx} className="p-3 rounded-2xl bg-[#FAF8F5] border border-[#E5E7EB] flex items-center justify-between">
                    <div>
                      <div className="text-xs font-bold text-[#0F2942]">
                        {p.tx_type.toUpperCase()} • {p.category}
                      </div>
                      <div className="text-[11px] text-[#4A5D73]">{p.description}</div>
                    </div>
                    <div className="text-sm font-extrabold text-[#15803D]">{formatINR(p.amount)}</div>
                  </div>
                ))}

                <div className="grid grid-cols-2 gap-2 pt-2">
                  <button
                    onClick={() => setResult(null)}
                    className="py-2.5 rounded-xl border border-[#E5E7EB] text-xs font-bold text-[#4A5D73]"
                  >
                    {t('cancel')}
                  </button>
                  <button
                    onClick={handleConfirm}
                    disabled={loading}
                    className="py-2.5 rounded-xl bg-[#15803D] text-xs font-bold text-white"
                  >
                    {t('confirm')}
                  </button>
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </MobileLayout>
  )
}
