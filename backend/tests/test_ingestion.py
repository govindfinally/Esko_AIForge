"""Pytest suite for deterministic PDF & Excel ingestion on Esko's Berry Crunch samples."""

from pathlib import Path
from backend.core.config import LOGS_DIR, SAMPLE_CARTON_PDF, SAMPLE_SPEC_XLSX
from backend.ingestion.pdf_parser import parse_carton_pdf
from backend.ingestion.xlsx_parser import parse_spec_xlsx


def test_pdf_parser_extracts_layers_png_and_normalized_boxes(tmp_path: Path) -> None:
    parsed = parse_carton_pdf(SAMPLE_CARTON_PDF, tmp_path)
    assert parsed.image_path.exists()
    assert parsed.image_width_px > 1000
    assert parsed.image_height_px > 1000
    assert len(parsed.text_elements) >= 20
    assert len(parsed.cad_landmarks) >= 5
    assert len(parsed.ocg_names) >= 10

    for el in parsed.text_elements:
        assert 0.0 <= el.bbox.x0 <= el.bbox.x1 <= 1000.0
        assert 0.0 <= el.bbox.y0 <= el.bbox.y1 <= 1000.0


def test_xlsx_parser_extracts_content_sheet_fields() -> None:
    fields = parse_spec_xlsx(SAMPLE_SPEC_XLSX)
    assert len(fields) >= 30
    values_joined = " ".join(f.value for f in fields)
    assert "480g" in values_joined
    assert "Honey (9%)" in values_joined


def test_rotating_log_files_initialized() -> None:
    for name in ("app.log", "error.log", "ai_calls.log"):
        assert (LOGS_DIR / name).exists()
