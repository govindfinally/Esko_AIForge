"""
Exports finalized Packaging Revision Brief in Markdown, CSV, or JSON format.
Includes ONLY non-rejected rows (Accepted / Edited / Pending) + Do Not Change manifest.
"""

import csv
import io
from backend.models.schemas import SessionState


def export_markdown(state: SessionState) -> str:
    active_rows = [r for r in state.rows if r.review_decision != "REJECTED"]
    lines = [
        f"# Packaging Artwork Revision Brief — {state.artwork.artwork_filename}",
        "",
        f"- **Session ID:** `{state.session_id}`",
        f"- **Generated:** {state.created_at}",
        f"- **Approved / Active Changes:** {len(active_rows)} (Rejected excluded: {len(state.rows) - len(active_rows)})",
        "",
        "## 1. Requested Artwork Changes",
        "",
        "| Element | Current value on artwork | New value | Location on artwork | Reason for change | Source | Status |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
    ]

    def _esc(val: str) -> str:
        return " ".join(val.replace("|", "\\|").splitlines()).strip()

    for r in active_rows:
        lines.append(
            f"| {_esc(r.element)} | {_esc(r.current_value)} | {_esc(r.new_value)} | "
            f"{_esc(r.location_on_artwork)} | {_esc(r.reason_for_change)} | "
            f"{_esc(r.source)} | {r.review_decision} ({r.change_type}) |"
        )

    lines.extend(["", "## 2. Elements the Designer MUST NOT Change", ""])
    for lock in state.locked_elements:
        lines.append(f"- **{lock.element}** (*{lock.panel}*): {lock.reason_locked}")

    if state.questions:
        lines.extend(["", "## 3. Resolved Clarifications & Open Questions", ""])
        for q in state.questions:
            ans = q.user_answer if q.user_answer else "*Pending brand manager answer*"
            lines.append(f"- **[{q.status}] {q.title}:** {ans}")

    return "\n".join(lines) + "\n"


def export_csv(state: SessionState) -> str:
    active_rows = [r for r in state.rows if r.review_decision != "REJECTED"]
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "Element",
            "Current value on artwork",
            "New value",
            "Location on artwork",
            "Reason for change",
            "Source",
            "Change Type",
            "Review Decision",
        ]
    )
    for r in active_rows:
        writer.writerow(
            [
                r.element,
                r.current_value,
                r.new_value,
                r.location_on_artwork,
                r.reason_for_change,
                r.source,
                r.change_type,
                r.review_decision,
            ]
        )

    if state.locked_elements:
        writer.writerow([])
        writer.writerow(
            [
                "DO NOT CHANGE (LOCKED ELEMENTS)",
                "Current value on artwork",
                "Instruction",
                "Location on artwork",
                "Reason locked",
                "Guardrail",
                "Change Type",
                "Review Decision",
            ]
        )
        for lock in state.locked_elements:
            writer.writerow(
                [
                    lock.element,
                    lock.element,
                    "DO NOT CHANGE",
                    lock.panel,
                    lock.reason_locked,
                    "Locked Guardrail",
                    "LOCKED",
                    "DO_NOT_CHANGE",
                ]
            )
    return buf.getvalue()
