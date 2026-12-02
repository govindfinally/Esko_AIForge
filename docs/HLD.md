# Stage B — High-Level Design (`HLD.md`)

> **System Name:** EskoForge — AI Packaging Revision Brief Studio  
> **Track:** Problem 1 (Artwork Change Request → Revision Brief)  
> **Status:** Draft Ready for User Review & Sign-Off

---

## 1. System Architecture Overview

```mermaid
flowchart LR
    subgraph Inputs["1. User Inputs (3 Channels)"]
        PDF["Artwork PDF<br/>(Carton Dieline)"]
        EMAIL["Product Team Email<br/>(Plain Text)"]
        XLSX["Optional Spec Sheet<br/>(.xlsx Content Sheet)"]
    end

    subgraph Ingestion["2. Hybrid Ingestion & Grounding Engine (FastAPI)"]
        PYMU["Deterministic PDF Parser<br/>(PyMuPDF: Layers/OCG, Spans,<br/>Exact BBoxes, High-DPI PNG)"]
        XPARSE["Spec Sheet Parser<br/>(openpyxl: Cell Map & Values)"]
        VLM["Multimodal Vision Mapper<br/>(Gemini Vision: Panels, Logos,<br/>Barcodes, Occlusion Filter)"]
        PMAP["Unified Artwork Twin<br/>(JSON: Elements + Panels + BBoxes)"]
        PDF --> PYMU --> PMAP
        PYMU --> VLM --> PMAP
        XLSX --> XPARSE --> PMAP
    end

    subgraph Reasoning["3. Packaging Reasoning & Dependency Engine"]
        EXT["Stage 1: Email Intent Extractor<br/>(Atomic Changes + Source Quotes)"]
        DEP["Stage 2: Dependency Graph & Locator<br/>(Explicit + Cascading Domino Impacts)"]
        CONF["Stage 3: Conflict & Gap Detector<br/>(Artwork vs Email vs Spec + Follow-Up Qs)"]
        COMP["Stage 4: Brief Compiler & Lock Guard<br/>(6-Col Brief + Do-Not-Change Manifest)"]
        EMAIL --> EXT --> DEP --> CONF --> COMP
        PMAP --> DEP
        PMAP --> CONF
        PMAP --> COMP
    end

    subgraph Studio["4. Live Split-Screen Workbench (React + Vite)"]
        CANVAS["Left Pane: Interactive Carton Canvas<br/>(Zoom/Pan + Color-Coded BBox Pins)"]
        WORK["Right Pane: Live Revision Brief<br/>(6-Col Table + Inline Q&A + Accept/Edit/Reject<br/>+ Do-Not-Change Tab + Agency Export)"]
        CANVAS <-->|"Bidirectional Highlight & Zoom"| WORK
    end

    COMP --> Studio
    WORK -->|"User Answers Qs / Resolves Conflicts"| COMP
```

---

## 2. Core Subsystems & Responsibilities

### Subsystem 1 — Hybrid Artwork Ingestion Engine (`backend/ingestion/`)
**Why Hybrid (Deterministic + Vision)?** Pure OCR/VLM misses exact coordinates and hallucinates text; pure PDF text extraction misses vector barcodes/logos and reads hidden layers.
1. **PDF Vector & Layer Extractor (`PyMuPDF`):**
   - Inspects PDF Optional Content Groups (layers) and separates CAD/dieline guides from artwork layers.
   - Extracts visible text spans with exact `[x0, y0, x1, y1]` coordinates (normalized to `0..1000` relative to page width/height so frontend canvas overlays scale perfectly at any zoom!), font name, font size, and color.
   - Renders a crisp full-carton PNG (`200 DPI`) + optional high-DPI panel crops.
2. **Multimodal Vision Mapper (Gemini Vision):**
   - Sees the rendered carton image + extracted CAD labels to map **Panel Regions** (`Front PDP`, `Back Panel`, `Left Panel`, `Right Panel`, `Top Flaps`, `Bottom Flaps`).
   - Detects non-text visual elements (`UPC Barcode`, `CERTIFIED VEGAN`, `USDA ORGANIC`, `NO ADDED SUGAR`, `OVEN BAKED`, `GMO FREE`, `RECYCLABLE`, logos, bowl imagery) with approximate bounding boxes.
   - Cross-checks extracted text against what is *visually rendered* to drop hidden/occluded layers (eliminates the hidden UK Nutrition table trap!).
3. **Optional Spec Sheet Parser (`openpyxl`):**
   - Extracts structured fields + exact Excel cell coordinates (`B26`, `E12`, `B34`, etc.) for cross-verification.

### Subsystem 2 — 4-Stage Packaging Reasoning Engine (`backend/reasoning/`)
Every stage outputs strict **Pydantic JSON** (zero free-form ungrounded prose):
1. **Email Intent Extractor:** Splits informal email into atomic requested changes, preserving the exact verbatim quote (`source_quote`) for each.
2. **Pack Locator & Cascading Dependency Engine:**
   - Grounds each explicit change to specific `ArtworkElement` IDs + bounding boxes.
   - Runs a **Packaging Domain Dependency Graph** (general-purpose rules, NOT hardcoded to Berry Crunch!):
     - `Net Weight Change` → check `Servings per container`, `Serving size`, `Dual metric/imperial units`, `GTIN/Barcode`.
     - `Ingredient Substitution/Removal` → check `Ingredients list`, `Percentage/weight order`, `Allergens`, `Nutrition Facts` (calories/fat/sugars/added sugars), `Front/Back nutrition lozenges`, `Dietary/Health/Origin Claims & Badges` (e.g., *No Added Sugar*, *Organic*, *Vegan*).
     - `Marketing Copy Change` → check `All panels for duplicate taglines` + `Character/line-wrap fit`.
     - `Barcode Change` → check `FPO quiet-zone reservation` + `Spec sheet UPC match`.
3. **Conflict & Gap Detector:**
   - Surfaces **Conflicts** (e.g., `8 servings × 85` math error; `Date Syrup` vs. `NO ADDED SUGAR`; Artwork `Honey 1%` vs. Excel `Honey 9%`).
   - Generates targeted **Follow-Up Questions** with quick-pick options + custom text input whenever information is missing (never silently guesses!).
4. **Brief Compiler & Re-Computation Engine:**
   - Builds the exact **6-column Revision Brief** (`Element | Current value on artwork | New value | Location on artwork | Reason for change | Source`) with change type (`EXPLICIT` vs. `CASCADING`) and status (`READY`, `NEEDS_INPUT`, `CONFLICT`).
   - Builds the explicit **"Do Not Change" (Locked Elements)** manifest from all unaffected artwork elements.
   - **Live Re-computation:** When the user answers a question or resolves a conflict in the UI, only the affected rows update cleanly (updating `New value`, `Status -> READY`, and appending `User answer: "..."` to `Source`).

### Subsystem 3 — Session & State Layer (`backend/state/`)
- Lightweight **in-memory + JSON file persistence** (`data/sessions/{session_id}.json`) — zero database migration overhead, instant reload, survives server restarts during the live demo.
- Stores: `ArtworkTwin`, `RevisionBrief`, `Questions/Conflicts`, `Row Review Decisions (pending / accepted / edited / rejected)`, and `Audit Trail`.

### Subsystem 4 — Live Split-Screen Workbench (`frontend/`)
- **Top Bar:** Project/Session header, **1-Click "Load Berry Crunch Sample"** button (for effortless judge demos), Upload New Brief modal, Review Progress meter (`X / Y Approved`), and **Export Agency Brief** button (`HTML/Print PDF` + `CSV/Markdown`).
- **Left Pane (Interactive Carton Dieline Viewer):**
  - Zoom/pan canvas rendering the high-res carton PNG with SVG bounding-box overlays.
  - Color-coded pins: **Blue** (`Explicit Change`), **Amber** (`Cascading / Inferred`), **Red** (`Conflict / Needs Input`), **Green Toggle** (`Locked / Do Not Change`).
  - Clicking a table row smoothly centers/highlights the exact box; clicking a box scrolls to the row.
- **Right Pane (Guided Action Workbench):**
  - **Banner / Drawer for Conflicts & Follow-Up Questions:** Collapsible action cards where answering a question updates the brief rows live in place.
  - **Tab 1 — Revision Brief (6 Columns):** Exact required columns + inline edit + `Accept` / `Edit` / `Reject` buttons per row.
  - **Tab 2 — Do Not Change (Locked Elements):** Grouped by panel so designers have an unambiguous freeze list.

---

## 3. Key Architectural Decisions & Trade-Offs (For User Sign-Off)

| # | Decision Point | Chosen Approach | Why (Trade-Off) |
| :-: | :--- | :--- | :--- |
| **1** | **Backend Framework** | **FastAPI** (Python 3.11) | Native Pydantic structured outputs, async LLM calls, zero ORM boilerplate. |
| **2** | **Frontend Framework** | **React + Vite + Tailwind CSS** | Clean SVG bounding-box overlay over zoomable carton image + crisp interactive table. |
| **3** | **AI Model Strategy** | **Gemini 2.5 Flash / Pro (Multimodal + Structured JSON)** | Single unified API for both Vision (carton inspection) and Reasoning (dependency graph + Q&A), fast latency, strict JSON schema support. *(Pluggable provider interface in case we swap models.)* |
| **4** | **Persistence** | **Local JSON Session Store** | Zero DB setup time, inspectable state files for debugging, fast hackathon iteration. |
| **5** | **Re-computation on User Answer** | **Targeted Row Patch (Deterministic + Fast LLM Update)** | Instant UI responsiveness (1–2s) instead of re-running the entire PDF pipeline on every answer. |
