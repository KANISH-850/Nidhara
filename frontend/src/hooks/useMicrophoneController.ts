import { useCallback, useEffect, useRef, useState } from 'react'

export type MicStatus = 'off' | 'listening' | 'paused_speaking' | 'error'

interface UseMicrophoneControllerOptions {
  language: string
  onTranscript: (text: string, isFinal: boolean) => void
  onError?: (msg: string) => void
}

export function useMicrophoneController({
  language,
  onTranscript,
  onError,
}: UseMicrophoneControllerOptions) {
  const [userMicEnabled, setUserMicEnabled] = useState(false)
  const [status, setStatus] = useState<MicStatus>('off')
  const userMicEnabledRef = useRef(false)
  const isSpeakingRef = useRef(false)
  const recognitionRef = useRef<any>(null)
  const restartTimerRef = useRef<number | null>(null)
  const permissionDeniedRef = useRef(false)
  const lastFinalIndexRef = useRef(-1)

  const clearRestartTimer = () => {
    if (restartTimerRef.current !== null) {
      window.clearTimeout(restartTimerRef.current)
      restartTimerRef.current = null
    }
  }

  const startRecognitionInstance = useCallback(() => {
    const SpeechRecognition =
      (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition
    if (!SpeechRecognition) {
      onError?.('Browser Speech Recognition is unavailable. Please type below.')
      setStatus('error')
      return
    }
    if (recognitionRef.current) {
      try {
        recognitionRef.current.onend = null
        recognitionRef.current.stop()
      } catch {
        // ignore
      }
      recognitionRef.current = null
    }

    const rec = new SpeechRecognition()
    rec.continuous = true
    rec.interimResults = true
    rec.lang = language === 'ta' ? 'ta-IN' : language === 'hi' ? 'hi-IN' : 'en-IN'
    lastFinalIndexRef.current = -1

    rec.onstart = () => {
      setStatus('listening')
    }

    rec.onresult = (event: any) => {
      let finalChunk = ''
      let interimChunk = ''
      for (let i = Math.max(event.resultIndex, lastFinalIndexRef.current + 1); i < event.results.length; i++) {
        const res = event.results[i]
        if (res.isFinal) {
          finalChunk += res[0].transcript + ' '
          lastFinalIndexRef.current = i
        } else {
          interimChunk += res[0].transcript
        }
      }
      if (finalChunk.trim()) {
        onTranscript(finalChunk.trim(), true)
      } else if (interimChunk.trim()) {
        onTranscript(interimChunk.trim(), false)
      }
    }

    rec.onerror = (event: any) => {
      if (event?.error === 'not-allowed' || event?.error === 'service-not-allowed') {
        permissionDeniedRef.current = true
        userMicEnabledRef.current = false
        setUserMicEnabled(false)
        setStatus('error')
        onError?.('Microphone permission denied. Please allow mic access or type below.')
      }
    }

    rec.onend = () => {
      recognitionRef.current = null
      if (userMicEnabledRef.current && !isSpeakingRef.current && !permissionDeniedRef.current) {
        clearRestartTimer()
        restartTimerRef.current = window.setTimeout(() => {
          if (userMicEnabledRef.current && !isSpeakingRef.current) {
            startRecognitionInstance()
          }
        }, 250)
      } else if (!userMicEnabledRef.current) {
        setStatus('off')
      }
    }

    recognitionRef.current = rec
    try {
      rec.start()
    } catch {
      // ignore if already started
    }
  }, [language, onError, onTranscript])

  const enableMic = useCallback(() => {
    permissionDeniedRef.current = false
    userMicEnabledRef.current = true
    setUserMicEnabled(true)
    if (!isSpeakingRef.current) {
      startRecognitionInstance()
    }
  }, [startRecognitionInstance])

  const disableMic = useCallback(() => {
    userMicEnabledRef.current = false
    setUserMicEnabled(false)
    clearRestartTimer()
    if (recognitionRef.current) {
      try {
        recognitionRef.current.onend = null
        recognitionRef.current.stop()
      } catch {
        // ignore
      }
      recognitionRef.current = null
    }
    setStatus('off')
  }, [])

  const pauseForSpeech = useCallback(() => {
    isSpeakingRef.current = true
    clearRestartTimer()
    if (recognitionRef.current) {
      try {
        recognitionRef.current.onend = null
        recognitionRef.current.stop()
      } catch {
        // ignore
      }
      recognitionRef.current = null
    }
    if (userMicEnabledRef.current) {
      setStatus('paused_speaking')
    }
  }, [])

  const resumeAfterSpeech = useCallback(() => {
    isSpeakingRef.current = false
    if (userMicEnabledRef.current && !permissionDeniedRef.current) {
      startRecognitionInstance()
    }
  }, [startRecognitionInstance])

  // Reinitialize recognition cleanly when global language changes while mic is enabled
  useEffect(() => {
    if (userMicEnabledRef.current && !isSpeakingRef.current) {
      startRecognitionInstance()
    }
  }, [language, startRecognitionInstance])

  useEffect(() => {
    return () => {
      disableMic()
    }
  }, [disableMic])

  return {
    userMicEnabled,
    status,
    enableMic,
    disableMic,
    pauseForSpeech,
    resumeAfterSpeech,
  }
}
