# NIDHARA — Feature Matrix

| Feature | Required Functionality | Frontend | Backend | Dependencies | Status |
|---|---|---|---|---|---|
| Foundation & Docker | Compose + Standalone Image | Nginx + Vite | FastAPI + Postgres | Docker | In Progress |
| Mobile PWA UI | Mobile-first, bottom nav, i18n | React + Tailwind + PWA | - | vite-plugin-pwa | Planned |
| Auth & Onboarding | Register, Login, Profile, Consent | Auth & Onboarding pages | JWT/Cookie + RBAC | bcrypt, PyJWT | Planned |
| Bookkeeping & Dashboard | CRUD, Cash Flow vs Operating Result | Dashboard, Transactions | Decimal Financial Engine | PostgreSQL | Planned |
| Multilingual Voice AI | EN/TA/HI voice + text fallback | Voice Assistant | Gemini + Deterministic | Web Speech API | Planned |
| Document OCR | Image/PDF/CSV upload & review | Documents & Review | OpenCV + Tesseract/PDF | pytesseract | Planned |
| EvidenceGraph & Income Floor | Corroboration, Replayable Proof | EvidenceGraph Explorer | Graph + Income Engine | PostgreSQL | Planned |
| 4-Agent Architecture | Intake, Evidence, Verification, Case | Agent Activity | Stateful Orchestrator | Gemini / Local | Planned |
| Schemes & Credit Journey | MUDRA, PMEGP, CGTMSE, Journey | Schemes & Journey | Rule Engine | PostgreSQL | Planned |
| Financial Dossier | In-app, PDF, CSV, JSON export | Dossier Viewer | ReportLab / WeasyPrint | reportlab | Planned |
| Admin Portal | Role-protected review & audit | Admin Routes | Admin APIs | RBAC | Planned |
