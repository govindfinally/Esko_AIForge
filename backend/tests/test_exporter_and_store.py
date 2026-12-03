"""Pytest suite for SessionState stats, Session Store persistence, and Markdown/CSV exporters."""

from backend.exporters.brief_exporter import export_csv, export_markdown
from backend.models.schemas import (
    ArtworkTwin,
    FollowUpQuestion,
    LockedElement,
    RevisionRow,
    SessionState,
)


def _sample_state() -> SessionState:
    state = SessionState(
        session_id="test-sess-01",
        created_at="2026-12-02T21:00:00Z",
        email_text="Move 480g to 600g",
        artwork=ArtworkTwin(
            artwork_filename="Berry_Carton.pdf",
            image_width_px=3590,
            image_height_px=3004,
        ),
        rows=[
            RevisionRow(
                id="row_01",
                element="Net Weight",
                current_value="480g",
                new_value="600g",
                location_on_artwork="Back Panel — Bottom Left",
                reason_for_change="Pack size increase",
                source='Email: "from 480 g to 600 g"',
                change_type="EXPLICIT",
                status="READY",
                review_decision="ACCEPTED",
                panel="Back Panel",
            ),
            RevisionRow(
                id="row_02",
                element="Rejected Demo Row",
                current_value="Old",
                new_value="New",
                location_on_artwork="Front Panel",
                reason_for_change="Should be excluded from export",
                source="Email",
                change_type="CASCADING",
                status="READY",
                review_decision="REJECTED",
                panel="Front Panel",
            ),
        ],
        questions=[
            FollowUpQuestion(
                id="q_01",
                question_type="CONFLICT",
                title="Servings math clash",
                explanation="8 x 85 != 600g",
                quick_options=["10 x 60g", "8 x 75g"],
                related_row_ids=["row_01"],
                status="ANSWERED",
                user_answer="10 x 60g",
            )
        ],
        locked_elements=[
            LockedElement(
                id="lock_01",
                element="Dancing Fish Logo",
                panel="Front Top Flap",
                reason_locked="Brand identity unchanged",
            )
        ],
    )
    state.recompute_stats()
    return state


def test_session_stats_and_exporters_exclude_rejected_rows() -> None:
    state = _sample_state()
    assert state.summary_stats["total_rows"] == 2
    assert state.summary_stats["accepted_count"] == 1
    assert state.summary_stats["rejected_count"] == 1
    assert state.summary_stats["locked_count"] == 1

    md = export_markdown(state)
    assert "Net Weight" in md
    assert "Dancing Fish Logo" in md
    assert "Rejected Demo Row" not in md

    csv_out = export_csv(state)
    assert "600g" in csv_out
    assert "Rejected Demo Row" not in csv_out
    assert "DO NOT CHANGE (LOCKED ELEMENTS)" in csv_out
    assert "Dancing Fish Logo" in csv_out
