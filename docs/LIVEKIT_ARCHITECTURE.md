# NIDHARA 2.2 — LiveKit Real-Time Voice Architecture

## 1. Overview
NIDHARA 2.2 supports two voice interaction modes:
1. **Push-to-Talk (Default, Always Available):** Browser `MediaRecorder` / Web Speech API → `/api/voice/transcribe` (Sarvam `saarika:v2.5`) → `/api/voice/turn` (Gemini `gemini-3-flash-preview` + 16 allowlisted tools) → `PendingAction` confirmation → `/api/voice/synthesize` (Sarvam `bulbul:v3`, `priya`).
2. **Live Conversation (Optional LiveKit Mode):** Enabled when `LIVEKIT_ENABLED=true` and `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET` are configured.

## 2. Security & Room Isolation
- `POST /api/voice/realtime/token` issues a short-lived (15-minute) HS256 JWT scoped to `nidhara-<business_id>-<session_id>`.
- Cross-business session IDs are rejected with `403 Forbidden`.
- `LIVEKIT_API_SECRET` is never exposed to the frontend.
- When LiveKit is not configured, `/api/voice/realtime/token` returns `503` and the UI gracefully keeps Push-to-Talk active.
