"""
Core Pydantic v2 data contracts for EskoForge (Single Source of Truth).
Matches docs/LLD.md Section 2.
"""

from typing import Any, Literal
from pydantic import BaseModel, Field, model_validator


ElementCategory = Literal[
    "NET_WEIGHT",
    "INGREDIENTS",
    "NUTRITION_FACTS",
    "NUTRITION_LOZENGE",
    "ALLERGENS",
    "MARKETING_COPY",
    "CLAIM_BADGE",
    "BARCODE",
    "BRAND_LOGO",
    "PRODUCT_NAME",
    "STORAGE_INFO",
    "MANUFACTURER",
    "OTHER",
]


class BBox(BaseModel):
    """Normalized 0..1000 coordinates relative to rendered page width & height."""

    x0: float = Field(..., description="Left X coordinate (0..1000)")
    y0: float = Field(..., description="Top Y coordinate (0..1000)")
    x1: float = Field(..., description="Right X coordinate (0..1000)")
    y1: float = Field(..., description="Bottom Y coordinate (0..1000)")

    @model_validator(mode="after")
    def normalize_bounds(self) -> "BBox":
        x0 = max(0.0, min(1000.0, float(self.x0)))
        y0 = max(0.0, min(1000.0, float(self.y0)))
        x1 = max(0.0, min(1000.0, float(self.x1)))
        y1 = max(0.0, min(1000.0, float(self.y1)))
        if x1 < x0:
            x0, x1 = x1, x0
        if y1 < y0:
            y0, y1 = y1, y0
        self.x0, self.y0, self.x1, self.y1 = (
            round(x0, 1),
            round(y0, 1),
            round(x1, 1),
            round(y1, 1),
        )
        return self


class ArtworkElement(BaseModel):
    """A single grounded textual or visual element on the packaging carton."""

    id: str
    panel: str = "Unknown Panel"
    category: ElementCategory = "OTHER"
    kind: Literal["TEXT_VECTOR", "VISUAL_GRAPHIC", "BARCODE"] = "TEXT_VECTOR"
    text: str
    bbox: BBox
    font_size_pt: float | None = None
    is_visible: bool = True


class SpecField(BaseModel):
    """A single parsed specification row/cell from the optional Excel Content Sheet."""

    key: str
    value: str
    cell_ref: str
    notes: str | None = None


class ArtworkTwin(BaseModel):
    """Unified structured digital twin of the packaging artwork + optional spec sheet."""

    artwork_filename: str
    image_width_px: int
    image_height_px: int
    panels: list[str] = Field(default_factory=list)
    elements: list[ArtworkElement] = Field(default_factory=list)
    spec_fields: list[SpecField] = Field(default_factory=list)
    hidden_layers_filtered: list[str] = Field(default_factory=list)
    cad_guides_detected: list[str] = Field(default_factory=list)


class RevisionRow(BaseModel):
    """
    One actionable revision row in the agency brief.
    Includes the exact 6 required columns from Esko Problem 1 + grounding/review metadata.
    """

    id: str
    # --- Exact 6 Required Columns ---
    element: str
    current_value: str
    new_value: str
    location_on_artwork: str
    reason_for_change: str
    source: str
    # --- Grounding & Review Metadata ---
    change_type: Literal["EXPLICIT", "CASCADING"] = "EXPLICIT"
    status: Literal["READY", "NEEDS_INPUT", "CONFLICT"] = "READY"
    review_decision: Literal["PENDING", "ACCEPTED", "EDITED", "REJECTED"] = "PENDING"
    bbox: BBox | None = None
    panel: str = "Unknown Panel"
    element_id: str | None = None
    related_question_ids: list[str] = Field(default_factory=list)
    confidence: Literal["HIGH", "MEDIUM", "LOW"] = "HIGH"


class FollowUpQuestion(BaseModel):
    """A conflict or missing-information question requiring brand manager input."""

    id: str
    question_type: Literal["CONFLICT", "MISSING_INFO", "CONFIRMATION"]
    severity: Literal["HIGH", "MEDIUM", "LOW"] = "HIGH"
    title: str
    explanation: str
    quick_options: list[str] = Field(default_factory=list)
    related_row_ids: list[str] = Field(default_factory=list)
    status: Literal["OPEN", "ANSWERED"] = "OPEN"
    user_answer: str | None = None


class LockedElement(BaseModel):
    """An element the design agency must explicitly NOT modify."""

    id: str
    element: str
    panel: str
    reason_locked: str
    bbox: BBox | None = None
    element_id: str | None = None


class DeterministicFinding(BaseModel):
    """A deterministic conflict or domino link discovered before LLM reasoning."""

    kind: Literal["MATH_CONFLICT", "SPEC_MISMATCH", "DOMINO_TRIGGER"]
    title: str
    detail: str
    evidence: str


class SessionState(BaseModel):
    """Complete persisted session state for the Live Split-Screen Workbench."""

    session_id: str
    created_at: str
    email_text: str
    artwork: ArtworkTwin
    rows: list[RevisionRow] = Field(default_factory=list)
    questions: list[FollowUpQuestion] = Field(default_factory=list)
    locked_elements: list[LockedElement] = Field(default_factory=list)
    deterministic_findings: list[DeterministicFinding] = Field(default_factory=list)
    summary_stats: dict[str, Any] = Field(default_factory=dict)

    def recompute_stats(self) -> None:
        self.summary_stats = {
            "total_rows": len(self.rows),
            "explicit_count": sum(1 for r in self.rows if r.change_type == "EXPLICIT"),
            "cascading_count": sum(1 for r in self.rows if r.change_type == "CASCADING"),
            "conflict_rows": sum(1 for r in self.rows if r.status == "CONFLICT"),
            "needs_input_rows": sum(1 for r in self.rows if r.status == "NEEDS_INPUT"),
            "open_questions": sum(1 for q in self.questions if q.status == "OPEN"),
            "answered_questions": sum(1 for q in self.questions if q.status == "ANSWERED"),
            "accepted_count": sum(1 for r in self.rows if r.review_decision == "ACCEPTED"),
            "edited_count": sum(1 for r in self.rows if r.review_decision == "EDITED"),
            "rejected_count": sum(1 for r in self.rows if r.review_decision == "REJECTED"),
            "pending_count": sum(1 for r in self.rows if r.review_decision == "PENDING"),
            "locked_count": len(self.locked_elements),
        }


# --- API Request / Response Payloads ---


class AnswerQuestionRequest(BaseModel):
    answer: str = Field(..., min_length=1, max_length=2000)


class RowReviewRequest(BaseModel):
    review_decision: Literal["PENDING", "ACCEPTED", "EDITED", "REJECTED"]
    element: str | None = None
    current_value: str | None = None
    new_value: str | None = None
    location_on_artwork: str | None = None
    reason_for_change: str | None = None
    source: str | None = None


class ChatFollowUpRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    row_id: str | None = None


class ChatFollowUpResponse(BaseModel):
    reply: str
    referenced_row_ids: list[str] = Field(default_factory=list)
