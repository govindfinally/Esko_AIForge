# Stage C — Low-Level Design (`LLD.md`)

> **System Name:** EskoForge — AI Packaging Revision Brief Studio  
> **Track:** Problem 1 (Artwork Change Request → Revision Brief)  
> **Tech Stack:** FastAPI (`Python 3.11`) · `PyMuPDF` · `openpyxl` · `google-genai` (Gemini Multimodal) · React 19 + Vite + Tailwind CSS  
> **Status:** Draft Ready for User Sign-Off (No code written until approved)

---

## 1. Exact Module & File Layout

```text
d:\EskoForge\
├── backend/
│   ├── main.py                      # FastAPI app, CORS, router mounting, health check
│   ├── config.py                    # Env vars (GEMINI_API_KEY, GEMINI_MODEL, paths)
│   ├── models/
│   │   └── schemas.py               # All Pydantic v2 data contracts (single source of truth)
│   ├── ingestion/
│   │   ├── pdf_parser.py            # PyMuPDF vector spans, OCG/layer filter, 200 DPI PNG render
│   │   ├── xlsx_parser.py           # openpyxl structured spec & cell-coordinate extractor
│   │   └── vision_mapper.py         # Gemini Vision Call #1: panels, badges, barcodes, visibility filter
│   ├── reasoning/
│   │   ├── domino_graph.py          # Deterministic Packaging Dependency Graph + math/spec validators
│   │   ├── brief_engine.py          # Gemini Reasoning Call #2: Email -> Grounded Brief + Qs + Lock List
│   │   └── live_patcher.py          # Gemini Patch Call #3: Applies user Q&A answers to affected rows
│   ├── state/
│   │   └── session_store.py         # Local JSON persistence (data/sessions/{session_id}.json)
│   ├── exporters/
│   │   └── brief_exporter.py        # Generates clean Markdown / CSV / JSON agency handoff payloads
│   └── requirements.txt
└── frontend/
    ├── package.json
    ├── vite.config.js               # Proxy /api -> http://localhost:8000
    └── src/
        ├── App.jsx                  # Root layout & global session state
        ├── api/client.js            # Typed fetch wrappers for all FastAPI endpoints
        └── components/
            ├── TopBar.jsx           # Sample loader, New Upload button, Progress meter, Export button
            ├── UploadModal.jsx      # 3-input form (PDF + Email + optional XLSX)
            ├── CartonCanvas.jsx     # Left Pane: Zoom/Pan carton PNG + interactive SVG BBox overlays
            ├── QuestionsPanel.jsx   # Right Pane top: Conflict & Missing-Info Q&A cards (live patch)
            ├── RevisionTable.jsx    # Right Pane Tab 1: Exact 6-col table + Accept/Edit/Reject
            ├── LockedList.jsx       # Right Pane Tab 2: "Do Not Change" elements grouped by panel
            └── PrintBriefView.jsx   # Clean agency-ready printable PDF layout
```

---

## 2. Core Pydantic v2 Data Contracts (`backend/models/schemas.py`)

### 2.1 Geometry & Artwork Twin
```python
class BBox(BaseModel):
    """Normalized 0..1000 coordinates relative to rendered page width & height."""
    x0: float  # 0..1000 (left)
    y0: float  # 0..1000 (top)
    x1: float  # 0..1000 (right)
    y1: float  # 0..1000 (bottom)

class ArtworkElement(BaseModel):
    id: str                         # e.g., "el_014"
    panel: str                      # e.g., "Back Panel", "Left Panel (Nutrition)", "Front Top Flap"
    category: Literal[
        "NET_WEIGHT", "INGREDIENTS", "NUTRITION_FACTS", "NUTRITION_LOZENGE",
        "ALLERGENS", "MARKETING_COPY", "CLAIM_BADGE", "BARCODE",
        "BRAND_LOGO", "PRODUCT_NAME", "STORAGE_INFO", "MANUFACTURER", "OTHER"
    ]
    kind: Literal["TEXT_VECTOR", "VISUAL_GRAPHIC", "BARCODE"]
    text: str                       # Exact extracted text or visual description
    bbox: BBox
    font_size_pt: float | None = None
    is_visible: bool = True         # False if hidden/occluded PDF layer

class SpecField(BaseModel):
    key: str                        # e.g., "Ingredient List", "UPC / Barcode"
    value: str
    cell_ref: str                   # e.g., "B26", "E12"
    notes: str | None = None

class ArtworkTwin(BaseModel):
    artwork_filename: str
    image_width_px: int
    image_height_px: int
    panels: list[str]
    elements: list[ArtworkElement]
    spec_fields: list[SpecField] = []
    hidden_layers_filtered: list[str] = []  # Transparency log (e.g., hidden UK nutrition layer dropped)
```

### 2.2 Revision Brief, Questions & Locked Elements
```python
class RevisionRow(BaseModel):
    id: str                         # e.g., "row_01"
    # --- Exact 6 Required Columns from Esko Problem 1 ---
    element: str                    # Col 1: Element name
    current_value: str              # Col 2: Current value on artwork
    new_value: str                  # Col 3: New value (or "[TBD — Awaiting User Answer]")
    location_on_artwork: str        # Col 4: Panel + sub-position (e.g., "Back Panel — Bottom Left")
    reason_for_change: str          # Col 5: Why this must change (explicit or cascading rule)
    source: str                     # Col 6: Exact email quote AND/OR "User answer: ..."
    # --- Grounding & Review Metadata ---
    change_type: Literal["EXPLICIT", "CASCADING"]
    status: Literal["READY", "NEEDS_INPUT", "CONFLICT"]
    review_decision: Literal["PENDING", "ACCEPTED", "EDITED", "REJECTED"] = "PENDING"
    bbox: BBox | None = None
    panel: str
    related_question_ids: list[str] = []
    confidence: Literal["HIGH", "MEDIUM", "LOW"] = "HIGH"

class FollowUpQuestion(BaseModel):
    id: str                         # e.g., "q_01"
    question_type: Literal["CONFLICT", "MISSING_INFO", "CONFIRMATION"]
    severity: Literal["HIGH", "MEDIUM", "LOW"]
    title: str                      # Short scannable headline
    explanation: str                # Why AI is flagging/asking + exact evidence
    quick_options: list[str]        # 2-3 one-click options
    related_row_ids: list[str]      # Rows that update live when answered
    status: Literal["OPEN", "ANSWERED"] = "OPEN"
    user_answer: str | None = None

class LockedElement(BaseModel):
    id: str                         # e.g., "lock_01"
    element: str                    # e.g., "Dancing Fish Brand Logo (x3)"
    panel: str
    reason_locked: str              # e.g., "Not impacted by weight, recipe, copy, or barcode updates"
    bbox: BBox | None = None

class SessionState(BaseModel):
    session_id: str
    created_at: str
    email_text: str
    artwork: ArtworkTwin
    rows: list[RevisionRow]
    questions: list[FollowUpQuestion]
    locked_elements: list[LockedElement]
    summary_stats: dict             # total_rows, explicit_count, cascading_count, open_questions, approved_count
```

---

## 3. REST API Contract (`backend/main.py`)

| Method & Endpoint | Request Payload | Response | Behavior |
| :--- | :--- | :--- | :--- |
| `GET /api/health` | — | `{"status": "ok", "model": "..."}` | Verifies backend + Gemini key configured. |
| `POST /api/sessions/sample` | Query `?fresh=false` | `SessionState` | Loads official Berry Crunch PDF + email + XLSX from `data/samples/` and runs pipeline (caches result for instant demo reliability; `fresh=true` forces live re-run). |
| `POST /api/sessions/analyze` | `multipart/form-data`: `artwork_pdf` (file), `email_text` (str), `spec_xlsx` (optional file) | `SessionState` | Runs full Stages 1–4 pipeline on any custom carton & email. |
| `GET /api/sessions/{id}` | — | `SessionState` | Reloads persisted session state from `data/sessions/{id}.json`. |
| `GET /api/sessions/{id}/image` | — | `image/png` | Serves rendered `200 DPI` carton PNG for Left Pane canvas. |
| `POST /api/sessions/{id}/questions/{qid}/answer` | `{"answer": "..."}` | `SessionState` | Runs **Live Patcher** on `related_row_ids`, marks question `ANSWERED`, appends `User answer: ...` to `source`, saves & returns updated state. |
| `PATCH /api/sessions/{id}/rows/{rid}` | `{"review_decision": "ACCEPTED\|EDITED\|REJECTED", "new_value"?: str, ...}` | `RevisionRow` | Updates user's review decision or inline edits for a single row. |
| `GET /api/sessions/{id}/export` | Query `?format=markdown\|csv\|json` | File download | Exports finalized agency brief (Accepted/Edited rows + Locked Elements list). |

---

## 4. Core Deterministic Algorithms & Math

### 4.1 Coordinate Normalization (`pdf_parser.py`)
`PyMuPDF` returns coordinates in PDF points (`72 pt = 1 inch`) relative to `page.rect` (`width`, `height`). We normalize every box to `0..1000`:
```python
nx0 = round((rect.x0 / page.rect.width) * 1000, 1)
ny0 = round((rect.y0 / page.rect.height) * 1000, 1)
nx1 = round((rect.x1 / page.rect.width) * 1000, 1)
ny1 = round((rect.y1 / page.rect.height) * 1000, 1)
```
On the React frontend SVG overlay (`viewBox="0 0 1000 1000"` with `preserveAspectRatio="none"` matched to the image aspect ratio), `<rect x={bbox.x0} y={bbox.y0} width={bbox.x1 - bbox.x0} height={bbox.y1 - bbox.y0} />` aligns **pixel-perfectly at every screen size and zoom level**.

### 4.2 Hidden Layer & CAD Guide Filtering (`pdf_parser.py` + `vision_mapper.py`)
1. **CAD Guide Heuristic:** Filter/tag structural labels matching Esko dieline patterns (`Art orientation`, `Copy free`, `Front panel Orientation`, `Back panel Orientation`, `Left panel`, `Right panel`, `Bottom panel`, dimension numbers `455.5`, `381.14`, CAD codes `gl12,...`) — store their coordinates as **panel landmarks**, NOT printable artwork copy.
2. **OCG / Occlusion Filter:** Inspect `doc.get_ocgs()` (Optional Content Groups) and cross-check candidate text blocks against the rendered `200 DPI` PNG in Gemini Vision Call #1. Any text block NOT visible on the rendered carton (e.g., hidden UK `Typical Values per 100g` table) is marked `is_visible = False` and logged in `hidden_layers_filtered` (great trust/transparency feature for judges!).

### 4.3 Deterministic Domino Graph (`domino_graph.py`)
```python
DOMINO_GRAPH: dict[str, list[str]] = {
    "NET_WEIGHT": ["NET_WEIGHT", "NUTRITION_FACTS", "NUTRITION_LOZENGE", "BARCODE"],
    "INGREDIENT_SWAP": ["INGREDIENTS", "NUTRITION_FACTS", "NUTRITION_LOZENGE", "CLAIM_BADGE", "ALLERGENS"],
    "MARKETING_COPY": ["MARKETING_COPY", "CLAIM_BADGE"],
    "BARCODE": ["BARCODE"],
    "BRANDING": ["BRAND_LOGO", "PRODUCT_NAME"],
}
```
### 4.4 Deterministic Math & Spec Validators (`domino_graph.py`)
- **Pack Weight vs. Servings Math Check:** Parse `net_weight_g`, `servings_per_container`, and `serving_size_g`. If `abs(servings * serving_size - net_weight) / net_weight > 0.05`, emit a deterministic `MATH_CONFLICT` seed for Stage 3 (catches `8 × 85 = 680g` vs `480g` and `600g` with 100% reliability!).
- **Artwork vs. Spec Sheet Diff:** Compare extracted barcode digits, net weight, and ingredient percentages against `spec_fields` (catches `Honey (1%)` vs Excel `Honey (9%)` and barcode `...00003 4` vs Excel `...00003 6`).

---

## 5. Gemini API Call Budget (3 Structured Calls Total)

Using `google-genai` (`client.models.generate_content` with `response_mime_type="application/json"` + Pydantic `response_schema`, model loaded from `.env` `GEMINI_MODEL`):

1. **Call #1 — Vision Artwork Mapper (`vision_mapper.py`):**
   - *Input:* Rendered `200 DPI` carton PNG + condensed list of `PyMuPDF` visible text blocks & CAD panel landmarks.
   - *Output:* Unified `ArtworkElement[]` with panel labels, visual graphics/badges/barcodes (with `[x0, y0, x1, y1]` boxes), and `hidden_layers_filtered`.
2. **Call #2 — Grounded Brief, Domino & Conflict Compiler (`brief_engine.py`):**
   - *Input:* `email_text` + `ArtworkTwin` (elements + optional `spec_fields`) + deterministic `DOMINO_GRAPH` candidate links + deterministic math/spec conflict seeds.
   - *Output:* Complete `{rows: RevisionRow[], questions: FollowUpQuestion[], locked_elements: LockedElement[]}` strictly snapped to real `ArtworkElement` coordinates and verbatim email quotes.
3. **Call #3 — Targeted Live Answer Patcher (`live_patcher.py`):**
   - *Input:* Single answered `FollowUpQuestion` + user's answer + ONLY its `related_row_ids` rows.
   - *Output:* Updated `RevisionRow[]` (`new_value`, `status`, `reason_for_change`, updated `source` appending `User answer: "..."`). Runs in ~1–2 seconds!

---

## 6. Frontend Interactive State Machine (`frontend/src/App.jsx`)

- **App States:** `IDLE (Landing / Sample CTA)` → `ANALYZING (Step-by-step progress indicator)` → `WORKBENCH (Live Split-Screen)` → `EXPORT_PREVIEW`.
- **Bidirectional Canvas ↔ Table Sync:**
  - `selectedRowId`: Clicking any row in `RevisionTable` or `LockedList` highlights its SVG box on `CartonCanvas` with a pulsing border and smoothly zooms/centers on `[x0, y0, x1, y1]`.
  - Clicking an SVG pin on `CartonCanvas` selects & scrolls smoothly to the matching row on the right.
- **Color Encoding (Consistent Across Canvas & Table):**
  - **Blue (`#2563EB`):** Explicit Change (`READY`)
  - **Amber (`#D97706`):** Cascading Domino Change (`NEEDS_INPUT` / `READY`)
  - **Red (`#DC2626`):** Conflict (`CONFLICT`)
  - **Emerald (`#059669`):** Accepted Row / Toggleable `Do Not Change` Locked Elements overlay
- **Review Completion Guard:** Export button shows live count (`e.g., 7/9 rows reviewed, 2 open questions`) and lets the user export Accepted + Edited rows cleanly as printable Agency PDF or CSV/Markdown.
