# Esko AIForge — Deep Analysis, Track Selection & Attack Plan

## 1. Hackathon Snapshot & Constraints

- **Organizer:** Esko Graphics (a Veralto company — global leader in packaging design, pre-press, quality & regulatory software).
- **Eligibility & Team Rule:** 3–5 members, Final-Year students of NIT Rourkela. *(Verify team formation on HackerEarth right away — several registered teams on pages 8–10 currently show 1–2 members and must reach 3–5 before registration closes Dec 3!)*
- **Submission Deadline:** **Dec 3, 2026, 11:59 PM IST** (~57 hours remaining from Dec 1 afternoon).
- **Virtual Round Rule:** Submit a working prototype +<2 min demo video + repo + brief architecture writeup to **ONE** of the two problems.
- **Campus Round (If Shortlisted):** Dec 7, 2026 — 10 min live demo/presentation + 5 min Q&A.

---

## 2. Understanding What Esko Actually Cares About (Rubric Breakdown)

| Criterion | Weight | How We Score Maximum Points |
| :--- | :---: | :--- |
| **Technical Execution** | **20** | End-to-end working web app tested directly on Esko's `DancingFish_Granola_Berry_US_Carton.pdf` and `US_Content_Sheet.xlsx`. Fast, deterministic geometry + structured LLM outputs, zero crashes. |
| **Problem Understanding** | **15** | Show deep packaging-workflow awareness: carton panels (PDP, Nutrition, Ingredients, Barcode/GS1), cascading dependencies (weight change -> servings per container & dual US/metric declaration), and design-agency handoff precision. |
| **Innovation** | **15** | Interactive **Visual Carton Map** (click any row/finding -> zooms & highlights the exact bounding box on the carton dieline PDF) + **Packaging Dependency Graph** that propagates a single change across affected panels. |
| **Meaningful AI Usage** | **15** | Hybrid architecture: deterministic PDF vector/font/coordinate extraction (`PyMuPDF`) + Excel spec parsing + Multimodal Vision + Agentic reasoning for implicit cascading impacts & regulatory interpretation. |
| **Trust / Evidence / Reliability** | **15** | Every row/finding links to its exact source (email quote, Excel cell, rule clause, PDF bounding box). Ambiguous items trigger follow-up questions or `"Needs Human Review"` rather than guessing. |
| **User Experience** | **10** | Clean split-screen workspace: **Left** = interactive zoomable Packaging Artwork with color-coded bounding boxes; **Right** = Guided Review Workflow (`Accept` / `Edit` / `Reject`, Conflict Resolver, Export Brief/Report). |
| **Demo Quality** | **10** | Crisp `< 2:00` screen recording using the real Berry Crunch files, showing an immediate "aha!" discovery of hidden/cascading issues within the first 30 seconds. |

---

## 3. Problem 1 vs. Problem 2 — Detailed Feasibility & Win Analysis

**Good news:** We have everything needed locally (`Python 3.11`, `Node 24`, multimodal Gemini / LLM tooling, PDF/Excel processing) to build **either** Problem 1 or Problem 2 to a championship standard. Here is the honest head-to-head comparison:

### Option A — Problem 1: Artwork Change Request to Revision Brief *(RECOMMENDED #1)*

**What you are given:**
1. Current artwork PDF (`DancingFish_Granola_Berry_US_Carton.pdf` — 480 g pack) + Content Sheet (`.xlsx`).
2. Exact product-team email:
   > *"Hi team, we are moving Berry Crunch from 480 g to 600 g from the next production run. We are also simplifying the recipe: the oil is now sunflower oil only, and we are replacing the honey with date syrup. Please remove the line 'Start tapping, swishing & shaking your tail fins!' as marketing is replacing it with new copy 'Berry good mornings start with a splash of crunch'. The new barcode is coming from the GS1 team next week, so leave that empty for now."*

**Why Problem 1 is a Goldmine for Winning:**
1. **The Exact Test Case is Already Revealed:** Esko literally gave us the exact email and exact Berry Crunch pack! We can engineer our system so it handles general change emails/artworks *and* achieves 100% surgical perfection on every nuance of the Berry Crunch carton.
2. **Massive Differentiation via "Cascading / Unmentioned Changes":**
   90% of competing teams will only extract the 4 literal edits in the email. Our AI will build a **Packaging Dependency Graph** that catches all downstream effects the email forgot to mention:
   - `480 g -> 600 g`:
     - Updates Net Weight on Principal Display Panel (Front).
     - **US Carton Catch:** US FDA packs declare dual units (`oz / lb` + `g`)! Moving to `600 g` means updating the ounce/pound equivalent (`21.16 oz` / `1 lb 5.2 oz`) — and asking the brand manager to confirm exact label rounding!
     - **Nutrition Facts Cascade:** Increasing pack weight by +25% (`480 g -> 600 g`) changes **"Servings per container"**!
     - **Barcode / GTIN Justification:** Weight change mandates a new GTIN-12/13 per GS1 rules — Reserve the FPO barcode quiet-zone dimensions while clearing old digits/bars!
   - `Oil -> sunflower oil only`:
     - Updates Ingredient declaration (removes other oils if present; checks ingredient descending-weight order!).
     - Checks front/back marketing callouts or nutritional fat values if oil blend ratio changed.
   - `Replacing honey with date syrup`:
     - Updates Ingredient declaration (`Honey` -> `Date Syrup`) — **Question for User:** Does ingredient weight order change?
     - **Claims & Imagery Cascade:** Scans pack for any `"Made with real honey"`, bee illustrations, flavor descriptors, or dietary claims (e.g., vegan suitability changes!).
     - **Nutrition Facts Missing Data:** Date syrup vs. honey has different sugar/calorie profiles — triggers a **Follow-up Question** asking the user for updated Nutrition Facts lab values!
   - `Marketing copy replacement`:
     - Locates exact panel & bounding box of `"Start tapping, swishing & shaking your tail fins!"`, verifies character/line-length fit for `"Berry good mornings start with a splash of crunch"`.
3. **Crystal-Clear Deliverable Checklist (8 Explicit Points):**
   Every single bullet on Page 3 maps 1-to-1 to a UI feature (Extract -> Locate on Pack -> Cascading Inference -> Conflict Detection -> Missing-Info Q&A -> 6-Column Revision Brief Table -> Frozen "Do Not Change" Elements List -> Per-row `Accept / Edit / Reject` + Export PDF/XLSX Agency Brief).

---

### Option B — Problem 2: Is this Packaging Artwork Ready to Launch? *(STRONG ALTERNATIVE)*

**What you build:**
An AI Pre-Launch Packaging QA & Regulatory Compliance Engine comparing `DancingFish_Granola_Berry_US_Carton.pdf` against:
1. Approved Product Spec (`DancingFish_Granola_BerryCrunch_US_Content_Sheet.xlsx`).
2. Regulatory & Brand Rulebook (FDA 21 CFR 101 / FSSAI rules + custom Dancing Fish Brand Guidelines covering min font size, Principal Display Panel placement, allergen formatting, claims, colors, mandatory logos).

**Strengths:**
- Showcases hard computer-science engineering if we use `PyMuPDF` vector inspection to measure **exact font sizes in points/mm**, CMYK colors, and panel geometry alongside VLM visual checks and Excel Content Sheet diffing.
- Tri-state classification (**Looks Correct** / **Definite Problem** / **Needs Human Review**) directly mirrors Esko's real commercial product (*Esko WebCenter / Cape / Artwork QA*).

**Trade-offs vs. Problem 1:**
- Requires authoring a realistic synthetic company rulebook to showcase rule violations cleanly (unless the sample carton already contains planted errors against the `.xlsx` content sheet — **we will inspect both sample files immediately once downloaded to check!**).

---

### Secret Strategy: Inspect Sample Files First, Then Lock Track (With Shared Core!)

Notice **both** Problem 1 and Problem 2 start with the **exact same Step 1**:
> **Artwork Ingestion & Spatial Element Parser** (`DancingFish_Granola_Berry_US_Carton.pdf` + `US_Content_Sheet.xlsx` -> structured JSON of every panel, text block, bounding box, font size, color, nutrition table, ingredient list, claim, logo, and barcode).

Once we download and inspect the two sample files:
- We can see if Esko planted deliberate mismatches between the `.pdf` and `.xlsx` (which is huge intel for both Problem 1 conflict detection AND Problem 2 QA!).
- **Primary Recommendation:** **Problem 1 (Artwork Change Request to Revision Brief)** — using the `.xlsx` Content Sheet as an optional/bonus "Approved Spec Ground-Truth" input too! It has the tightest narrative arc for a `<2 min` demo video and hits all 8 prompt bullets with zero ambiguity.

---

## 4. How We Are Going to Attack This (Execution Architecture)

### Layer 1: Deterministic + Multimodal Artwork Parser (`backend/parsers/`)
1. **PDF Vector & Geometry Extractor (`PyMuPDF`):** Extracts every text block/span with exact `[x0, y0, x1, y1]` coordinates, font family, point size, and color, plus renders high-res PNGs of the full carton dieline and cropped regions.
2. **Vision-Language Semantic Mapper (Gemini Vision):** Identifies structural dieline panels (*Front PDP, Back Story Panel, Nutrition/Ingredients Side Panel, Top/Bottom Flaps, Barcode Zone*), curved/outlined display typography, icons, badges, and illustrations that pure PDF text extraction misses, anchoring each to bounding boxes.
3. **Spec Sheet Parser (`openpyxl`):** Parses `US_Content_Sheet.xlsx` into structured key-value product attributes for cross-verification.

### Layer 2: Multi-Stage Agentic Reasoning Pipeline (`backend/agents/`)
*(Designed for Problem 1; cleanly adaptable if Problem 2 is chosen)*
1. **Change Extractor Agent:** Parses informal email into atomic requested changes linked to exact email quotes.
2. **Pack Grounding & Cascading Impact Agent:** Maps atomic changes onto extracted artwork elements AND traverses a **Packaging Domain Checklist** (Net Weight <-> Metric/Imperial <-> Servings/Container <-> GTIN Barcode; Ingredients <-> Allergens <-> Front Claims <-> Imagery <-> Nutrition Table) to uncover unmentioned cascading impacts.
3. **Conflict & Gap Detector Agent:** Flags contradictions between email, current artwork, and spec sheet, plus generates targeted multiple-choice/short-answer **Follow-up Questions** for missing data (e.g., updated Nutrition Facts values for honey -> date syrup, imperial oz rounding, ingredient order).
4. **Brief Compiler & Frozen-Element Guard:** Generates:
   - Exact 6-column **Revision Brief Table**: `Element | Current value on artwork | New value | Location on artwork | Reason for change | Source`
   - Explicit **"Do Not Change" (Locked Elements) Manifest** so the agency never accidentally alters brand logos, unchanged claims, dimensions, or regulatory boilerplate.

### Layer 3: Interactive Human-in-the-Loop Studio UI (`frontend/`)
- **Split-Pane Visual Studio:**
  - **Left Pane:** Interactive Carton Dieline Viewer with numbered, color-coded bounding-box pins (`Explicit Change` = Blue, `Cascading Inferred Change` = Amber, `Conflict/Missing Info` = Red, `Locked / Do Not Change` = Green toggle). Clicking a table row zooms smoothly to that element on the pack!
  - **Right Pane:** 4-Step Guided Flow:
    1. *Ingest* (Upload Artwork PDF + Paste Email + Optional Spec XLSX — with 1-click **"Load Berry Crunch Sample"** button for judges!).
    2. *Resolve* (Interactive cards for Conflicts & Missing-Info Follow-up Questions — user answers dynamically recalculate affected brief rows!).
    3. *Review Table* (Exact 6-column brief where user clicks `Accept`, inline `Edit`, or `Reject` on every row, with audit trail + tab for `Elements Not to Change`).
    4. *Export* (Download clean Agency-Ready PDF Revision Brief with annotated artwork crops + CSV/Markdown export).
