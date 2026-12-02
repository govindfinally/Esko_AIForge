# Stage A — Problem & Sample Reality Deep-Dive (`PROBLEM_DEEP_DIVE.md`)

> **Track:** Problem 1 — *Artwork Change Request to Revision Brief*  
> **Status:** Locked by User (2026-12-01)

---

## 1. Confirmed Product Decisions (User-Approved)

1. **3 Inputs Supported:**
   - **Required:** Current Packaging Artwork PDF + Product Team Change Email (plain text).
   - **Optional 3rd Input:** Approved Product Specification / Content Sheet (`.xlsx`) to detect bonus spec-vs-artwork discrepancies.
2. **UX Pattern:** **Live Split-Screen Workbench**
   - Left pane = Interactive zoomable carton dieline with color-coded bounding boxes.
   - Right pane = Live Revision Brief table (`Needs Input` / `Conflict` rows glow amber/red and recalculate live as the user answers follow-up questions) + `Do Not Change` locked elements tab + per-row `Accept / Edit / Reject`.
3. **Architecture Split:** Separate **FastAPI** backend (Python 3.11 + `PyMuPDF` + `openpyxl` + Gemini Multimodal) and **React + Vite + Tailwind** frontend.

---

## 2. Ground-Truth Findings from Official Sample Files

Inspected:
- `data/samples/DancingFish_Granola_Berry_US_Carton.pdf` (`455.5 × 381.14 mm`, single-page Esko carton dieline proof)
- `data/samples/DancingFish_Granola_BerryCrunch_US_Content_Sheet.xlsx`

### Technical Reality Traps Discovered
| Trap | Evidence Found in Sample PDF | Architectural Requirement |
| :--- | :--- | :--- |
| **CAD Guide Overlays** | Blue structural labels (`Back panel`, `Front panel / Principal Display Panel`, `Left panel`, `Right panel`, `Bottom panel`, `Art orientation`, `Copy free`) overlap artwork text. | Separate CAD/dieline layer from print copy; use CAD panel labels as spatial landmarks to auto-name panels. |
| **Hidden / Occluded Layer Text** | PDF text stream contains an invisible UK-format `Typical Values per 100g` nutrition table (`Energy 1868kJ/445kcal`) not visible on the rendered carton. | Filter text by PDF layer visibility (OCGs) + verify against rendered page image to guarantee **zero false alarms**. |
| **Vector Outlined Graphics** | UPC barcode (`1 20000 00003 4`), logos (`DANCING FISH`, `CERTIFIED VEGAN`, `USDA ORGANIC`, `NO ADDED SUGAR`, `OVEN BAKED`, `GMO FREE`, `RECYCLABLE`), and curved display text (`GRANOLA` duplicated 3×) are vector/non-standard text. | Hybrid parser: Deterministic `PyMuPDF` vector boxes + Multimodal Vision pass on high-DPI rendered carton/panel crops. |

### Domain Matrix: Berry Crunch Email vs. Real Carton vs. Excel Spec

| Request / Trigger | Current on Carton (Location) | Required Change / Cascading Impact | Conflict / Missing-Info Question |
| :--- | :--- | :--- | :--- |
| **480 g → 600 g** | `480g` (Back panel, bottom-left) | Update to `600g`. | • **Math Conflict:** Left panel Nutrition Facts shows `8 servings per container`, `Serving size 85` (no `g`, and `8×85=680g` ≠ `480g` or `600g`). Ask user for exact new Servings & Serving Size.<br>• **US Market Check:** Ask whether to add US dual imperial weight (`21.16 oz` / `1 lb 5.2 oz`). |
| **Oil → sunflower oil only** | `Vegetable Oil (Rapeseed and Sunflower in varying proportions)` (Back panel, Ingredients) | Update to `Sunflower Oil` (or `Organic Sunflower Oil`). | • Ask if Sunflower Oil is certified organic (matches pack organic claim).<br>• Ask if Nutrition Fat/Saturates values change (Left Nutrition Facts + Back 5-lozenge icons). |
| **Honey → date syrup** | `Honey (1%)` (Back panel, Ingredients) *(Excel B26 says `Honey (9%)`!)* | Replace with `Date Syrup` (+ updated % if declared). | • **Spec Conflict:** Artwork says `1%`, Excel says `9%`. Ask exact Date Syrup % & descending-weight order.<br>• **Claim Conflict:** Back top flap has **`NO ADDED SUGAR`** & Nutrition says **`Incl. 0g Added Sugars 0%`**, yet Date Syrup is an FDA Added Sugar. Ask user whether to remove/revise badge & update Added Sugars.<br>• **Vegan Insight:** Pack carries 3 Vegan claims (`CERTIFIED VEGAN`, `Suitable for Vegans`, `suitable for vegetarians (vegan)`), which previously conflicted with Honey; Date Syrup resolves this — confirm badges stay locked.<br>• **Missing Lab Values:** Ask for updated Sugars/Calories for Nutrition Facts & Back 5-lozenge icons. |
| **Tagline swap** | `"Start tapping, swishing & shaking your tail fins!"` (Back panel, upper-left) | Replace with `"Berry good mornings start with a splash of crunch"`. | • Layout note: 51 chars vs. 48 chars in narrow column; verify line break. |
| **GS1 barcode pending** | UPC `1 20000 00003 4` (Back panel, bottom-left) *(Excel E12 says `...00003 6`!)* | Remove bars & digits; keep blank white **FPO quiet-zone placeholder**. | • Note barcode digit mismatch vs. Excel spec (moot since old UPC is being replaced, but logged for traceability). |

### Locked ("Do Not Change") Elements
`DANCING FISH` logos (×3), `GRANOLA` / `PACKED WITH GOODNESS` + bowl photography (Front & Back), `BERRY CRUNCH` badges (×2), `HIGH-GRAIN`, `OVEN BAKED`, `GMO FREE`, `USDA ORGANIC`, `CARDBOARD PACKAGING RECYCLABLE`, `PACKAGING POWERED BY esko`, `ALLERGEN INFORMATION` (pending confirmation that date syrup adds no cross-contact allergen), storage instructions, manufacturer line, and structural dieline dimensions (`455.5 × 381.14 mm`).
