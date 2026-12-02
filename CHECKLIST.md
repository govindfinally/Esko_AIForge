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
- [-] **Stage C — Low-Level Design (LLD):** Drafted `docs/LLD.md` (Pydantic schemas, FastAPI routes, coordinate math, Domino Graph, 3-call Gemini budget, UI state machine) — awaiting user sign-off.
- [ ] **Explicit User Sign-Off to Start Coding.**

---

## Phase 1: Core Artwork & Document Intelligence Engine (Day 1 Evening)
- [ ] Set up `backend/` Python virtual environment (`fastapi`, `uvicorn`, `pymupdf`, `openpyxl`, `pydantic`, `google-genai` / LLM SDK).
- [ ] Build **PDF Carton Parser**:
  - [ ] Extract vector text blocks, `[x0, y0, x1, y1]` bounding boxes, font names, font sizes, and colors.
  - [ ] Render full dieline PNG + per-region high-DPI crops for visual evidence.
  - [ ] Run Multimodal Vision pass to map dieline panels (Front PDP, Back, Nutrition, Ingredients, Barcode, Flaps) and outlined/curved graphics.
- [ ] Build **Spec Sheet Parser** (`openpyxl`) for `US_Content_Sheet.xlsx`.
- [ ] Verify parser output on the real Berry Crunch carton & save golden ground-truth fixture for fast dev iteration.

---

## Phase 2: Agentic Reasoning & Domain Rules Pipeline (Day 2 Morning — Dec 2)
*(Tailored to chosen track; below reflects Problem 1 primary + shared verification logic)*
- [ ] **Stage 1 — Request Extractor:** Parse informal email into structured change intents with exact character-level source quotes.
- [ ] **Stage 2 — Pack Locator & Cascading Dependency Engine:**
  - [ ] Map explicit edits to exact artwork elements & bounding boxes.
  - [ ] Detect unmentioned cascading changes (e.g., `480g -> 600g` -> US oz equivalent, Nutrition Facts servings/container, GTIN barcode impact; `honey -> date syrup` -> Nutrition sugars, front/back honey claims/icons, ingredient order).
- [ ] **Stage 3 — Conflict & Missing-Info Detector:**
  - [ ] Surface artwork-vs-email and artwork-vs-spec conflicts.
  - [ ] Generate clear, actionable follow-up questions for missing info (with smart suggested options + custom input).
- [ ] **Stage 4 — Revision Brief & Guardrail Compiler:**
  - [ ] Output exact required 6-column table: `Element | Current value on artwork | New value | Location on artwork | Reason for change | Source`.
  - [ ] Output explicit **"Elements Designer Must NOT Change"** list with locations.
  - [ ] Support dynamic re-computation when user answers follow-up questions or resolves conflicts.

---

## Phase 3: Interactive Studio Frontend & UX Polish (Day 2 Afternoon/Night — Dec 2)
- [ ] Scaffold modern web UI (`frontend/` — React + Vite + Tailwind) with clean packaging-studio aesthetic.
- [ ] Add **1-Click "Load Esko Sample (Berry Crunch)"** preset + custom PDF/email upload support.
- [ ] Build **Interactive Artwork Dieline Canvas**:
  - [ ] Zoom/pan carton viewer with color-coded bounding box overlays.
  - [ ] Bidirectional sync: clicking a brief row zooms/pulses the box on the artwork; clicking a box highlights the row.
- [ ] Build **Conflict Resolution & Follow-up Q&A Cards** (shows *why* AI is asking + live updates the brief).
- [ ] Build **Interactive Revision Brief Table**:
  - [ ] Exact 6 required columns + confidence/type badge (`Explicit` vs `Cascading`).
  - [ ] Per-row `Accept` / `Edit` / `Reject` controls + progress bar (`X of Y changes reviewed`).
  - [ ] Dedicated tab/panel for **Do Not Change (Locked Elements)**.
- [ ] Build **Agency Handoff Export** (Clean printable PDF brief with cropped visual callouts + CSV/Markdown download).

---

## Phase 4: End-to-End QA, Edge Cases & Anti-Hallucination Audit (Day 3 Morning — Dec 3)
- [ ] Audit every row generated on the Berry Crunch sample for 100% factual accuracy and crisp bounding boxes.
- [ ] Test a second synthetic email / artwork scenario to prove generality (not hardcoded!).
- [ ] Verify graceful error handling & uncertainty flags (zero false alarms).

---

## Phase 5: Final Submission Package (Day 3 Afternoon — Submit Before Dec 3, 11:59 PM IST)
- [ ] Write `docs/ARCHITECTURE.md` (short problem/approach explanation + Mermaid/visual flow diagram + AI models & tech stack summary).
- [ ] Polish root `README.md` with 2-command local setup instructions for judges.
- [ ] Script & record **< 2 minute demo video** (`docs/DEMO_SCRIPT.md` — target `1:45` duration, crisp voiceover/captions, real Berry Crunch files).
- [ ] Clean git history, verify `.gitignore` (no leaked API keys!), push to GitHub / package source zip.
- [ ] Submit on HackerEarth well before **11:59 PM IST on Dec 3, 2026**!
