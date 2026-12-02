# Session 03 — Low-Level Design (LLD) Specification

- **Timestamp:** 2026-12-02 13:23 – 13:52 IST
- **Agent:** Antigravity
- **Phase:** Stage C — Low-Level Design (`docs/LLD.md`)

---

## 1. Objectives

1. Confirm HLD approval (Domino Graph, Stage 3 Conflict/Gap Detector, and stage-by-stage tech stack).
2. Draft complete `docs/LLD.md` covering file layout, Pydantic schemas, FastAPI routes, coordinate math, deterministic checks, Gemini structured call budget, and frontend state machine.
3. Maintain strict Design-Before-Code gate (zero application code written).

---

## 2. Key Design Decisions Documented in `docs/LLD.md`

- **Single Source of Truth Schemas:** `ArtworkTwin`, `RevisionRow` (exact 6 required columns + review metadata), `FollowUpQuestion`, `LockedElement`, and `SessionState`.
- **Pixel-Perfect Coordinate Mapping:** Normalize `PyMuPDF` PDF points to `0..1000` relative to `page.rect`, mapped 1-to-1 to React SVG `viewBox="0 0 1000 1000"`.
- **Lean 3-Call Gemini Budget:**
  1. Vision Artwork Mapper (maps panels, vector badges/barcodes, filters hidden PDF layers).
  2. Grounded Brief + Domino + Conflict/Question Compiler.
  3. Targeted Live Answer Patcher (~1–2s updates on only affected rows).
- **Workspace Reorganization Observed:** User moved `AGENTS.md`, `PROBLEMS.md`, `UPDATES.md`, and `Esko AIForge.pdf` into `d:\EskoForge\docs\`. All updates targeted those paths cleanly.

---

## 3. Files Created / Modified

- `d:\EskoForge\docs\LLD.md` (created)
- `d:\EskoForge\CHECKLIST.md` (updated)
- `d:\EskoForge\docs\PROBLEMS.md` (updated)
- `d:\EskoForge\docs\UPDATES.md` (updated)
- `d:\EskoForge\ai_logs\2026-12-02_session-03_lld-design.md` (created)

---

## 4. Handoff / Next Step

Await user review & explicit sign-off on `docs/LLD.md` (plus `GEMINI_API_KEY` setup) before starting Phase 1 implementation (`backend/`).
