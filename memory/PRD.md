# AI Career Agent — PRD

## Original Problem Statement
Build a working end-to-end prototype of "AI Career Agent" — an autonomous AI career assistant for college fresh graduates and early-career professionals. Upload resume → AI extracts structured candidate profile → discover jobs across platforms → explainable matching (0–100) → filter by threshold → automated application workflow via connector abstraction → track applications → export to Excel/CSV → analytics + career intelligence. Must be a real, functional product (no mockups) with a premium dark-mode SaaS UI, scalable architecture, connector abstraction (JobPlatformConnector + MockConnector), background workers, and platform safety (never bypass CAPTCHA/MFA).

## Architecture (as implemented)
Stack adapted to platform: **React + FastAPI + MongoDB** (spec's Next.js/PostgreSQL/pgvector/Redis/MinIO/Docker mapped to available stack, preserving all abstractions).
- Backend package `career/`: config, database (indexes), security (JWT + bcrypt + brute-force), models (Pydantic CandidateProfile/AutomationSettings), storage (Emergent object storage), ai/ (LLMProvider via Emergent Universal Key GPT-5.4, local EmbeddingProvider, ResumeAgent/CoverLetterAgent), resume_engine (pdf/docx text extraction + validation), matching (multi-signal engine, configurable weights in DB), connectors/ (base interface, demo_data, 5 demo connectors + MockConnector, registry), workflow (async discovery + application queue with pause/resume/stop, retries, audit log), export (xlsx/csv), routers (auth, profile, jobs, applications/automation/analytics/export).
- Frontend: AuthContext (JWT bearer), AppShell sidebar, pages: Landing, Login/Signup, Onboarding (upload+processing+review), Profile, Dashboard (live metrics + workflow panels), Jobs (filters + match dialog), Applications (live tracker + retry + export), Automation (queue + connectors + audit), Settings, Analytics (recharts), Career Intelligence.

## User Personas
- Fresh graduate / early-career engineer wanting to automate job discovery, matching and applications with minimal manual effort.

## Core Requirements (static)
- Real auth, resume upload, AI extraction, editable profile, job discovery, explainable matching with threshold filter, async application workflow, application tracking with states, Excel/CSV export, analytics, connector abstraction, platform safety (ACTION_REQUIRED for challenges), duplicate protection, user controls (pause/resume/stop/threshold/limits/excluded companies).

## Implemented (2026-06)
- ✅ JWT email/password auth (bcrypt, refresh token, email-keyed brute-force lockout), OAuth-ready.
- ✅ Resume upload (PDF/DOCX, 10MB, validation) + object storage + AI structured extraction (GPT-5.4) with deterministic fallback.
- ✅ Editable candidate profile (single source of truth) + preferences + automation settings (validated).
- ✅ Multi-signal matching engine (skill/semantic/experience/role/coverage/education/location/seniority), configurable weights in DB, 0–100 + breakdown + explanation.
- ✅ Job discovery across 5 demo connectors (LinkedIn/Naukri/Indeed/Greenhouse/Lever) + MockConnector; normalized Job schema; dedup key; capability variance.
- ✅ Async background workflows (discovery + application queue) with live progress, pause/resume/stop, retries with backoff, ACTION_REQUIRED handling, audit log.
- ✅ Application states machine, duplicate protection (candidate+platform+external_job_id), tracker with filters/retry/manual status.
- ✅ Excel (openpyxl) + CSV export with all required columns.
- ✅ Dashboard, Analytics (charts), Career Intelligence.
- ✅ Premium dark SaaS UI, real-time via polling, toasts, skeletons, empty/loading states, responsive.

## Verified
Testing agent: backend 43/45 (fixed the 2 → settings validation 422, brute-force 429 verified); frontend 100% of acceptance flows, no blocking bugs.

## Backlog (P1/P2)
- P1: Google OAuth login (architected, not wired), tailored-resume generation, SSE/WebSocket instead of polling.
- P1: persist workflow control state in Mongo (currently in-memory; single-worker ok).
- P2: pagination for large lists, real public job feed connector, interview agent / mock interview, salary analyzer, learning recommendations, Alembic-equivalent migration docs.

## Next Tasks
- Wire Emergent Google Auth as second login option.
- Add tailored-resume AI generation toggle end-to-end.
- Move real-time updates to SSE.
