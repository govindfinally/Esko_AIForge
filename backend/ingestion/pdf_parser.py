"""
Deterministic PDF vector parser and high-DPI renderer using PyMuPDF (fitz).

Responsibilities:
  1. Render carton PDF page 0 to a crisp PNG (`PDF_RENDER_DPI`) for frontend canvas & Gemini Vision.
  2. Extract every text block with exact normalized 0..1000 bounding boxes + dominant font size.
  3. Separate Esko CAD structural guide overlays (`Back panel`, `Copy free`, `Art orientation`,
     dimension lines, CAD codes) from printable artwork copy.
  4. Deduplicate stroked/outlined display text repeated at overlapping coordinates.
  5. Inspect PDF Optional Content Groups (OCGs / layers) for transparency.
"""

from dataclasses import dataclass, field
from pathlib import Path
import re
import pymupdf as fitz  # PyMuPDF

from backend.core.logger import get_logger
from backend.core.settings import settings
from backend.models.schemas import ArtworkElement, BBox

logger = get_logger("ingestion.pdf_parser")

# Patterns matching Esko structural dieline / CAD guide overlays
_CAD_GUIDE_PATTERNS = [
    re.compile(r"^(front|back|left|right|bottom|top)\s+panel(\s+orientation)?$", re.I),
    re.compile(r"^principal\s+display\s+panel$", re.I),
    re.compile(r"^art\s+orientation$", re.I),
    re.compile(r"^orientation$", re.I),
    re.compile(r"^copy\s+free$", re.I),
    re.compile(r"^gl\d+[,0-9a-z\s]*$", re.I),
    re.compile(r"^\d+(\.\d+)?(\s+\d+(\.\d+)?)*$"),  # Pure dieline dimension numbers (e.g. 455.5, 381.14)
]


@dataclass
class ParsedPDFResult:
    artwork_filename: str
    image_path: Path
    image_width_px: int
    image_height_px: int
    text_elements: list[ArtworkElement] = field(default_factory=list)
    cad_landmarks: list[dict] = field(default_factory=list)
    ocg_names: list[str] = field(default_factory=list)


def _is_cad_guide(text: str) -> bool:
    cleaned = " ".join(text.split()).strip()
    if not cleaned:
        return True
    for pat in _CAD_GUIDE_PATTERNS:
        if pat.match(cleaned):
            return True
    # Esko panel guide composite lines
    lower = cleaned.lower()
    if any(
        marker in lower
        for marker in ("art orientation", "copy free", "panel orientation", "gl12,1m2s")
    ):
        return True
    return False


def _normalize_bbox(rect: fitz.Rect, page_w: float, page_h: float) -> BBox:
    return BBox(
        x0=(rect.x0 / page_w) * 1000.0,
        y0=(rect.y0 / page_h) * 1000.0,
        x1=(rect.x1 / page_w) * 1000.0,
        y1=(rect.y1 / page_h) * 1000.0,
    )


def _boxes_overlap_strongly(a: BBox, b: BBox, threshold: float = 0.7) -> bool:
    ix0 = max(a.x0, b.x0)
    iy0 = max(a.y0, b.y0)
    ix1 = min(a.x1, b.x1)
    iy1 = min(a.y1, b.y1)
    if ix1 <= ix0 or iy1 <= iy0:
        return False
    inter = (ix1 - ix0) * (iy1 - iy0)
    area_a = max(1e-6, (a.x1 - a.x0) * (a.y1 - a.y0))
    area_b = max(1e-6, (b.x1 - b.x0) * (b.y1 - b.y0))
    return (inter / min(area_a, area_b)) >= threshold


def parse_carton_pdf(pdf_path: Path, output_dir: Path) -> ParsedPDFResult:
    """Parse a packaging artwork PDF into rendered PNG + structured normalized text blocks."""
    logger.info("Parsing carton PDF: %s", pdf_path.name)
    output_dir.mkdir(parents=True, exist_ok=True)
    image_path = output_dir / "carton.png"

    doc = fitz.open(str(pdf_path))
    try:
        if len(doc) == 0:
            raise ValueError("Uploaded PDF contains zero pages.")

        # Inspect Optional Content Groups (layers)
        ocgs = doc.get_ocgs() or {}
        ocg_names = [
            f"{info.get('name', 'unnamed')} (on={info.get('on', True)})"
            for info in ocgs.values()
        ]
        if ocg_names:
            logger.info("Detected %d PDF OCG layers: %s", len(ocg_names), ocg_names)

        page = doc[0]
        page_w = float(page.rect.width)
        page_h = float(page.rect.height)

        # Render high-DPI PNG
        zoom = settings.PDF_RENDER_DPI / 72.0
        pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False)
        pix.save(str(image_path))
        logger.info(
            "Rendered carton PNG (%dx%d px at %d DPI) -> %s",
            pix.width,
            pix.height,
            settings.PDF_RENDER_DPI,
            image_path.name,
        )

        text_dict = page.get_text("dict")
        raw_elements: list[ArtworkElement] = []
        cad_landmarks: list[dict] = []
        el_idx = 1

        for block in text_dict.get("blocks", []):
            if block.get("type") != 0:  # text blocks only
                continue

            lines_text: list[str] = []
            font_sizes: list[float] = []
            for line in block.get("lines", []):
                span_texts = []
                for span in line.get("spans", []):
                    st = span.get("text", "")
                    if st.strip():
                        span_texts.append(st)
                        if span.get("size"):
                            font_sizes.append(float(span["size"]))
                if span_texts:
                    lines_text.append("".join(span_texts).strip())

            full_text = "\n".join(t for t in lines_text if t).strip()
            if not full_text:
                continue

            b_rect = fitz.Rect(block["bbox"])
            # Ignore elements completely outside visible page cropbox
            if b_rect.x1 <= 0 or b_rect.y1 <= 0 or b_rect.x0 >= page_w or b_rect.y0 >= page_h:
                continue

            norm_bbox = _normalize_bbox(b_rect, page_w, page_h)
            avg_font = round(sum(font_sizes) / len(font_sizes), 1) if font_sizes else None

            if _is_cad_guide(full_text):
                cad_landmarks.append({"text": " ".join(full_text.split()), "bbox": norm_bbox.model_dump()})
                continue

            # Deduplicate identical stroked/curved display text at overlapping coordinates
            normalized_key = re.sub(r"\s+", " ", full_text).strip().lower()
            is_dup = False
            for prev in raw_elements:
                prev_key = re.sub(r"\s+", " ", prev.text).strip().lower()
                if prev_key == normalized_key and _boxes_overlap_strongly(prev.bbox, norm_bbox):
                    is_dup = True
                    break
            if is_dup:
                continue

            raw_elements.append(
                ArtworkElement(
                    id=f"txt_{el_idx:03d}",
                    panel="Unassigned",
                    category="OTHER",
                    kind="TEXT_VECTOR",
                    text=full_text,
                    bbox=norm_bbox,
                    font_size_pt=avg_font,
                    is_visible=True,
                )
            )
            el_idx += 1

        logger.info(
            "Extracted %d text elements and %d CAD landmarks from %s",
            len(raw_elements),
            len(cad_landmarks),
            pdf_path.name,
        )
        return ParsedPDFResult(
            artwork_filename=pdf_path.name,
            image_path=image_path,
            image_width_px=pix.width,
            image_height_px=pix.height,
            text_elements=raw_elements,
            cad_landmarks=cad_landmarks,
            ocg_names=ocg_names,
        )
    finally:
        doc.close()
