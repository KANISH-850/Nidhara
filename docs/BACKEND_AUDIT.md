# NIDHARA 2.0 — Backend Audit

## 1. Existing Implemented Modules (Verified)
- **Authentication & RBAC (`backend/app/api/auth.py`, `core/security.py`):** `bcrypt` password hashing, HTTP-only JWT cookies, `MSME_OWNER` / `ADMIN` / `REVIEWER` roles.
- **Business Onboarding & Consent (`backend/app/api/business.py`):** Business profile, masked Udyam ID, `ConsentRecord` for `document_collection`, `ai_processing`, `external_ai`.
- **Bookkeeping & Financial Summary (`backend/app/api/transactions.py`, `services/financial_service.py`):** `Decimal` arithmetic, idempotency keys, Cash Flow vs Operating Result, non-revenue special transfer exclusion.
- **Document Intelligence & OCR (`backend/app/api/documents.py`, `services/ocr_service.py`):** OpenCV + Tesseract (`eng+tam+hin`), `pypdf`, CSV parser, SHA-256 duplicate detection.
- **EvidenceGraph & Income Floor (`backend/app/api/evidence.py`, `services/evidence_engine.py`):** Independence-aware corroboration, `EconomicEvent` deduplication, replayable proof.
- **4-Agent Orchestrator, Schemes, Dossier, Admin, Demo (`agents.py`, `schemes.py`, `dossier.py`, `admin.py`, `demo.py`):** All functional and backed by PostgreSQL.

## 2. Gaps Addressed in NIDHARA 2.0
1. **Voice Sessions & State Machine:** Previous `/api/voice/interpret` was stateless. 2.0 adds persistent `VoiceSession`, `ConversationMessage`, `PendingAction`, and `ToolExecutionEvent` tables with full state transitions (`IDLE` → `LISTENING` → `TRANSCRIBING` → `UNDERSTANDING` → `CONFIRMATION_REQUIRED` → `EXECUTING_TOOL` → `SPEAKING`).
2. **Provider-Independent STT & TTS:** Adds `STTProvider` (Sarvam Saaras, Faster-Whisper lazy CPU/INT8, HuggingFace Inference, plus browser fallback) and `TTSProvider` (Sarvam Bulbul, browser SpeechSynthesis fallback) with `/api/voice/capabilities`.
3. **Allowlisted Gemini Tool Calling:** Adds 16 explicit allowlisted tools (read-only tools execute directly; financial writes create `PendingAction` proposals requiring explicit confirmation).
4. **MediaRecorder Audio Upload:** Upgrades `VoiceAssistantPage.tsx` with real `MediaRecorder` audio capture, `/api/voice/transcribe`, `/api/voice/turn`, `/api/voice/synthesize`, and interactive pending action cards.
