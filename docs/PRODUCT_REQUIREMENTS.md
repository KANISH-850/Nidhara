# NIDHARA — Product Requirements Document

## 1. Product Overview
- **Product Name:** NIDHARA
- **Positioning:** Agentic AI-powered MSME Financial Evidence, Credit Readiness and Government Scheme Enablement Platform.
- **Mission:** Help Indian MSMEs convert fragmented and informal financial activity into structured, traceable, and reviewable financial evidence.
- **Core Workflow:** `TALK → SCAN → ANALYSE → PREPARE`
  - **TALK:** Multilingual voice & text interaction (English, Tamil, Hindi) for onboarding and transaction recording.
  - **SCAN:** Document intelligence & OCR for receipts, invoices, bank statements, UPI exports, and bills.
  - **ANALYSE:** EvidenceGraph & Income Floor Engine for independence-aware corroboration, duplicate detection, and conservative revenue calculation.
  - **PREPARE:** Credit readiness assessment, government scheme matching, and downloadable financial dossiers.

## 2. Target Users
Kirana stores, grocery shops, mobile shops, textile businesses, street vendors, tailoring businesses, micro-manufacturers, small retailers, service businesses, and informal/semi-formal entrepreneurs.

## 3. Non-Negotiable Rules
1. Every visible feature must have functional implementation backed by real APIs and persistent PostgreSQL storage.
2. Every financial calculation must use actual stored data with Decimal/integer paise precision.
3. AI must never automatically approve loans, certify income, or guarantee eligibility.
4. Application must remain usable when external AI (Gemini) is unavailable via deterministic local fallbacks.
5. No secrets in frontend code, GitHub, or Docker image layers.
6. Demo data must be explicitly labeled as synthetic demonstration data.

## 4. Reference Materials Discrepancy Note
`Tech4Bharat - Team Secants (1).pdf` was not found in the workspace (`e:\VS_CODE\Scaler`), so visual identity, workflow, and architecture are derived directly from the detailed specifications in the project prompt (warm cream/off-white backgrounds, deep navy typography, Nidhara green brand accents, mint/pale green card surfaces, orange action accents, mobile-first 360–430px layout, bottom navigation, and 4-agent architecture).
