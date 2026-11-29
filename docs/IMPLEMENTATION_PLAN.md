# NIDHARA — Implementation Plan & Deployment Requirements

## Phases
- Phase 0: Discovery & Documentation (Current)
- Phase 1: Full-Stack Foundation & Docker Setup
- Phase 2: Mobile PWA UI & Component Library
- Phase 3-4: Auth, Onboarding, Dashboard & Bookkeeping
- Phase 5-6: Multilingual Voice AI & Document OCR
- Phase 7-8: EvidenceGraph, Income Floor Engine & 4-Agent AI
- Phase 9-11: Schemes, Credit Journey, Dossier & Admin Portal
- Phase 12-14: Security, Testing & Docker Verification

## Deployment Requirements
- Default public port: `8080`
- Health endpoints: `GET /api/health`, `GET /api/ready`, `GET /api/version`
- Compose command: `docker compose up --build -d`
- Standalone command: `docker run --rm -p 8080:8080 -v nidhara_data:/data nidhara:submission`
