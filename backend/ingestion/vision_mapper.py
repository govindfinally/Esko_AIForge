"""
Gemini Multimodal Vision Mapper (Call #1 in LLD) — Optimized for speed & accuracy.

Key optimizations:
  1. Sends a resized 1400px JPEG (~250-350 KB) to Gemini Vision instead of a 3590x3004 PNG
     (frontend still displays the full 200 DPI PNG!).
  2. Uses a lean schema: asks Vision ONLY for:
     - Distinct panel names & normalized bounding boxes
     - `hidden_text_ids` (ONLY text blocks invisible/occluded on the rendered carton)
     - `visual_only_elements` (barcodes, badges/seals, logos, hero imagery)
     instead of echoing all 94+ text blocks back as JSON.
  3. Deterministically assigns panel & semantic category to every PyMuPDF text block in Python
     using spatial overlap with Vision panels + keyword heuristics.
"""

import io
import json
from typing import Literal
from PIL import Image
from pydantic import BaseModel, Field

from backend.core.config import get_active_vision_model
from backend.core.logger import get_logger
from backend.core.resilience import run_with_timeout_and_retry
from backend.core.settings import settings
from backend.ingestion.pdf_parser import ParsedPDFResult
from backend.models.schemas import (
    ArtworkElement,
    ArtworkTwin,
    BBox,
    ElementCategory,
    SpecField,
)

logger = get_logger("ingestion.vision_mapper")


class _PanelRegion(BaseModel):
    name: str = Field(..., description="e.g. 'Front Panel (PDP)', 'Back Panel', 'Left Panel (Nutrition)', 'Back Top Flap', 'Front Top Flap'")
    bbox: BBox


class _HiddenTextItem(BaseModel):
    id: str = Field(..., description="Exact ID of a PDF text block that is NOT visible on the rendered carton image")
    reason: str = Field(..., description="Brief reason (e.g. 'Hidden UK Typical Values per 100g layer')")


class _VisualGraphicItem(BaseModel):
    panel: str
    category: ElementCategory
    kind: Literal["VISUAL_GRAPHIC", "BARCODE"]
    text: str = Field(..., description="Exact visible text/digits or clear description (e.g. 'UPC-A Barcode: 1 20000 00003 4', 'Badge: NO ADDED SUGAR')")
    bbox: BBox


class _VisionMappingOutput(BaseModel):
    panel_regions: list[_PanelRegion] = Field(default_factory=list)
    hidden_text_blocks: list[_HiddenTextItem] = Field(
        default_factory=list,
        description="ONLY text blocks from the input list that are completely invisible/occluded on the rendered image.",
    )
    visual_only_elements: list[_VisualGraphicItem] = Field(
        default_factory=list,
        description="Barcodes, certification badges/seals, brand logos, and hero imagery NOT in text blocks.",
    )


def _assign_panel_by_overlap(bbox: BBox, regions: list[_PanelRegion]) -> str:
    if not regions:
        return "Carton"
    cx = (bbox.x0 + bbox.x1) / 2.0
    cy = (bbox.y0 + bbox.y1) / 2.0
    for reg in regions:
        if reg.bbox.x0 <= cx <= reg.bbox.x1 and reg.bbox.y0 <= cy <= reg.bbox.y1:
            return reg.name
    # Fallback: nearest region center
    best = min(
        regions,
        key=lambda r: ((cx - (r.bbox.x0 + r.bbox.x1) / 2.0) ** 2 + (cy - (r.bbox.y0 + r.bbox.y1) / 2.0) ** 2),
    )
    return best.name


def _infer_category(text: str) -> ElementCategory:
    t = text.lower()
    if "ingredients:" in t or "wholegrain oat" in t or "sunflower" in t or "honey (" in t:
        return "INGREDIENTS"
    if "allergen" in t or "may contain" in t:
        return "ALLERGENS"
    if "nutrition facts" in t or "servings per container" in t or "serving size" in t or "calories" in t or "daily value" in t:
        return "NUTRITION_FACTS"
    if any(u in t for u in ("480g", "600g", "net wt", "net weight")) and len(t) < 30:
        return "NET_WEIGHT"
    if "store in a cool" in t or "best before" in t:
        return "STORAGE_INFO"
    if "produced by" in t or "dancing fish granola co" in t:
        return "MANUFACTURER"
    if any(c in t for c in ("tail fins", "suitable for vegans", "certified organic", "gmo free")):
        return "MARKETING_COPY"
    if any(b in t for b in ("usda organic", "no added sugar", "oven baked", "certified vegan")):
        return "CLAIM_BADGE"
    if "granola" in t or "berry crunch" in t:
        return "PRODUCT_NAME"
    return "OTHER"


async def build_artwork_twin(
    parsed_pdf: ParsedPDFResult,
    spec_fields: list[SpecField] | None = None,
) -> ArtworkTwin:
    """Run Gemini Vision Call #1 to unify deterministic PDF text + visual packaging elements."""
    from google import genai
    from google.genai import types

    model_name = get_active_vision_model()
    client = genai.Client(api_key=settings.GEMINI_API_KEY)

    condensed_blocks = [
        {"id": el.id, "text": " ".join(el.text.split())[:160], "bbox": el.bbox.model_dump()}
        for el in parsed_pdf.text_elements
    ]

    prompt = f"""You are a senior Esko packaging pre-press artwork analyst.
Inspect the attached carton dieline image along with the CAD panel landmarks and extracted PDF text blocks below.

Return strict JSON with:
1. `panel_regions`: The main packaging panels visible on the dieline with their normalized 0..1000 bounding boxes (e.g. "Front Panel (PDP)", "Back Panel", "Left Panel (Nutrition)", "Right Panel", "Back Top Flap", "Front Top Flap", "Bottom Panel").
2. `hidden_text_blocks`: ONLY list IDs of extracted PDF text blocks that are completely INVISIBLE / occluded on the rendered image (e.g. a hidden UK "Typical Values per 100g" nutrition table). Do NOT list visible text blocks here!
3. `visual_only_elements`: Important visual items NOT in the text blocks (or vector graphics):
   - Barcodes with exact visible digits (e.g. "UPC-A Barcode: 1 20000 00003 4")
   - Claim & certification badges/seals ("NO ADDED SUGAR", "OVEN BAKED", "GMO FREE", "USDA ORGANIC", "CERTIFIED VEGAN (VEGAN.ORG)", "CARDBOARD PACKAGING RECYCLABLE")
   - Brand logos & hero photography ("Dancing Fish Brand Logo", "Granola Bowl Photography", "PACKAGING POWERED BY esko")

CAD PANEL LANDMARKS:
{json.dumps(parsed_pdf.cad_landmarks, ensure_ascii=False)}

EXTRACTED PDF TEXT BLOCKS:
{json.dumps(condensed_blocks, ensure_ascii=False)}
"""

    # Downscale to max 1400px JPEG in memory for fast Vision upload & inference
    img = Image.open(parsed_pdf.image_path)
    try:
        img.thumbnail((1400, 1400))
        buf = io.BytesIO()
        img.convert("RGB").save(buf, format="JPEG", quality=85)
        jpeg_bytes = buf.getvalue()
    finally:
        img.close()

    image_part = types.Part.from_bytes(data=jpeg_bytes, mime_type="image/jpeg")

    async def _call_vision() -> _VisionMappingOutput:
        response = await client.aio.models.generate_content(
            model=model_name,
            contents=[image_part, prompt],
            config=types.GenerateContentConfig(
                temperature=settings.GEMINI_TEMPERATURE,
                response_mime_type="application/json",
                response_schema=_VisionMappingOutput,
            ),
        )
        return _VisionMappingOutput.model_validate_json(response.text)

    vision_out = await run_with_timeout_and_retry("gemini_vision_mapper", _call_vision)

    hidden_map = {h.id: h.reason for h in vision_out.hidden_text_blocks}
    final_elements: list[ArtworkElement] = []
    hidden_layers: list[str] = []

    for el in parsed_pdf.text_elements:
        if el.id in hidden_map:
            el.is_visible = False
            snippet = " ".join(el.text.split())[:80]
            hidden_layers.append(f"{el.id}: '{snippet}...' ({hidden_map[el.id]})")
            continue
        el.panel = _assign_panel_by_overlap(el.bbox, vision_out.panel_regions)
        el.category = _infer_category(el.text)
        final_elements.append(el)

    for idx, vis in enumerate(vision_out.visual_only_elements, start=1):
        final_elements.append(
            ArtworkElement(
                id=f"vis_{idx:03d}",
                panel=vis.panel,
                category=vis.category,
                kind=vis.kind,
                text=vis.text,
                bbox=vis.bbox,
                font_size_pt=None,
                is_visible=True,
            )
        )

    panel_names = [r.name for r in vision_out.panel_regions] or sorted({e.panel for e in final_elements})
    logger.info(
        "ArtworkTwin built: %d visible elements (%d text + %d visual), %d hidden layers filtered",
        len(final_elements),
        sum(1 for e in final_elements if e.kind == "TEXT_VECTOR"),
        sum(1 for e in final_elements if e.kind != "TEXT_VECTOR"),
        len(hidden_layers),
    )

    return ArtworkTwin(
        artwork_filename=parsed_pdf.artwork_filename,
        image_width_px=parsed_pdf.image_width_px,
        image_height_px=parsed_pdf.image_height_px,
        panels=panel_names,
        elements=final_elements,
        spec_fields=spec_fields or [],
        hidden_layers_filtered=hidden_layers,
        cad_guides_detected=[lm["text"] for lm in parsed_pdf.cad_landmarks],
    )
