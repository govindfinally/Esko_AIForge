"""
Targeted Live Answer Patcher (Call #3 in LLD) + Interactive Follow-Up Chat.

When the brand manager answers a FollowUpQuestion in the UI:
  - Sends ONLY that question + user answer + its `related_row_ids` rows to Gemini.
  - Updates `new_value`, `status -> READY` (or remaining conflict), `reason_for_change`,
    and appends `User answer: "<answer>"` to `source`.
  - Runs in ~1-2 seconds without re-running the full PDF/Vision pipeline!
"""

import json
from pydantic import BaseModel, Field

from backend.core.logger import get_logger
from backend.core.resilience import run_with_timeout_and_retry
from backend.core.settings import settings
from backend.models.schemas import (
    ChatFollowUpResponse,
    FollowUpQuestion,
    RevisionRow,
    SessionState,
)

logger = get_logger("reasoning.live_patcher")


class _RowPatchItem(BaseModel):
    id: str = Field(..., description="Exact row ID being updated (e.g. row_02)")
    new_value: str
    reason_for_change: str
    source: str = Field(..., description="Original source PLUS ' | User answer: ...'")
    status: str = Field(default="READY", description="READY | NEEDS_INPUT | CONFLICT")


class _LivePatchOutput(BaseModel):
    updated_rows: list[_RowPatchItem]


async def apply_question_answer(
    question: FollowUpQuestion,
    user_answer: str,
    all_rows: list[RevisionRow],
) -> list[RevisionRow]:
    """Patch only the rows affected by the newly answered FollowUpQuestion."""
    related = [r for r in all_rows if r.id in question.related_row_ids]
    if not related:
        logger.info("Question %s has no linked rows; marking answered without row patch.", question.id)
        return all_rows

    from google import genai
    from google.genai import types

    client = genai.Client(api_key=settings.GEMINI_API_KEY)
    prompt = f"""You are updating a packaging artwork Revision Brief after the brand manager answered a follow-up question.

QUESTION ANSWERED:
- ID: {question.id}
- Title: {question.title}
- Context: {question.explanation}
- USER ANSWER: "{user_answer}"

AFFECTED REVISION BRIEF ROWS TO UPDATE:
{json.dumps([r.model_dump() for r in related], ensure_ascii=False)}

INSTRUCTIONS:
1. Update `new_value` cleanly using the user's decision so the design agency has an unambiguous instruction.
2. Update `source` to preserve the original source AND append: ` | User answer: "{user_answer}"`.
3. Set `status` to `"READY"` unless another unresolved blocker clearly remains.
4. Keep `id` identical for every row returned.
"""

    async def _call_patch() -> _LivePatchOutput:
        response = await client.aio.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=[prompt],
            config=types.GenerateContentConfig(
                temperature=0.0,
                response_mime_type="application/json",
                response_schema=_LivePatchOutput,
            ),
        )
        return _LivePatchOutput.model_validate_json(response.text)

    patch_out = await run_with_timeout_and_retry(f"gemini_live_patch_{question.id}", _call_patch)
    patch_map = {p.id: p for p in patch_out.updated_rows}

    for row in all_rows:
        if row.id in patch_map:
            p = patch_map[row.id]
            row.new_value = p.new_value
            row.reason_for_change = p.reason_for_change
            row.source = p.source
            if p.status in ("READY", "NEEDS_INPUT", "CONFLICT"):
                row.status = p.status  # type: ignore[assignment]

    logger.info("Patched %d row(s) for answered question %s", len(patch_map), question.id)
    return all_rows


async def answer_followup_chat(
    session: SessionState,
    message: str,
    row_id: str | None = None,
) -> ChatFollowUpResponse:
    """Grounded multi-turn / follow-up Q&A about any row, conflict, or artwork element."""
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=settings.GEMINI_API_KEY)

    focused_row = next((r.model_dump() for r in session.rows if r.id == row_id), None)
    context = {
        "focused_row": focused_row,
        "all_rows": [
            {
                "id": r.id,
                "element": r.element,
                "current_value": r.current_value,
                "new_value": r.new_value,
                "location": r.location_on_artwork,
                "status": r.status,
                "source": r.source,
            }
            for r in session.rows
        ],
        "questions": [q.model_dump() for q in session.questions],
        "hidden_layers_filtered": session.artwork.hidden_layers_filtered,
    }

    prompt = f"""You are EskoForge Assistant helping a brand manager verify a Packaging Artwork Revision Brief.
Answer concisely, accurately, and ONLY using evidence from the session context below. Never invent artwork text.

SESSION CONTEXT:
{json.dumps(context, ensure_ascii=False)}

USER QUESTION:
"{message}"
"""

    async def _call_chat() -> ChatFollowUpResponse:
        response = await client.aio.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=[prompt],
            config=types.GenerateContentConfig(
                temperature=0.2,
                response_mime_type="application/json",
                response_schema=ChatFollowUpResponse,
            ),
        )
        return ChatFollowUpResponse.model_validate_json(response.text)

    return await run_with_timeout_and_retry("gemini_followup_chat", _call_chat)
