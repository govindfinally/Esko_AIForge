# Esko AIForge — Master Execution Checklist

> **Deadline:** Dec 3, 2026, 11:59 PM IST  
> Legend: `[x]` Done · `[-]` In Progress · `[ ]` Pending

---

## Phase 0: Admin, Problem Deep-Dive & Architecture Design (Before Any Coding)
- [x] Read and analyze official `Esko AIForge.pdf` (10 pages, rubric, timeline, sample links).
- [x] Extract exact HackerEarth URLs for sample Artwork PDF, Spec XLSX, FDA, and FSSAI docs.
- [x] Initialize multi-agent workspace docs (`README.md`, `AGENTS.md`, `CHECKLIST.md`, `UPDATES.md`, `PROBLEMS.md`, `docs/HACKATHON_ANALYSIS.md`, `ai_logs/`).
- [x] **Lock Problem Choice:** Locked **Problem 1 — Artwork Change Request to Revision Brief** (with bonus `.xlsx` spec cross-verification).
- [x] **Governance Rules Set:** Design-first gate (no coding until user sign-off), user is final decision-maker, `-i` flag skips doc/log updates.
- [ ] **Team Check (User):** Confirm team registration on HackerEarth has **3–5 NIT Rourkela final-year members** before registration closes Dec 3.
- [x] **Sample Files Acquisition & Domain Study:** Downloaded & inspected `DancingFish_Granola_Berry_US_Carton.pdf` and `US_Content_Sheet.xlsx` in `data/samples/`.
- [x] **Stage A — Problem & Domain Deep-Dive:** Mapped explicit changes, cascading rules, PDF layer/vision traps, conflicts, and locked elements (`docs/PROBLEM_DEEP_DIVE.md`).
- [x] **Stage B — High-Level Design (HLD):** Approved by user (`docs/HLD.md` — FastAPI + React/Vite + PyMuPDF + openpyxl + Gemini Multimodal).
- [x] **Stage C — Low-Level Design (LLD):** Approved by user (`docs/LLD.md`).
- [x] **Explicit User Sign-Off to Start Coding:** Approved for Backend (2026-12-02).

---

## Phase 1 & 2: Backend Ingestion, Reasoning Engine & FastAPI API
- [x] Set up Python `.venv` & install `backend/requirements.txt` (`fastapi`, `uvicorn`, `PyMuPDF`, `openpyxl`, `Pillow`, `google-genai`, `pydantic-settings`).
- [x] Build core infra: `settings.py`, `config.py`, rotating `logger.py` (`app.log`, `error.log`, `ai_calls.log`), and timeout/SSE `resilience.py`.
- [x] Build Pydantic v2 data contracts (`backend/models/schemas.py`).
- [x] Build **PDF Carton Parser** (`backend/ingestion/pdf_parser.py`) — verified on Berry Crunch: 33 Esko OCG layers, 3590×3004 PNG, 94 text blocks, 16 CAD landmarks.
- [x] Build **Spec Sheet Parser** (`backend/ingestion/xlsx_parser.py`) — verified: 81 spec fields extracted.
- [x] Build **Vision Mapper** (`backend/ingestion/vision_mapper.py`) — Gemini Call #1.
- [x] Build **Domino Graph & Deterministic Validators** (`backend/reasoning/domino_graph.py`) — verified: caught `8 × 85` math conflict & `Honey 1% vs 9%` Excel clash.
- [x] Build **Brief Compiler** (`backend/reasoning/brief_engine.py`) + **Live Patcher & Chat** (`backend/reasoning/live_patcher.py`) + **Session Store** + **Exporters** + **FastAPI `main.py`** (REST + SSE).
- [x] **Live Gemini E2E Verification:** Verified `gemini_vision_mapper` (`7.62s`), `gemini_brief_compiler` (`10.50s`), `gemini_live_patch` (`4.43s`), and `gemini_followup_chat` (`4.78s`) against live Gemini API on Berry Crunch sample.

---

## Phase 3: Interactive Studio Frontend & UX Polish (Day 2 Afternoon/Night — Dec 2)
- [x] Scaffold modern web UI (`frontend/` — React 19 + Vite 6 + Tailwind v4) with clean packaging-studio aesthetic (`vite build` verified).
- [x] Add **1-Click "Load Berry Crunch Sample"** preset + custom 3-input PDF/Email/XLSX upload modal + resilient SSE progress stream.
- [x] Build **Interactive Artwork Dieline Canvas** (`CartonCanvas.jsx`):
  - [x] Zoom/pan carton viewer with color-coded SVG bounding box overlays (`0..1000` normalized).
  - [x] Bidirectional sync: clicking a brief row zooms/focuses the box on the artwork; clicking a box selects the row.
- [x] Build **Conflict Resolution & Follow-up Q&A Cards** (`QuestionsPanel.jsx`) + Grounded Follow-Up AI Chat (`ChatDrawer.jsx`).
- [x] Build **Interactive Revision Brief Table** (`RevisionTable.jsx`) & **Do Not Change Tab** (`LockedList.jsx`):
  - [x] Exact 6 required columns + `EXPLICIT` / `CASCADING` / `CONFLICT` / `NEEDS_INPUT` badges.
  - [x] Per-row `Accept` / `Edit` / `Reject` controls + progress counter (`X/Y reviewed`).
  - [x] Dedicated tab & canvas toggle for **Do Not Change (Locked Elements)**.
- [x] Build **Agency Handoff Export** (`PrintBriefView.jsx` printable PDF + Markdown/CSV/JSON download).

---

## Phase 4: End-to-End QA, Edge Cases & Anti-Hallucination Audit (Day 3 Morning — Dec 3)
- [ ] Audit every row generated on the Berry Crunch sample for 100% factual accuracy and crisp bounding boxes.
- [ ] Test a second synthetic email / artwork scenario to prove generality (not hardcoded!).
- [ ] Verify graceful error handling & uncertainty flags (zero false alarms).

---

## Phase 5: Final Submission Package (Day 3 Afternoon — Submit Before Dec 3, 11:59 PM IST)
- [ ] Write `docs/ARCHITECTURE.md` (short problem/approach explanation + Mermaid/visual flow diagram + AI models & tech stack summary).
- [x] Polish root `README.md` with 2-command local setup instructions for judges.
- [ ] Script & record **< 2 minute demo video** (`docs/DEMO_SCRIPT.md` — target `1:45` duration, crisp voiceover/captions, real Berry Crunch files).
- [ ] Clean git history, verify `.gitignore` (no leaked API keys!), push to GitHub / package source zip.
- [ ] Submit on HackerEarth well before **11:59 PM IST on Dec 3, 2026**!
