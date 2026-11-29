# NIDHARA — System Architecture

## 1. High-Level Architecture
- **Frontend:** React 18 + TypeScript + Vite + Tailwind CSS + Zustand + TanStack Query + React Router + i18next + vite-plugin-pwa. Served by Nginx on port 8080 (proxying `/api/*` to FastAPI).
- **Backend:** Python 3.11 + FastAPI + Pydantic v2 + SQLAlchemy 2.0 + Alembic + PostgreSQL 16 (via psycopg).
- **Agentic AI:** 4-Agent stateful orchestration (Intake Agent, Evidence Agent, Verification Agent, Case Agent) with Gemini API adapter and deterministic local fallback.
- **Document Intelligence:** Local CPU-compatible OCR (Tesseract/pytesseract + OpenCV preprocessing + pypdf + CSV parser).
- **Financial Intelligence:** EvidenceGraph (PostgreSQL nodes/edges), Independence-Aware Corroboration, Cost-Side Cash Reconstruction, Replayable Proof, and Income Floor Engine using `Decimal` arithmetic.

## 2. Deployment Modes
1. **Docker Compose (`compose.yaml`):** `frontend` (Nginx), `backend` (FastAPI), `db` (PostgreSQL 16) with persistent volumes and health checks.
2. **Standalone Judge Image (`Dockerfile`):** Single self-contained image bundling Nginx, FastAPI, PostgreSQL 16, and local OCR, exposing port 8080 with `/data` persistent volume.
