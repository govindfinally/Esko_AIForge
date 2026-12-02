# Session 01 — Esko AIForge PDF Analysis & Workspace Architecture

- **Timestamp:** 2026-12-01 14:20 – 14:42 IST
- **Agent:** Antigravity (Lead Coordinator)
- **Phase:** Phase 0 — Hackathon Analysis, Feasibility & Governance Docs

---

## 1. Objectives

1. Read and analyze `Esko AIForge.pdf` thoroughly.
2. Determine what needs to be done, which problem statement(s) we can build, and which one gives us the strongest competitive edge.
3. Establish a disciplined multi-agent workspace with `README.md`, `AGENTS.md`, `CHECKLIST.md`, `UPDATES.md`, `PROBLEMS.md`, `docs/HACKATHON_ANALYSIS.md`, and `ai_logs/`.

---

## 2. Key Findings from `Esko AIForge.pdf`

- **Timeline:** Prototype submission closes **Dec 3, 2026, 11:59 PM IST**; Virtual results Dec 4; Campus presentations (10 min demo + 5 min Q&A at NIT Rourkela) Dec 7.
- **Prizes:** ₹1,00,000 (1st), ₹50,000 (2nd) + Esko India paid internship consideration.
- **Two Problem Tracks (Submit to ONE):**
  - **Problem 1:** *Artwork Change Request to Revision Brief* — Convert an informal product-team email + current Berry Crunch 480g carton PDF into a precise, interactive 6-column design agency revision brief (`Element | Current value on artwork | New value | Location on artwork | Reason for change | Source`), uncovering unmentioned cascading changes, resolving conflicts, asking follow-up questions for missing info, listing "Do Not Change" elements, and supporting row-level `Accept / Edit / Reject`.
  - **Problem 2:** *Is this Packaging Artwork Ready to Launch?* — Compare finished packaging artwork against regulatory/company rules (FDA/FSSAI/brand rulebook) and product spec sheet, categorizing into *Looks Correct*, *Definite Problem*, and *Needs Human Review* with evidence.
- **Embedded Sample Asset URLs Recovered via Binary Regex Scan:**
  - Artwork PDF: `https://uc.hackerearth.com/he-public-ap-south-1/DancingFish_Granola_Berry_US_Carton%201%20%281%29f953358.pdf`
  - Spec XLSX: `https://uc.hackerearth.com/he-public-ap-south-1/DancingFish_Granola_BerryCrunch_US_Content_Sheet%20%285%2962174e6.xlsx`
- **Rubric (100 pts):** Technical Execution (20), Problem Understanding (15), Innovation (15), Meaningful AI Usage (15), Trust/Evidence/Reliability (15), UX (10), Demo Quality `<2 min` (10).
- **Environment Verified:** Windows PowerShell, `Python 3.11.0`, `Node.js v24.14.1`, `npm 11.11.0`, `git 2.56.0.windows.4`.

---

## 3. Strategic Recommendation

- **Both Problem 1 and Problem 2 are 100% buildable** with our stack.
- **Recommended Pick: Problem 1**, supercharged with optional `.xlsx` Content Sheet cross-checking:
  - The exact evaluation email and Berry Crunch carton are already provided in the brief.
  - Huge differentiation opportunity by catching **cascading packaging changes** (`480g -> 600g` affecting US oz dual declaration, Nutrition Facts servings/container, and GTIN; `honey -> date syrup` affecting Nutrition sugars, honey marketing claims/imagery, vegan status, and ingredient weight order).
  - Maps 1-to-1 to an intuitive split-screen visual dieline studio with zero ambiguity on required output columns.

---

## 4. Files Created

- `d:\EskoForge\README.md`
- `d:\EskoForge\AGENTS.md`
- `d:\EskoForge\CHECKLIST.md`
- `d:\EskoForge\UPDATES.md`
- `d:\EskoForge\PROBLEMS.md`
- `d:\EskoForge\docs\HACKATHON_ANALYSIS.md`
- `d:\EskoForge\ai_logs\README.md`
- `d:\EskoForge\ai_logs\2026-12-01_session-01_hackathon-analysis.md`

---

## 5. Handoff for Next Session / Step

1. Download or copy the two sample files (`DancingFish_Granola_Berry_US_Carton.pdf` and `DancingFish_Granola_BerryCrunch_US_Content_Sheet.xlsx`) into `d:\EskoForge\data\samples\`.
2. Inspect both sample files thoroughly (`PyMuPDF` + `openpyxl` + visual inspection).
3. Confirm Problem 1 vs. Problem 2 and LLM API key (`GEMINI_API_KEY` / OpenAI / etc.) with the user, then start Phase 1 implementation.

---

## 6. Addendum (15:00 IST) — Locked Track & Governance Rules

- **Locked Track:** Problem 1 (*Artwork Change Request to Revision Brief*).
- **User Governance Rules Recorded in `AGENTS.md`:**
  1. Strictly **Design-First**: Complete Problem Study -> System Design -> HLD -> LLD before writing any application code.
  2. **User = Final Decision Maker**.
  3. **`-i` Flag**: Prompts with `-i` will not trigger doc/log updates (`ai_logs/`, `UPDATES.md`, etc.).
