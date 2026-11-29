# NIDHARA 2.0 — Multilingual Agentic Voice Architecture

## 1. End-to-End Voice Flow
`Browser MediaRecorder / Web Speech` → `POST /api/voice/transcribe` (STT Adapter) → `POST /api/voice/turn` (Conversation Engine + Gemini/Deterministic Tool Router) → `PendingAction` (if financial write) → `POST /api/voice/actions/{id}/confirm` → `POST /api/voice/synthesize` (TTS Adapter).

## 2. Speech-to-Text (STT) Adapters
- `sarvam`: Sarvam Saaras API (`SARVAM_API_KEY`)
- `faster_whisper`: Lazy-loaded local `Systran/faster-whisper-small` (`WHISPER_DEVICE=cpu`, `WHISPER_COMPUTE_TYPE=int8`)
- `huggingface`: Hugging Face Inference API (`HF_TOKEN`)
- `none`: Reports unavailable server STT; frontend uses browser Web Speech API or text fallback.

## 3. Text-to-Speech (TTS) Adapters
- `sarvam`: Sarvam Bulbul API (`SARVAM_API_KEY`)
- `browser`: Browser `window.speechSynthesis` fallback
- `none`: Text-only response.

## 4. Security & Privacy
- Raw audio is processed in-memory/temp file and **never** persisted to PostgreSQL.
- Transcribed speech is treated as untrusted user input.
- Financial writes are never executed by the LLM directly; they always create a `PendingAction` bound to the authenticated `VoiceSession`.
