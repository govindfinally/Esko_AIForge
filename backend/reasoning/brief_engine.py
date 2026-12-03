"""
Gemini Grounded Revision Brief Compiler (Call #2 in LLD).

Takes:
  - Product team change email
  - Grounded `ArtworkTwin` (visible text + visual elements + optional Excel spec)
  - Deterministic Domino Graph links + deterministic math/spec findings
Produces:
  - Exact 6-column `RevisionRow[]` (Explicit + Cascading) snapped to real `ArtworkElement` BBoxes
  - Actionable `FollowUpQuestion[]` (Conflicts + Missing Info) with quick-pick options
  - Explicit `LockedElement[]` ("Do Not Change" manifest for the design agency)
"""

import json
from pydantic import BaseModel, Field

from backend.core.logger import get_logger
from backend.core.resilience import run_with_timeout_and_retry
from backend.core.settings import settings
from backend.models.schemas import (
    ArtworkTwin,
    DeterministicFinding,
    FollowUpQuestion,
    LockedElement,
    RevisionRow,
)

logger = get_logger("reasoning.brief_engine")


class _BriefCompilationOutput(BaseModel):
    rows: list[RevisionRow] = Field(
        ...,
        description="Complete revision brief table with one row per explicit or cascading pack change.",
    )
    questions: list[FollowUpQuestion] = Field(
        ...,
        description="All conflicts and missing-information questions requiring user input.",
    )
    locked_elements: list[LockedElement] = Field(
        ...,
        description="Elements on the carton that the design agency MUST NOT change.",
    )


async def compile_revision_brief(
    email_text: str,
    artwork: ArtworkTwin,
    linked_categories: list[str],
    deterministic_findings: list[DeterministicFinding],
) -> tuple[list[RevisionRow], list[FollowUpQuestion], list[LockedElement]]:
    """Run Gemini Reasoning Call #2 to produce the complete grounded Revision Brief."""
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=settings.GEMINI_API_KEY)

    elements_payload = [
        {
            "id": el.id,
            "panel": el.panel,
            "category": el.category,
            "kind": el.kind,
            "text": el.text,
            "bbox": el.bbox.model_dump(),
        }
        for el in artwork.elements
        if el.is_visible
    ]
    spec_payload = [sf.model_dump() for sf in artwork.spec_fields]
    det_payload = [f.model_dump() for f in deterministic_findings]

    prompt = f"""You are a Senior Packaging Artwork Manager at Esko producing a crystal-clear, zero-guesswork Revision Brief for a design agency.

INPUT 1 — PRODUCT TEAM EMAIL:
\"\"\"{email_text}\"\"\"

INPUT 2 — GROUNDED ARTWORK ELEMENTS (ONLY visible elements on the carton; use their exact `id`, `panel`, `text`, and `bbox`):
{json.dumps(elements_payload, ensure_ascii=False)}

INPUT 3 — OPTIONAL PRODUCT SPEC SHEET (Excel Content Sheet cells, if provided):
{json.dumps(spec_payload, ensure_ascii=False)}

INPUT 4 — DETERMINISTIC DOMINO GRAPH & MATH/SPEC FINDINGS (MUST BE ADDRESSED):
- Domino-linked categories to inspect for cascading impacts: {json.dumps(linked_categories)}
- Pre-computed deterministic findings:
{json.dumps(det_payload, ensure_ascii=False)}

STRICT RULES (FOLLOW EVERY SINGLE ONE):
1. EXPLICIT CHANGES (`change_type = "EXPLICIT"`):
   - Extract EVERY change requested in the email.
   - Quote the exact email phrase in `source` (e.g., `Email: "moving Berry Crunch from 480 g to 600 g"`).
   - Set `current_value` to the EXACT text/digits currently on the artwork.
   - Set `element_id` to the matching artwork element `id` so the UI highlights the exact box!
2. CASCADING / UNMENTIONED DOMINO CHANGES (`change_type = "CASCADING"`):
   - Think like a real packaging regulatory & pre-press expert! Find every downstream pack element impacted by the email changes:
     * Weight change -> Nutrition Facts (`Servings per container` & `Serving size`), dual US imperial/metric weight consideration, and GTIN/barcode rationale.
     * Ingredient changes (oil simplification, sweetener swap e.g. honey -> date syrup) -> Ingredient declaration % & organic wording, Nutrition Facts (`Calories`, `Fat`, `Total Sugars`, `Added Sugars`) & front/back nutrition lozenges, AND claims/badges (e.g. `NO ADDED SUGAR` vs. Date Syrup added sugar conflict; `CERTIFIED VEGAN` / `Suitable for Vegans` previously conflicted with Honey and is now resolved — note clearly!).
   - NEVER silently guess missing numbers (new date syrup %, new nutrition lab values, new servings count, whether to remove `NO ADDED SUGAR`). Instead set `new_value` to `"[TBD — Awaiting User Confirmation]"` (or clear conditional), set `status` to `"NEEDS_INPUT"` or `"CONFLICT"`, and link a `FollowUpQuestion` via `related_question_ids`!
3. CONFLICTS & FOLLOW-UP QUESTIONS (`questions`):
   - Create crisp, high-signal `FollowUpQuestion` cards (use IDs `q_01`, `q_02`, ...) for every conflict (including every deterministic finding in Input 4!) and every piece of missing info.
   - Each question MUST include `related_row_ids` matching the exact `row_XX` IDs in `rows`, plus 2-3 practical `quick_options` so the brand manager can answer in 1 click.
4. DO NOT CHANGE (`locked_elements`):
   - List all major unaffected elements (brand logos, product name/ribbons, bowl photography, unaffected badges like `OVEN BAKED`, `GMO FREE`, `USDA ORGANIC`, `RECYCLABLE`, `PACKAGING POWERED BY esko`, storage instructions, manufacturer credit, allergen statement unless cross-contact changes, structural dieline) with their exact `element_id`, `panel`, and `reason_locked`.
5. ZERO FALSE ALARMS:
   - Do NOT invent text that is not in Input 2.
   - Use sequential IDs: `row_01`, `row_02`, ...; `q_01`, `q_02`, ...; `lock_01`, `lock_02`, ...
   - Keep every field concise, scannable, and agency-ready.
6:You need not answer anything that is out of the context of the app 
5: you can clarify any doubts like definitions or anything related to topic from anywhere
"""

    async def _call_compile() -> _BriefCompilationOutput:
        response = await client.aio.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=[prompt],
            config=types.GenerateContentConfig(
                temperature=settings.GEMINI_TEMPERATURE,
                response_mime_type="application/json",
                response_schema=_BriefCompilationOutput,
            ),
        )
        return _BriefCompilationOutput.model_validate_json(response.text)

    out = await run_with_timeout_and_retry("gemini_brief_compiler", _call_compile)

    # Deterministically snap every row & locked element's bbox to its grounded ArtworkElement bbox!
    el_map = {el.id: el for el in artwork.elements}
    for row in out.rows:
        if row.element_id and row.element_id in el_map:
            row.bbox = el_map[row.element_id].bbox
            if not row.panel or row.panel == "Unknown Panel":
                row.panel = el_map[row.element_id].panel
    for lock in out.locked_elements:
        if lock.element_id and lock.element_id in el_map:
            lock.bbox = el_map[lock.element_id].bbox

    logger.info(
        "Compiled brief: %d rows (%d explicit, %d cascading), %d questions, %d locked elements",
        len(out.rows),
        sum(1 for r in out.rows if r.change_type == "EXPLICIT"),
        sum(1 for r in out.rows if r.change_type == "CASCADING"),
        len(out.questions),
        len(out.locked_elements),
    )
    return out.rows, out.questions, out.locked_elements
