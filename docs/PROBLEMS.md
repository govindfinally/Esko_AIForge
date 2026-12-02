# Problems, Risks & Open Decisions Tracker (`PROBLEMS.md`)

> Tracks technical blockers, domain edge cases, missing inputs, and open team decisions. Statuses: `OPEN` · `IN_PROGRESS` · `MITIGATED` · `RESOLVED`.

---

## Active Open Decisions & Action Items

### PROB-001: Official Sample Files Not Yet in `data/samples/`
- **Status:** `RESOLVED`
- **Category:** Assets / Setup
- **Description:** Official sample files hosted on HackerEarth S3.
- **Resolution:** Downloaded both `DancingFish_Granola_Berry_US_Carton.pdf` (6.5 MB) and `DancingFish_Granola_BerryCrunch_US_Content_Sheet.xlsx` (13.9 KB) into `d:\EskoForge\data\samples\` and inspected them fully.

### PROB-007: Hidden / Occluded UK Nutrition Layer Inside Sample PDF
- **Status:** `OPEN` (Mitigated in HLD)
- **Category:** PDF Parsing / False-Alarm Prevention
- **Description:** Raw PDF text extraction reveals a hidden UK `Typical Values per 100g` nutrition block (`Energy 1868kJ/445kcal`) that is NOT visually rendered on the carton proof, alongside CAD guide text (`Back panel`, `Copy free`, etc.).
- **Mitigation:** Filter via PyMuPDF OCG/layer metadata + Multimodal Vision visibility check in Subsystem 1 (`docs/HLD.md`).

### PROB-002: Final Track Selection (Problem 1 vs. Problem 2)
- **Status:** `RESOLVED`
- **Category:** Strategy
- **Description:** Virtual round submission requires submitting to **one** of the two problems.
- **Resolution:** Locked in **Problem 1: Artwork Change Request to Revision Brief** (supercharged with optional `.xlsx` Content Sheet cross-checking for conflict detection).

### PROB-003: HackerEarth Team Size Requirement (3–5 Members)
- **Status:** `OPEN`
- **Category:** Eligibility / Admin
- **Description:** Pages 5 & 8 of `Esko AIForge.pdf` state: *"Only final year students can participate"*, *"Only students of NIT Rourkela can participate"*, and *"Form a team with a minimum of 3 and a maximum of 5 members."*
- **Resolution Plan:** User to verify their team on HackerEarth meets the 3–5 member rule before Dec 3 registration deadline.

---

## Packaging Domain & Technical Risks to Mitigate During Build

### PROB-004: Outlined / Curved Text in Packaging PDFs
- **Status:** `OPEN` (Planned Mitigation)
- **Category:** PDF Parsing / Computer Vision
- **Description:** Designers frequently convert display headlines, logos, or badges to vector outlines ("Create Outlines" in Adobe Illustrator), making them invisible to standard PDF text extractors (`PyMuPDF` text mode).
- **Mitigation:** Combine `PyMuPDF` vector span extraction with high-DPI rendered page/panel images analyzed by a Multimodal Vision model (VLM) so zero visual text or iconography is missed.

### PROB-005: Avoiding Hallucinated Coordinates or False Alarms
- **Status:** `OPEN` (Planned Mitigation)
- **Category:** AI Reliability (15-pt Rubric Criterion)
- **Description:** Raw VLM bounding boxes on dense packaging dielines can drift slightly; ungrounded LLMs can invent non-existent text conflicts.
- **Mitigation:** Snap text locations to deterministic `PyMuPDF` `[x0, y0, x1, y1]` rectangles whenever text exists in the PDF layer, fall back to VLM region detection for pure graphics/empty barcode zones, and require every finding to quote exact extracted strings + allow `Accept / Edit / Reject` by the human reviewer.

### PROB-006: API Key & Model Selection for Backend Prototype
- **Status:** `MITIGATED`
- **Category:** Configuration
- **Description:** Backend agent pipeline requires an LLM/Multimodal API key configured via `.env` (gitignored).
- **Resolution:** User confirmed **Google Gemini API** (`google-genai` SDK) with model configurable via `GEMINI_MODEL` in `.env` (user providing API key before coding starts).
