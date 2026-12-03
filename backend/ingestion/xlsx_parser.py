"""
Deterministic Excel Content Sheet (.xlsx) parser using openpyxl.
Extracts structured key-value product specifications + exact cell coordinates (e.g., B26, E12).
"""

from pathlib import Path
import openpyxl

from backend.core.logger import get_logger
from backend.models.schemas import SpecField

logger = get_logger("ingestion.xlsx_parser")


def _clean(val) -> str:
    if val is None:
        return ""
    return " ".join(str(val).split()).strip()


def parse_spec_xlsx(xlsx_path: Path) -> list[SpecField]:
    """Parse an Esko-style Product Content Sheet Excel file into SpecField entries."""
    logger.info("Parsing Excel specification sheet: %s", xlsx_path.name)
    wb = openpyxl.load_workbook(str(xlsx_path), data_only=True, read_only=True)
    fields: list[SpecField] = []

    try:
        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            for row in ws.iter_rows():
                cells = [(c.coordinate, _clean(c.value)) for c in row if _clean(c.value)]
                if not cells:
                    continue

                # Handle standard 2-column or 3-column (Key | Value | Notes) rows,
                # as well as dual-side rows like (A: Key1 | B: Val1 | D: Key2 | E: Val2 | F: Notes2)
                if len(cells) == 1:
                    continue  # Section header (e.g. "Product Overview")

                # Heuristic: pair adjacent key-value entries cleanly
                idx = 0
                while idx < len(cells) - 1:
                    k_ref, k_val = cells[idx]
                    v_ref, v_val = cells[idx + 1]

                    # Skip table header rows
                    if k_val.lower() in {"field", "nutrient composition"} and v_val.lower() in {
                        "english (us)",
                        "250g",
                    }:
                        break

                    # Check if the 3rd adjacent cell looks like a note (long sentence or after value)
                    note_val: str | None = None
                    step = 2
                    if idx + 2 < len(cells):
                        n_ref, n_text = cells[idx + 2]
                        # If next cell is a note (not another short key followed by a value)
                        if len(n_text) > 35 or (idx + 3 >= len(cells)):
                            note_val = n_text
                            step = 3

                    fields.append(
                        SpecField(
                            key=k_val,
                            value=v_val,
                            cell_ref=v_ref,
                            notes=note_val,
                        )
                    )
                    idx += step

        logger.info("Extracted %d specification fields from %s", len(fields), xlsx_path.name)
        return fields
    finally:
        wb.close()
