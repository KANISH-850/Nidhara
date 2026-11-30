import React, { useEffect, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { useQueryClient } from '@tanstack/react-query'
import { Mic, MicOff, Send, CheckCircle2, AlertCircle, Volume2, VolumeX, X, Check, Phone, PhoneOff } from 'lucide-react'
import { Room, RoomEvent, Track } from 'livekit-client'
import { apiFetch, formatINR } from '../services/api'
import { MobileLayout } from '../components/MobileLayout'
import { useMicrophoneController } from '../hooks/useMicrophoneController'

interface PendingActionItem {
  id: string
  action_type: string
  payload: {
    tx_type?: string
    category?: string
    amount: number
    payment_method?: string
    description?: string
  }
  status: string
}

interface TurnResponse {
  session_id: string
  state: string
  reply_text: string
  provider: string
  pending_actions: PendingActionItem[]
}

interface ChatMsg {
  role: 'user' | 'assistant'
  content: string
}

export const VoiceAssistantPage: React.FC = () => {
  const { t, i18n } = useTranslation()
  const qc = useQueryClient()
  const [sessionId, setSessionId] = useState<string | null>(null)
  const [transcript, setTranscript] = useState('')
  const [loading, setLoading] = useState(false)
  const [muted, setMuted] = useState(false)
  const [messages, setMessages] = useState<ChatMsg[]>([])
  const [pendingActions, setPendingActions] = useState<PendingActionItem[]>([])
  const [savedMsg, setSavedMsg] = useState('')
  const [error, setError] = useState('')
  const [mode, setMode] = useState<'ptt' | 'live'>('ptt')
  const [liveStatus, setLiveStatus] = useState<'disconnected' | 'connecting' | 'connected'>('disconnected')
  const [micMuted, setMicMuted] = useState(false)
  const roomRef = useRef<Room | null>(null)
  const mediaRecorderRef = useRef<MediaRecorder | null>(null)

  const {
    userMicEnabled,
    status: micStatus,
    enableMic,
    disableMic,
    pauseForSpeech,
    resumeAfterSpeech,
  } = useMicrophoneController({
    language: i18n.language,
    onTranscript: (text) => setTranscript(text),
    onError: (msg) => setError(msg),
  })

  useEffect(() => {
    apiFetch<{ id: string }>('/api/voice/sessions', {
      method: 'POST',
      body: JSON.stringify({ preferred_language: i18n.language }),
    })
      .then((s) => setSessionId(s.id))
      .catch(() => setError('Could not initialize voice session.'))
  }, [i18n.language])

  const speakText = async (text: string) => {
    if (muted || !text) return
    try {
      const tts = await apiFetch<{ provider: string; audio_base64?: string; text: string; language: string }>(
        '/api/voice/synthesize',
        { method: 'POST', body: JSON.stringify({ text, language: i18n.language }) }
      )
      if (tts.provider === 'sarvam' && tts.audio_base64) {
        const audio = new Audio(`data:audio/wav;base64,${tts.audio_base64}`)
        audio.play().catch(() => { })
      } else if (tts.provider === 'browser' && 'speechSynthesis' in window) {
        window.speechSynthesis.cancel()
        const utter = new SpeechSynthesisUtterance(text)
        utter.lang = i18n.language === 'ta' ? 'ta-IN' : i18n.language === 'hi' ? 'hi-IN' : 'en-IN'
        window.speechSynthesis.speak(utter)
      }
    } catch {
      // Text-only fallback
    }
  }

  const startListening = async () => {
    const SpeechRecognition =
      (window as unknown as { SpeechRecognition?: any; webkitSpeechRecognition?: any }).SpeechRecognition ||
      (window as unknown as { webkitSpeechRecognition?: any }).webkitSpeechRecognition

    if (SpeechRecognition) {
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
        setTranscript(event.results[0][0].transcript)
      }
      recognition.start()
      return
    }

    // Fallback to MediaRecorder -> /api/voice/transcribe
    if (navigator.mediaDevices?.getUserMedia) {
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
        const recorder = new MediaRecorder(stream)
        const chunks: BlobPart[] = []
        recorder.ondataavailable = (e) => chunks.push(e.data)
        recorder.onstop = async () => {
          stream.getTracks().forEach((tr) => tr.stop())
          const blob = new Blob(chunks, { type: 'audio/webm' })
          const form = new FormData()
          form.append('file', blob, 'recording.webm')
          form.append('language', i18n.language)
          try {
            const stt = await apiFetch<{ transcript: string }>('/api/voice/transcribe', { method: 'POST', body: form })
            setTranscript(stt.transcript)
          } catch {
            setError('Server STT not configured. Please type your transaction below.')
          }
        }
        mediaRecorderRef.current = recorder
        recorder.start()
        setListening(true)
      } catch {
        setError('Microphone permission denied. Please type below.')
      }
    } else {
      setError('Speech recognition unavailable. Please type your transaction below.')
    }
  }

  const stopListening = () => {
    if (mediaRecorderRef.current && mediaRecorderRef.current.state === 'recording') {
      mediaRecorderRef.current.stop()
      setListening(false)
    }
  }

  const handleSendTurn = async (e?: React.FormEvent) => {
    if (e) e.preventDefault()
    if (!transcript.trim() || !sessionId) return
    const userText = transcript.trim()
    setTranscript('')
    setLoading(true)
    setSavedMsg('')
    setError('')
    setMessages((prev) => [...prev, { role: 'user', content: userText }])

    try {
      const res = await apiFetch<TurnResponse>('/api/voice/turn', {
        method: 'POST',
        body: JSON.stringify({ session_id: sessionId, transcript: userText, language: i18n.language }),
      })
      setMessages((prev) => [...prev, { role: 'assistant', content: res.reply_text }])
      if (res.pending_actions.length > 0) {
        setPendingActions((prev) => [...prev, ...res.pending_actions])
      }
      speakText(res.reply_text)
    } catch {
      setError('Failed to process voice turn')
    } finally {
      setLoading(false)
    }
  }

  const handleConfirmAction = async (id: string) => {
    await apiFetch(`/api/voice/actions/${id}/confirm`, { method: 'POST', body: JSON.stringify({}) })
    setPendingActions((prev) => prev.filter((a) => a.id !== id))
    setSavedMsg('Transaction confirmed and saved to your ledger.')
    qc.invalidateQueries({ queryKey: ['dashboard'] })
    qc.invalidateQueries({ queryKey: ['evidence-summary'] })
  }

  const handleCancelAction = async (id: string) => {
    await apiFetch(`/api/voice/actions/${id}/cancel`, { method: 'POST' })
    setPendingActions((prev) => prev.filter((a) => a.id !== id))
  }

  const connectLiveRoom = async () => {
    if (!sessionId) return
    setLiveStatus('connecting')
    setError('')
    try {
      const tok = await apiFetch<{ livekit_url: string; token: string }>(`/api/voice/realtime/token?session_id=${sessionId}`, {
        method: 'POST',
      })
      const room = new Room()
      room.on(RoomEvent.TrackSubscribed, (track) => {
        if (track.kind === Track.Kind.Audio) {
          const el = track.attach()
          el.muted = muted
          document.body.appendChild(el)
        }
      })
      room.on(RoomEvent.Disconnected, () => setLiveStatus('disconnected'))
      await room.connect(tok.livekit_url, tok.token)
      await room.localParticipant.setMicrophoneEnabled(true)
      roomRef.current = room
      setLiveStatus('connected')
    } catch (err: any) {
      setLiveStatus('disconnected')
      setError(err?.message || 'LiveKit unavailable. Using Push-to-Talk mode.')
    }
  }

  const disconnectLiveRoom = async () => {
    if (roomRef.current) {
      await roomRef.current.disconnect()
      roomRef.current = null
    }
    setLiveStatus('disconnected')
  }

  const toggleLiveMic = async () => {
    if (!roomRef.current) return
    const next = !micMuted
    await roomRef.current.localParticipant.setMicrophoneEnabled(!next)
    setMicMuted(next)
  }

  return (
    <MobileLayout title="Voice Assistant 2.0">
      <div className="space-y-4">
        {/* Mode Toggle */}
        <div className="grid grid-cols-2 gap-2 bg-white p-1.5 rounded-2xl border border-[#E5E7EB]">
          <button
            onClick={() => setMode('ptt')}
            className={`py-2 rounded-xl text-xs font-bold transition ${
              mode === 'ptt' ? 'bg-[#15803D] text-white' : 'text-[#4A5D73]'
            }`}
          >
            Push-to-Talk
          </button>
          <button
            onClick={() => setMode('live')}
            className={`py-2 rounded-xl text-xs font-bold transition ${
              mode === 'live' ? 'bg-[#15803D] text-white' : 'text-[#4A5D73]'
            }`}
          >
            Live Conversation
          </button>
        </div>

        {mode === 'live' ? (
          <div className="bg-[#ECFDF5] border border-[#A7F3D0] rounded-3xl p-5 text-center space-y-3">
            <div className="text-xs font-bold text-[#15803D]">
              Status: {liveStatus.toUpperCase()}
            </div>
            <div className="flex justify-center gap-3">
              {liveStatus !== 'connected' ? (
                <button
                  onClick={connectLiveRoom}
                  disabled={liveStatus === 'connecting'}
                  className="px-5 py-3 rounded-2xl bg-[#15803D] text-white text-xs font-bold flex items-center gap-2"
                >
                  <Phone className="w-4 h-4" />
                  <span>{liveStatus === 'connecting' ? 'Connecting...' : 'Start Live Call'}</span>
                </button>
              ) : (
                <>
                  <button
                    onClick={toggleLiveMic}
                    className={`px-4 py-3 rounded-2xl text-xs font-bold flex items-center gap-1.5 ${
                      micMuted ? 'bg-[#FFF7ED] text-[#EA580C]' : 'bg-white text-[#0F2942]'
                    }`}
                  >
                    {micMuted ? <MicOff className="w-4 h-4" /> : <Mic className="w-4 h-4" />}
                    <span>{micMuted ? 'Unmute' : 'Mute'}</span>
                  </button>
                  <button
                    onClick={disconnectLiveRoom}
                    className="px-4 py-3 rounded-2xl bg-red-600 text-white text-xs font-bold flex items-center gap-1.5"
                  >
                    <PhoneOff className="w-4 h-4" />
                    <span>End Call</span>
                  </button>
                </>
              )}
            </div>
          </div>
        ) : (
          <div className="bg-[#ECFDF5] border border-[#A7F3D0] rounded-3xl p-5 text-center relative">
          <button
            onClick={() => setMuted(!muted)}
            className="absolute top-4 right-4 p-2 rounded-full bg-white text-[#15803D]"
            aria-label={muted ? 'Unmute' : 'Mute'}
          >
            {muted ? <VolumeX className="w-4 h-4" /> : <Volume2 className="w-4 h-4" />}
          </button>

          <p className="text-xs font-semibold text-[#15803D] mb-4">{t('voice_prompt')}</p>
          <button
            onClick={listening ? stopListening : startListening}
            className={`w-20 h-20 rounded-full mx-auto flex items-center justify-center text-white shadow-lg transition ${listening ? 'bg-[#EA580C] animate-pulse' : 'bg-[#15803D] active:scale-95'
              }`}
            aria-label="Toggle voice recording"
          >
            {listening ? <MicOff className="w-8 h-8" /> : <Mic className="w-8 h-8" />}
          </button>
          <p className="text-xs font-bold text-[#0F2942] mt-3">
            {listening ? t('voice_listening') : 'Tap Mic or Type Below'}
          </p>
        </div>
        )}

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

        {messages.length > 0 && (
          <div className="bg-white rounded-3xl p-4 border border-[#E5E7EB] space-y-2.5 max-h-56 overflow-y-auto">
            {messages.map((m, idx) => (
              <div
                key={idx}
                className={`p-2.5 rounded-2xl text-xs ${m.role === 'user' ? 'bg-[#ECFDF5] text-[#0F2942] ml-6' : 'bg-[#FAF8F5] text-[#4A5D73] mr-6'
                  }`}
              >
                {m.content}
              </div>
            ))}
          </div>
        )}

        {pendingActions.length > 0 && (
          <div className="bg-white rounded-3xl p-4 border border-[#A7F3D0] space-y-2.5">
            <h3 className="text-xs font-bold text-[#0F2942]">Pending Confirmation</h3>
            {pendingActions.map((pa) => (
              <div key={pa.id} className="p-3 rounded-2xl bg-[#FAF8F5] border border-[#E5E7EB] flex items-center justify-between gap-2">
                <div>
                  <div className="text-xs font-bold text-[#0F2942]">
                    {pa.action_type === 'propose_income_transaction' ? 'INCOME' : 'EXPENSE'} • {pa.payload.category}
                  </div>
                  <div className="text-[11px] text-[#4A5D73]">{pa.payload.description}</div>
                </div>
                <div className="flex items-center gap-2 shrink-0">
                  <span className="text-sm font-extrabold text-[#15803D]">{formatINR(pa.payload.amount)}</span>
                  <button
                    onClick={() => handleConfirmAction(pa.id)}
                    className="p-1.5 rounded-xl bg-[#15803D] text-white"
                    aria-label="Confirm"
                  >
                    <Check className="w-4 h-4" />
                  </button>
                  <button
                    onClick={() => handleCancelAction(pa.id)}
                    className="p-1.5 rounded-xl bg-red-50 text-red-600"
                    aria-label="Cancel"
                  >
                    <X className="w-4 h-4" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}

        <form onSubmit={handleSendTurn} className="bg-white rounded-3xl p-4 border border-[#E5E7EB] space-y-3">
          <textarea
            rows={2}
            value={transcript}
            onChange={(e) => setTranscript(e.target.value)}
            placeholder={t('voice_placeholder')}
            className="w-full p-3 rounded-2xl border border-[#D1D5DB] text-sm focus:outline-none focus:border-[#15803D]"
          />
          <button
            type="submit"
            disabled={loading || !transcript.trim() || !sessionId}
            className="w-full py-3 rounded-2xl bg-[#15803D] text-white font-bold text-sm flex items-center justify-center gap-2 disabled:opacity-50"
          >
            <Send className="w-4 h-4" />
            <span>{loading ? 'Processing...' : 'Send to Voice Agent'}</span>
          </button>
        </form>
      </div>
    </MobileLayout>
  )
}
