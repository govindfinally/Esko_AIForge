# Session 02 — Sample File Inspection, Stage A Lock & HLD Draft

- **Timestamp:** 2026-12-01 15:07 – 15:56 IST
- **Agent:** Antigravity
- **Phase:** Stage A (Problem Deep-Dive) → Stage B (High-Level Design)

---

## 1. Objectives

1. Download and inspect Esko's official sample carton PDF and Excel spec sheet.
2. Align with the user on Problem 1 scope, UX model, and backend/frontend split.
3. Produce `docs/PROBLEM_DEEP_DIVE.md` and `docs/HLD.md` without writing any application code.

---

## 2. Confirmed User Decisions

- **Inputs:** 3 channels — Required: Artwork PDF + Email; Optional: Excel Content Sheet (`.xlsx`).
- **UX Pattern:** Live Split-Screen Workbench (left interactive carton canvas + right live Revision Brief table with inline Conflict/Q&A resolution).
- **Stack:** Separate **FastAPI** backend + **React/Vite/Tailwind** frontend + Multimodal LLM (Gemini).

---

## 3. Files Created / Modified

- `d:\EskoForge\data\samples\DancingFish_Granola_Berry_US_Carton.pdf` (downloaded)
- `d:\EskoForge\data\samples\DancingFish_Granola_BerryCrunch_US_Content_Sheet.xlsx` (downloaded)
- `d:\EskoForge\docs\PROBLEM_DEEP_DIVE.md` (created)
- `d:\EskoForge\docs\HLD.md` (created)
- `d:\EskoForge\CHECKLIST.md`, `d:\EskoForge\PROBLEMS.md`, `d:\EskoForge\UPDATES.md` (updated)

---

## 4. Handoff / Next Step

Present `docs/HLD.md` to the user for review & sign-off. Once approved, design **Stage C: Low-Level Design (`docs/LLD.md`)** covering exact Pydantic schemas, API routes, coordinate normalization, prompt contracts, and UI state machine.
