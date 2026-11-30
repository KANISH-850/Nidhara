# NIDHARA — Agentic MSME Financial Intelligence Platform

> **Build for Bharat Round 2 Submission** | **TALK → SCAN → ANALYSE → PREPARE**

NIDHARA is a mobile-first React Progressive Web Application (PWA) and FastAPI/PostgreSQL platform that helps Indian MSMEs (kirana stores, textile shops, tailors, street vendors, micro-manufacturers) convert fragmented financial activity into structured, traceable, and reviewable financial evidence.

---

## Quick Start — For Judges

Prerequisites: Docker Desktop or Docker Engine with Docker Compose.

Clone the repository:

`git clone https://github.com/KANISH-850/Nidhara.git`

Navigate to the project:

`cd Nidhara`

Start the complete application:

`docker compose up --build`

Once the services are running, open:

**http://localhost:8080**

Click **Try Judge Demo Mode** to explore NIDHARA.

No API keys or .env file are required for the default demonstration. Cloud-powered AI and real-time voice features require optional provider credentials.

### Judge Demonstration Mode
1. Open **http://localhost:8080**.
2. Click **"Try Judge Demo Mode"** on the Welcome screen.
3. Explore the pre-loaded synthetic MSME (**Sri Murugan Textiles**) with:
   - **EvidenceGraph & Income Floor Engine:** Invoice ₹5,000 + UPI ₹5,000 + Bank ₹5,000 = **₹5,000** (deduplicated, not ₹15,000) + Cash sale ₹2,000 = **₹7,000 Income Floor**, excluding ₹3,000 personal transfer and keeping ₹1,000 expense separate.
   - **Multilingual Voice Assistant:** English, Tamil (`தமிழ்`), and Hindi (`हिन्दी`) with `PendingAction` confirmation.
   - **Document OCR, Government Schemes (PM MUDRA, PMEGP, CGTMSE, JanSamarth), Credit Readiness Journey, and PDF/CSV Dossier Export.**

---

## Features Available Without API Keys
- Full React PWA mobile-first UI (English, Tamil, Hindi)
- Authentication, Business Onboarding & Consent Management
- Financial Bookkeeping (`Decimal` precision, Cash Flow vs Operating Result)
- Local Document OCR (Tesseract `eng+tam+hin` + OpenCV + `pypdf` + CSV)
- EvidenceGraph & Income Floor Engine (Independence-Aware Corroboration & Replayable Proof)
- Deterministic Multilingual Voice-Text Parser + Browser Web Speech API
- Government Scheme Matching, Credit Journey & PDF/CSV Financial Dossier

## Optional Cloud AI & Real-Time Voice Providers
Copy `.env.example` to `.env` to enable optional cloud providers:
- `GEMINI_API_KEY` (`gemini-3-flash-preview`) — Conversational AI & structured extraction
- `SARVAM_API_KEY` (`saarika:v2.5` STT, `bulbul:v3` TTS) — Indian-language speech
- `LIVEKIT_ENABLED=true`, `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET` — Real-time WebRTC voice (`docker compose --profile realtime up --build -d`)

---

## Architecture & Tech Stack
- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, Zustand, TanStack Query, i18next, `vite-plugin-pwa`, `livekit-client`, Nginx.
- **Backend:** Python 3.11, FastAPI, SQLAlchemy 2.0, PostgreSQL 16, Pytest, ReportLab, OpenCV, Tesseract OCR, `pypdf`.
- **Standalone Judge Image:**
  ```bash
  docker build -t nidhara:submission .
  docker run --rm -p 8080:8080 -v nidhara_data:/data nidhara:submission
  ```

## Automated Testing
```bash
docker compose exec -T backend python -m pytest -v
```
