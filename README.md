# NIDHARA — Agentic MSME Financial Intelligence Platform

**NIDHARA** is a mobile-first React Progressive Web Application (PWA) and FastAPI/PostgreSQL platform that helps Indian MSMEs convert fragmented financial activity into structured, traceable, and reviewable financial evidence through the **TALK → SCAN → ANALYSE → PREPARE** workflow.

## Quick Start (Docker Compose)

```bash
docker compose up --build -d
```

Open **http://localhost:8080** in your browser.

## Standalone Judge Docker Image

```bash
docker build -t nidhara:submission .
docker run --rm -p 8080:8080 -v nidhara_data:/data nidhara:submission
```

## Core Innovations
1. **EvidenceGraph & Independence-Aware Corroboration:** Links documents, UPI/bank records, and transactions into canonical `EconomicEvent`s so corroborated records (e.g., Invoice ₹5,000 + UPI ₹5,000 + Bank ₹5,000) are counted **once**, not triple-counted.
2. **Income Floor Engine:** Calculates conservative evidence-supported business revenue using `Decimal` arithmetic, excluding personal transfers, internal transfers, loan receipts, and capital contributions.
3. **Replayable Proof:** Every financial output includes source record IDs, matching decisions, excluded records, and assumptions.
4. **Four-Agent AI Architecture:** Intake Agent, Evidence Agent, Verification Agent, and Case Agent backed by real database tools and deterministic local fallbacks when `GEMINI_API_KEY` is not set.
5. **Multilingual Voice-First UX:** Supports English, Tamil (`தமிழ்`), and Hindi (`हिन्दी`) with Web Speech API + editable text fallback.

## Tech Stack
- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, Zustand, TanStack Query, i18next, vite-plugin-pwa, Nginx.
- **Backend:** Python 3.11, FastAPI, SQLAlchemy 2.0, PostgreSQL 16, Pytest, ReportLab, OpenCV, Tesseract OCR (`eng+tam+hin`), pypdf.

## Testing
```bash
docker compose exec -T backend python -m pytest -v
```
