"""Pytest suite for Domino Graph, math/spec conflict detectors, resilience timeouts & SSE guards."""

import asyncio
from pathlib import Path
import pytest

from backend.core.config import SAMPLE_CARTON_PDF, SAMPLE_PRODUCT_EMAIL, SAMPLE_SPEC_XLSX
from backend.core.resilience import (
    ExternalServiceTimeoutError,
    guarded_sse_stream,
    run_with_timeout_and_retry,
)
from backend.ingestion.pdf_parser import parse_carton_pdf
from backend.ingestion.xlsx_parser import parse_spec_xlsx
from backend.models.schemas import ArtworkTwin
from backend.reasoning.domino_graph import run_deterministic_checks


def test_domino_graph_and_deterministic_conflicts(tmp_path: Path) -> None:
    parsed = parse_carton_pdf(SAMPLE_CARTON_PDF, tmp_path)
    spec_fields = parse_spec_xlsx(SAMPLE_SPEC_XLSX)
    twin = ArtworkTwin(
        artwork_filename=parsed.artwork_filename,
        image_width_px=parsed.image_width_px,
        image_height_px=parsed.image_height_px,
        elements=parsed.text_elements,
        spec_fields=spec_fields,
    )

    linked, findings = run_deterministic_checks(SAMPLE_PRODUCT_EMAIL, twin)
    assert "NUTRITION_FACTS" in linked
    assert "CLAIM_BADGE" in linked
    assert "BARCODE" in linked
    assert any(f.kind == "MATH_CONFLICT" for f in findings)
    assert any(f.kind == "SPEC_MISMATCH" for f in findings)


@pytest.mark.asyncio
async def test_timeout_and_retry_raises_clean_timeout_error() -> None:
    async def _slow_call():
        await asyncio.sleep(0.5)
        return "never"

    with pytest.raises(ExternalServiceTimeoutError):
        await run_with_timeout_and_retry(
            "test_slow_op",
            _slow_call,
            timeout_sec=0.05,
            max_retries=1,
        )


@pytest.mark.asyncio
async def test_guarded_sse_stream_emits_timeout_frame_on_idle() -> None:
    async def _stalled_producer():
        yield ("progress", {"step": 1})
        await asyncio.sleep(1.0)
        yield ("complete", {"ok": True})

    frames = []
    async for frame in guarded_sse_stream(
        _stalled_producer(),
        session_timeout_sec=2.0,
        idle_timeout_sec=0.15,
        heartbeat_interval_sec=0.05,
    ):
        frames.append(frame)

    joined = "".join(frames)
    assert "event: progress" in joined
    assert "event: heartbeat" in joined
    assert "event: timeout" in joined
    assert "SSE_IDLE_TIMEOUT" in joined
