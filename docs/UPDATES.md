# Project Updates & Milestone Log (`UPDATES.md`)

> Chronological record of all progress, architectural decisions, and state updates in `EskoForge`. Every agent MUST append an entry after completing a milestone.

---

## [2026-12-01 14:40 IST] — Update #001: Hackathon Brief Analysis & Workspace Initialization

- **Agent:** Antigravity (Coordinator)
- **Summary:**
  - Read and analyzed all 10 pages of `Esko AIForge.pdf`.
  - Extracted exact embedded URLs for Esko's official sample files (`DancingFish_Granola_Berry_US_Carton.pdf` and `DancingFish_Granola_BerryCrunch_US_Content_Sheet.xlsx`) and regulatory references (FDA & FSSAI).
  - Verified local dev environment: `Python 3.11.0`, `Node.js v24.14.1`, `npm 11.11.0`, `git 2.56.0.windows.4`.
  - Evaluated **Problem 1 (Artwork Change Request to Revision Brief)** vs. **Problem 2 (Artwork Launch Readiness Checker)** against the 100-point rubric and recommended **Problem 1** as primary (pending sample file inspection and user confirmation).
  - Created full project documentation and agent governance framework:
    - `README.md`
    - `AGENTS.md`
    - `CHECKLIST.md`
    - `docs/HACKATHON_ANALYSIS.md`
    - `UPDATES.md`
    - `PROBLEMS.md`
    - `ai_logs/README.md` & `ai_logs/2026-12-01_session-01_hackathon-analysis.md`
- **Next Action:** User to confirm Problem 1 vs. Problem 2 and allow downloading/adding the two sample files into `data/samples/` so we can inspect the exact Berry Crunch carton and start Phase 1.

---

## [2026-12-01 14:53 IST] — Update #002: Locked Track — Problem 1

- **Decision:** Officially locked **Problem 1: Artwork Change Request to Revision Brief** as our hackathon submission track (incorporating `US_Content_Sheet.xlsx` as bonus spec ground-truth for conflict detection).
- **Files Updated:** `CHECKLIST.md`, `PROBLEMS.md`, `UPDATES.md`.

---

## [2026-12-01 15:00 IST] — Update #003: Architecture-First Governance & `-i` Rule

- **Decision (User Mandate):**
  1. **No coding** until Problem Deep-Dive, System Design, HLD (`docs/HLD.md`), and LLD (`docs/LLD.md`) are discussed and signed off by the user.
  2. **User is the final decision maker** on all architectural and product choices.
  3. **`-i` Prompt Flag:** Any prompt containing `-i` bypasses updating `ai_logs/`, `UPDATES.md`, `PROBLEMS.md`, and `CHECKLIST.md` to prevent log bloat during exploratory brainstorming.
- **Files Updated:** `AGENTS.md`, `CHECKLIST.md`, `UPDATES.md`, `ai_logs/2026-12-01_session-01_hackathon-analysis.md`.

---

## [2026-12-01 15:55 IST] — Update #004: Sample Inspection Complete, Stage A Locked & HLD Drafted

- **Key Findings:** Inspected `DancingFish_Granola_Berry_US_Carton.pdf` and `US_Content_Sheet.xlsx`. Discovered CAD guide overlays, a hidden UK nutrition text layer (occlusion trap), vector barcode (`1 20000 00003 4` vs Excel `...00003 6`), `Honey (1%)` vs Excel `Honey (9%)`, `8 servings × 85` math conflict, `NO ADDED SUGAR` vs Date Syrup conflict, and 3 Vegan claims.
- **User Decisions Locked:** 3 Inputs (PDF + Email + Optional XLSX), Live Split-Screen Workbench UI, Separate FastAPI backend + React/Vite frontend.
- **Files Created / Updated:** `docs/PROBLEM_DEEP_DIVE.md`, `docs/HLD.md`, `CHECKLIST.md`, `PROBLEMS.md`, `UPDATES.md`, `ai_logs/2026-12-01_session-02_sample-inspection-and-hld.md`.
- **Next Action:** Review `docs/HLD.md` with user and get sign-off to proceed to Stage C (`docs/LLD.md`).

---

## [2026-12-02 13:50 IST] — Update #005: HLD Approved & Stage C (LLD) Drafted

- **User Decisions:** Approved `docs/HLD.md` (stage-by-stage flow & tech stack) and confirmed Google Gemini API (`google-genai` SDK).
- **Deliverable Created:** `docs/LLD.md` — full module tree, Pydantic v2 data contracts, 8 FastAPI REST endpoints, normalized `0..1000` PDF-to-SVG coordinate math, hidden-layer/CAD filtering, deterministic Domino Graph & math/spec validators, 3-call Gemini API budget, and React bidirectional canvas-table state machine.
- **Files Updated:** `docs/LLD.md`, `CHECKLIST.md`, `docs/PROBLEMS.md`, `docs/UPDATES.md`, `ai_logs/2026-12-02_session-03_lld-design.md`.
- **Next Action:** Present LLD walkthrough to user for final sign-off before Phase 1 coding begins.

---

## [2026-12-02 19:26 IST] — Update #006: Backend Core Foundation (Config, Settings, Logging & SSE Resilience)

- **Files Created:**
  - `backend/core/settings.py` (Pydantic `BaseSettings` for `.env`, Gemini config, LLM & SSE timeouts/retries)
  - `backend/core/config.py` (canonical workspace/sample/log paths + directory bootstrapper)
  - `backend/core/logger.py` (structured rotating file logs: `logs/app.log`, `logs/error.log`, `logs/ai_calls.log` + console + `session_id` context binding)
  - `backend/core/resilience.py` (`run_with_timeout_and_retry` for internet/429/503 failures + `guarded_sse_stream` with heartbeat pings, idle timeout, and max session timeout)
  - `backend/requirements.txt`, `backend/.env.example`, `.gitignore`
- **Next Action:** Answer user's `google-genai` chat + CV/BERT/ViT/DiT questions and await confirmation to build Phase 1 (`ingestion/` + `schemas.py`).

---

## [2026-12-02 20:27 IST] — Update #007: Complete FastAPI Backend Built & Deterministically Verified

- **Backend Implemented (100% aligned with `docs/LLD.md`):**
  - `backend/models/schemas.py` — Pydantic v2 single-source-of-truth contracts
  - `backend/ingestion/pdf_parser.py` — PyMuPDF vector/OCG/CAD parser + 200 DPI renderer
  - `backend/ingestion/xlsx_parser.py` — openpyxl content sheet parser
  - `backend/ingestion/vision_mapper.py` — Gemini Vision Call #1 (lazy-imported SDK)
  - `backend/reasoning/domino_graph.py` — Deterministic Packaging Domino Graph + math/spec validators
  - `backend/reasoning/brief_engine.py` — Gemini Brief Compiler Call #2 (exact 6-column table + Q&A + Locked Elements)
  - `backend/reasoning/live_patcher.py` — Gemini Live Answer Patcher Call #3 + grounded follow-up chat
  - `backend/state/session_store.py`, `backend/exporters/brief_exporter.py`, `backend/main.py` (REST + resilient SSE streams)
- **Verified on Real Berry Crunch Sample Files:**
  - 33 Esko PDF OCG layers detected, `3590×3004` PNG rendered, 94 text elements + 16 CAD guides extracted.
  - 81 Excel spec fields extracted.
  - Deterministic Domino Graph caught `8 servings × 85` math conflict and `Honey 1% vs XLSX B26 9%` clash.
  - Rotating logs verified (`logs/app.log`, `logs/error.log`, `logs/ai_calls.log`).
- **Next Action:** Drop `GEMINI_API_KEY` into `backend/.env` for live E2E test, and start **Phase 3 (React + Vite Split-Screen Studio UI)** when user gives the go-ahead.

---

## [2026-12-02 22:02 IST] — Update #008: React + Vite Live Split-Screen Workbench Built & Verified

- **Frontend Implemented (`frontend/`):**
  - `src/api/client.js` — Typed REST + SSE stream consumer (`progress`, `heartbeat`, `complete`, `timeout`, `error`)
  - `src/components/TopBar.jsx` — 1-click Berry Crunch Sample loader, Re-run Live, New Brief modal trigger, review progress meter, Ask AI toggle, PDF/MD/CSV export
  - `src/components/UploadModal.jsx` — 3-input upload (PDF + Email + optional XLSX)
  - `src/components/CartonCanvas.jsx` — Zoom/pan carton dieline with `0..1000` SVG bounding-box pins & bidirectional row/lock sync
  - `src/components/QuestionsPanel.jsx` — Conflict & Missing-Info Q&A cards with quick-pick options, custom input, and hidden-layer transparency badge
  - `src/components/RevisionTable.jsx` — Exact 6-column Revision Brief table with inline `Edit`, `Accept`, and `Reject`
  - `src/components/LockedList.jsx` — "Do Not Change" guardrail cards
  - `src/components/ChatDrawer.jsx` & `src/components/PrintBriefView.jsx`
- **Verified:** `npm install` (80 packages, 0 vulnerabilities) + `vite build` passed in `4.22s`.
- **Next Action:** Run backend (`uvicorn main:app --reload`) + frontend (`npm run dev`) and perform live Gemini E2E verification on the Berry Crunch sample!

---

## [2026-12-03 10:45 IST] — Update #009: Live Gemini E2E Verified & Judge-Ready `README.md`

- **Verified Live Gemini Pipeline:** Optimized `vision_mapper.py` (`1400px` JPEG + lean schema) and verified full E2E Berry Crunch run (`7.62s` vision, `10.50s` brief compile -> 8 rows, 5 questions, 8 locked elements, 3 hidden UK layers filtered; `4.43s` live Q&A patch; `4.78s` follow-up chat).
- **Updated `README.md`:** Polished with Mermaid architecture diagram, capabilities, exact 2-terminal setup, pytest instructions, and clean repo map.
- **Updated `CHECKLIST.md`:** Marked live Gemini E2E verification and `README.md` polish complete.
