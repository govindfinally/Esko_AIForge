"""
EskoForge FastAPI Application Entrypoint (`backend/main.py`).

Run locally from project root (`d:\EskoForge`):
    .venv\\Scripts\\uvicorn.exe backend.main:app --reload --host 127.0.0.1 --port 8000
"""

from datetime import datetime, timezone
from pathlib import Path
import shutil
import sys
from typing import Any, AsyncGenerator
import uuid

# Ensure project root (d:\EskoForge) is on sys.path even if uvicorn is launched inside backend/
_PROJECT_ROOT = str(Path(__file__).resolve().parents[1])
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from fastapi import FastAPI, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, StreamingResponse

from backend.core.config import (
    SAMPLE_CARTON_PDF,
    SAMPLE_PRODUCT_EMAIL,
    SAMPLE_SPEC_XLSX,
    ensure_runtime_directories,
    get_active_vision_model,
    is_gemini_configured,
)
from backend.core.logger import (
    clear_log_session_id,
    get_logger,
    set_log_session_id,
    setup_logging,
)
from backend.core.resilience import (
    ExternalServiceTimeoutError,
    ExternalServiceUnavailableError,
    guarded_sse_stream,
)
from backend.core.settings import settings
from backend.exporters.brief_exporter import export_csv, export_markdown
from backend.ingestion.pdf_parser import parse_carton_pdf
from backend.ingestion.vision_mapper import build_artwork_twin
from backend.ingestion.xlsx_parser import parse_spec_xlsx
from backend.models.schemas import (
    AnswerQuestionRequest,
    ChatFollowUpRequest,
    ChatFollowUpResponse,
    RevisionRow,
    RowReviewRequest,
    SessionState,
)
from backend.reasoning.brief_engine import compile_revision_brief
from backend.reasoning.domino_graph import run_deterministic_checks
from backend.reasoning.live_patcher import answer_followup_chat, apply_question_answer
from backend.state.session_store import (
    get_session_dir,
    get_session_image_path,
    load_session,
    save_session,
)

setup_logging()
ensure_runtime_directories()
logger = get_logger("main")

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_logging_middleware(request: Request, call_next):
    req_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:8]
    set_log_session_id(req_id)
    logger.info("HTTP %s %s", request.method, request.url.path)
    try:
        response = await call_next(request)
        logger.info("HTTP %s %s -> %d", request.method, request.url.path, response.status_code)
        return response
    finally:
        clear_log_session_id()


@app.exception_handler(ExternalServiceTimeoutError)
async def timeout_exception_handler(_request: Request, exc: ExternalServiceTimeoutError):
    logger.error("ExternalServiceTimeoutError: %s", exc)
    return JSONResponse(
        status_code=504,
        content={"error": "LLM_TIMEOUT", "detail": str(exc), "recoverable": True},
    )


@app.exception_handler(ExternalServiceUnavailableError)
async def unavailable_exception_handler(_request: Request, exc: ExternalServiceUnavailableError):
    logger.error("ExternalServiceUnavailableError: %s", exc)
    return JSONResponse(
        status_code=503,
        content={"error": "UPSTREAM_UNAVAILABLE", "detail": str(exc), "recoverable": True},
    )


def _require_gemini_key() -> None:
    if not is_gemini_configured():
        raise HTTPException(
            status_code=400,
            detail=(
                "GEMINI_API_KEY is not configured. Copy backend/.env.example to backend/.env "
                "and set GEMINI_API_KEY."
            ),
        )


async def _run_full_pipeline_events(
    session_id: str,
    pdf_path: Path,
    email_text: str,
    xlsx_path: Path | None = None,
) -> AsyncGenerator[tuple[str, dict[str, Any]], None]:
    """Core Stages 1-4 pipeline yielding progress events + final SessionState."""
    set_log_session_id(session_id)
    session_dir = get_session_dir(session_id)

    yield (
        "progress",
        {"step": 1, "total": 4, "message": "Parsing PDF vector layers, bounding boxes & rendering 200 DPI carton..."},
    )
    parsed_pdf = parse_carton_pdf(pdf_path, session_dir)
    spec_fields = parse_spec_xlsx(xlsx_path) if xlsx_path and xlsx_path.exists() else []

    yield (
        "progress",
        {
            "step": 2,
            "total": 4,
            "message": (
                f"Running Gemini Vision Mapper on {len(parsed_pdf.text_elements)} PDF blocks "
                f"(filtering hidden layers & locating barcodes/badges)..."
            ),
        },
    )
    artwork_twin = await build_artwork_twin(parsed_pdf, spec_fields)

    yield (
        "progress",
        {
            "step": 3,
            "total": 4,
            "message": "Running Packaging Domino Graph & deterministic math/spec conflict checks...",
        },
    )
    linked_categories, det_findings = run_deterministic_checks(email_text, artwork_twin)

    yield (
        "progress",
        {
            "step": 4,
            "total": 4,
            "message": "Compiling grounded 6-column Revision Brief, follow-up questions & Do-Not-Change lock list...",
        },
    )
    rows, questions, locked = await compile_revision_brief(
        email_text=email_text,
        artwork=artwork_twin,
        linked_categories=linked_categories,
        deterministic_findings=det_findings,
    )

    state = SessionState(
        session_id=session_id,
        created_at=datetime.now(timezone.utc).isoformat(),
        email_text=email_text,
        artwork=artwork_twin,
        rows=rows,
        questions=questions,
        locked_elements=locked,
        deterministic_findings=det_findings,
    )
    save_session(state)
    yield ("complete", state.model_dump())


# --- Health & Info ---


@app.get("/api/health")
async def health_check():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "gemini_configured": is_gemini_configured(),
        "gemini_model": settings.GEMINI_MODEL,
        "vision_model": get_active_vision_model(),
        "sample_files_present": SAMPLE_CARTON_PDF.exists() and SAMPLE_SPEC_XLSX.exists(),
    }


# --- Sample Loader (1-Click Berry Crunch Demo) ---


@app.post("/api/sessions/sample", response_model=SessionState)
async def run_sample_session(fresh: bool = Query(default=False)):
    """Load official Esko Berry Crunch sample (returns cached session unless fresh=true)."""
    sample_id = "sample-berry-crunch"
    if not fresh:
        existing = load_session(sample_id)
        if existing is not None:
            logger.info("Returning cached Berry Crunch sample session")
            return existing

    _require_gemini_key()
    if not SAMPLE_CARTON_PDF.exists():
        raise HTTPException(status_code=404, detail="Sample carton PDF missing in data/samples/.")

    final_state: SessionState | None = None
    async for ev_type, payload in _run_full_pipeline_events(
        session_id=sample_id,
        pdf_path=SAMPLE_CARTON_PDF,
        email_text=SAMPLE_PRODUCT_EMAIL,
        xlsx_path=SAMPLE_SPEC_XLSX if SAMPLE_SPEC_XLSX.exists() else None,
    ):
        if ev_type == "complete":
            final_state = SessionState.model_validate(payload)

    assert final_state is not None
    return final_state


@app.post("/api/sessions/sample/stream")
async def run_sample_session_stream(fresh: bool = Query(default=False)):
    """Resilient SSE streaming version of the Berry Crunch sample pipeline."""
    sample_id = "sample-berry-crunch"
    if not fresh:
        existing = load_session(sample_id)
        if existing is not None:
            async def _cached_stream():
                yield ("complete", existing.model_dump())
            return StreamingResponse(
                guarded_sse_stream(_cached_stream()),
                media_type="text/event-stream",
            )

    _require_gemini_key()
    if not SAMPLE_CARTON_PDF.exists():
        raise HTTPException(status_code=404, detail="Sample carton PDF missing in data/samples/.")

    gen = _run_full_pipeline_events(
        session_id=sample_id,
        pdf_path=SAMPLE_CARTON_PDF,
        email_text=SAMPLE_PRODUCT_EMAIL,
        xlsx_path=SAMPLE_SPEC_XLSX if SAMPLE_SPEC_XLSX.exists() else None,
    )
    return StreamingResponse(guarded_sse_stream(gen), media_type="text/event-stream")


# --- Custom Artwork + Email (+ Optional XLSX) Analysis ---


async def _save_uploads(
    session_id: str,
    artwork_pdf: UploadFile,
    spec_xlsx: UploadFile | None,
) -> tuple[Path, Path | None]:
    session_dir = get_session_dir(session_id)
    pdf_name = Path(artwork_pdf.filename or "artwork.pdf").name
    pdf_path = session_dir / pdf_name
    with pdf_path.open("wb") as out:
        shutil.copyfileobj(artwork_pdf.file, out)

    xlsx_path: Path | None = None
    if spec_xlsx is not None and spec_xlsx.filename:
        xlsx_name = Path(spec_xlsx.filename).name
        xlsx_path = session_dir / xlsx_name
        with xlsx_path.open("wb") as out:
            shutil.copyfileobj(spec_xlsx.file, out)
    return pdf_path, xlsx_path


@app.post("/api/sessions/analyze", response_model=SessionState)
async def analyze_custom_brief(
    artwork_pdf: UploadFile = File(...),
    email_text: str = Form(...),
    spec_xlsx: UploadFile | None = File(default=None),
):
    """Run full 4-stage pipeline on custom uploaded Artwork PDF + Email (+ optional XLSX)."""
    _require_gemini_key()
    session_id = f"sess-{uuid.uuid4().hex[:10]}"
    pdf_path, xlsx_path = await _save_uploads(session_id, artwork_pdf, spec_xlsx)

    final_state: SessionState | None = None
    async for ev_type, payload in _run_full_pipeline_events(
        session_id=session_id,
        pdf_path=pdf_path,
        email_text=email_text,
        xlsx_path=xlsx_path,
    ):
        if ev_type == "complete":
            final_state = SessionState.model_validate(payload)

    assert final_state is not None
    return final_state


@app.post("/api/sessions/analyze/stream")
async def analyze_custom_brief_stream(
    artwork_pdf: UploadFile = File(...),
    email_text: str = Form(...),
    spec_xlsx: UploadFile | None = File(default=None),
):
    """Resilient SSE streaming version of custom analysis (heartbeats + timeout protection)."""
    _require_gemini_key()
    session_id = f"sess-{uuid.uuid4().hex[:10]}"
    pdf_path, xlsx_path = await _save_uploads(session_id, artwork_pdf, spec_xlsx)
    gen = _run_full_pipeline_events(
        session_id=session_id,
        pdf_path=pdf_path,
        email_text=email_text,
        xlsx_path=xlsx_path,
    )
    return StreamingResponse(guarded_sse_stream(gen), media_type="text/event-stream")


# --- Session Fetch, Image, Live Q&A Patch, Row Review, Chat & Export ---


@app.get("/api/sessions/{session_id}", response_model=SessionState)
async def get_session(session_id: str):
    state = load_session(session_id)
    if state is None:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")
    return state


@app.get("/api/sessions/{session_id}/image")
async def get_session_image(session_id: str):
    img_path = get_session_image_path(session_id)
    if not img_path.exists():
        raise HTTPException(status_code=404, detail="Rendered carton image not found.")
    return FileResponse(str(img_path), media_type="image/png")


@app.post("/api/sessions/{session_id}/questions/{question_id}/answer", response_model=SessionState)
async def answer_question(session_id: str, question_id: str, req: AnswerQuestionRequest):
    """Apply brand manager's answer live to affected RevisionRows (~1-2s targeted patch)."""
    _require_gemini_key()
    set_log_session_id(session_id)
    state = load_session(session_id)
    if state is None:
        raise HTTPException(status_code=404, detail="Session not found.")

    question = next((q for q in state.questions if q.id == question_id), None)
    if question is None:
        raise HTTPException(status_code=404, detail=f"Question '{question_id}' not found.")

    state.rows = await apply_question_answer(question, req.answer, state.rows)
    question.status = "ANSWERED"
    question.user_answer = req.answer
    save_session(state)
    return state


@app.patch("/api/sessions/{session_id}/rows/{row_id}", response_model=RevisionRow)
async def review_row(session_id: str, row_id: str, req: RowReviewRequest):
    """Accept, inline-Edit, or Reject a single Revision Brief row."""
    set_log_session_id(session_id)
    state = load_session(session_id)
    if state is None:
        raise HTTPException(status_code=404, detail="Session not found.")

    row = next((r for r in state.rows if r.id == row_id), None)
    if row is None:
        raise HTTPException(status_code=404, detail=f"Row '{row_id}' not found.")

    row.review_decision = req.review_decision
    for field_name in (
        "element",
        "current_value",
        "new_value",
        "location_on_artwork",
        "reason_for_change",
        "source",
    ):
        val = getattr(req, field_name)
        if val is not None:
            setattr(row, field_name, val)

    if req.review_decision in ("ACCEPTED", "EDITED"):
        row.status = "READY"

    save_session(state)
    return row


@app.post("/api/sessions/{session_id}/chat", response_model=ChatFollowUpResponse)
async def chat_about_brief(session_id: str, req: ChatFollowUpRequest):
    """Optional grounded follow-up Q&A chat about any row or finding."""
    _require_gemini_key()
    set_log_session_id(session_id)
    state = load_session(session_id)
    if state is None:
        raise HTTPException(status_code=404, detail="Session not found.")
    return await answer_followup_chat(state, req.message, req.row_id)


@app.get("/api/sessions/{session_id}/export")
async def export_brief(
    session_id: str,
    format: str = Query(default="markdown", pattern="^(markdown|csv|json)$"),
):
    state = load_session(session_id)
    if state is None:
        raise HTTPException(status_code=404, detail="Session not found.")

    if format == "markdown":
        return PlainTextResponse(
            content=export_markdown(state),
            media_type="text/markdown; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{session_id}_revision_brief.md"'},
        )
    if format == "csv":
        return PlainTextResponse(
            content=export_csv(state),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{session_id}_revision_brief.csv"'},
        )
    return JSONResponse(content=state.model_dump())
