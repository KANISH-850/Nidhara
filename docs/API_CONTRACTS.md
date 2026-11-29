# NIDHARA 2.0 — Voice & Agentic API Contracts

- `GET /api/voice/capabilities` — Returns available STT/TTS/LLM/LiveKit capabilities without exposing secrets.
- `POST /api/voice/sessions` — Creates a persistent `VoiceSession` for the authenticated user & business.
- `GET /api/voice/sessions/{id}` — Retrieves session state, recent messages, and pending actions.
- `POST /api/voice/transcribe` — Accepts audio upload (`multipart/form-data`), validates size/format, returns `{ transcript, language, provider }`.
- `POST /api/voice/turn` — Processes user text/transcript in a session, executes allowlisted read tools or creates `PendingAction` proposals, returns `{ state, reply_text, pending_actions, tool_events }`.
- `POST /api/voice/synthesize` — Synthesizes spoken audio (base64 WAV/MP3) via configured TTS provider or returns `{ provider: "browser", text }`.
- `POST /api/voice/actions/{id}/confirm` — Validates & commits a `PendingAction` (with optional user edits) to PostgreSQL.
- `POST /api/voice/actions/{id}/cancel` — Cancels a `PendingAction`.
- `POST /api/voice/realtime/token` — Returns LiveKit room token when `LIVEKIT_URL`/`LIVEKIT_API_KEY`/`LIVEKIT_API_SECRET` are configured, or `503` when disabled.
