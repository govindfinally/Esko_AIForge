"""
Deterministic Packaging Dependency Graph (Domino Graph) + Math & Spec Validators.

This module runs BEFORE Gemini Call #2 so critical packaging domino links,
weight/serving math contradictions, and artwork-vs-spec discrepancies are
guaranteed to be surfaced deterministically (zero reliance on LLM luck).
"""

import re
from backend.core.logger import get_logger
from backend.models.schemas import ArtworkTwin, DeterministicFinding

logger = get_logger("reasoning.domino_graph")

# General-purpose Packaging Dependency Graph (reusable across ANY CPG/food pack)
DOMINO_GRAPH: dict[str, list[str]] = {
    "NET_WEIGHT": ["NET_WEIGHT", "NUTRITION_FACTS", "NUTRITION_LOZENGE", "BARCODE"],
    "INGREDIENT_SWAP": [
        "INGREDIENTS",
        "NUTRITION_FACTS",
        "NUTRITION_LOZENGE",
        "CLAIM_BADGE",
        "ALLERGENS",
    ],
    "MARKETING_COPY": ["MARKETING_COPY", "CLAIM_BADGE"],
    "BARCODE": ["BARCODE"],
    "BRANDING": ["BRAND_LOGO", "PRODUCT_NAME"],
}

_TRIGGER_KEYWORDS: dict[str, tuple[str, ...]] = {
    "NET_WEIGHT": (
        "gram", "g ", " g", "kg", "oz", "lb", "ml", "weight", "pack size", "net weight", "from 480", "to 600",
    ),
    "INGREDIENT_SWAP": (
        "recipe", "ingredient", "oil", "sunflower", "rapeseed", "honey", "syrup", "date",
        "sugar", "replace", "replacing", "swap", "remove", "milk", "nut", "allergen", "vegan",
    ),
    "MARKETING_COPY": (
        "copy", "tagline", "slogan", "line", "marketing", "remove the line", "replace with",
    ),
    "BARCODE": ("barcode", "gs1", "upc", "ean", "gtin"),
}


def detect_email_triggers(email_text: str) -> list[str]:
    """Identify which Packaging Domino categories are triggered by the product email."""
    lower = f" {email_text.lower()} "
    triggered: list[str] = []
    for category, keywords in _TRIGGER_KEYWORDS.items():
        if any(kw in lower for kw in keywords):
            triggered.append(category)
    logger.info("Domino Graph triggered categories: %s", triggered)
    return triggered


def get_domino_linked_categories(triggered: list[str]) -> list[str]:
    """Traverse DOMINO_GRAPH to collect all downstream artwork categories to inspect."""
    linked: list[str] = []
    for trig in triggered:
        for cat in DOMINO_GRAPH.get(trig, []):
            if cat not in linked:
                linked.append(cat)
    return linked


def run_deterministic_checks(
    email_text: str,
    artwork: ArtworkTwin,
) -> tuple[list[str], list[DeterministicFinding]]:
    """
    Run deterministic Packaging Domino traversal + math + Excel spec checks.
    Returns `(linked_element_categories, deterministic_findings)`.
    """
    triggered = detect_email_triggers(email_text)
    linked_categories = get_domino_linked_categories(triggered)
    findings: list[DeterministicFinding] = []

    if triggered:
        findings.append(
            DeterministicFinding(
                kind="DOMINO_TRIGGER",
                title="Packaging Dependency Graph Activated",
                detail=(
                    f"Email triggers {triggered} propagate to artwork element categories: "
                    f"{linked_categories}."
                ),
                evidence=f"DOMINO_GRAPH traversal from {triggered}",
            )
        )

    # Combine all visible text for deterministic math/spec pattern checks
    visible_text = "\n".join(el.text for el in artwork.elements if el.is_visible)

    # 1. Deterministic Net Weight vs. Nutrition Facts Servings Math Check
    weight_match = re.search(r"\b(\d{2,4})\s*g\b", visible_text, re.I)
    servings_match = re.search(r"(\d+(?:\.\d+)?)\s*servings?\s*per\s*container", visible_text, re.I)
    serving_size_match = re.search(r"serving\s*size\s*[:\-]?\s*(\d+(?:\.\d+)?)\s*(g|ml|oz)?", visible_text, re.I)

    if weight_match and servings_match and serving_size_match:
        pack_g = float(weight_match.group(1))
        servings = float(servings_match.group(1))
        serv_val = float(serving_size_match.group(1))
        serv_unit = (serving_size_match.group(2) or "").strip()
        implied_total = servings * serv_val

        unit_note = "" if serv_unit else " (also missing unit 'g' after serving size!)"
        if pack_g > 0 and abs(implied_total - pack_g) / pack_g > 0.05:
            findings.append(
                DeterministicFinding(
                    kind="MATH_CONFLICT",
                    title="Nutrition Servings Math Mismatch on Current Artwork",
                    detail=(
                        f"Artwork declares net weight {int(pack_g)}g, but Nutrition Facts states "
                        f"{servings:g} servings x {serv_val:g}{serv_unit or ''} = {implied_total:g}g"
                        f"{unit_note}. Changing pack weight requires resolving both serving size and servings count."
                    ),
                    evidence=f"Artwork weight={int(pack_g)}g vs {servings:g} servings x {serv_val:g}",
                )
            )

    # 2. Deterministic Artwork vs. Optional Excel Spec Cross-Checks
    if artwork.spec_fields:
        # 2a. Ingredient percentage comparison (e.g. Honey 1% on artwork vs Honey 9% in Excel)
        art_pcts = {
            m.group(1).strip().lower(): m.group(2)
            for m in re.finditer(r"\b([A-Za-z][A-Za-z\s]{2,20})\s*\((\d+(?:\.\d+)?%)\)", visible_text)
        }
        for sf in artwork.spec_fields:
            if "ingredient" in sf.key.lower() or "sweetener" in sf.key.lower():
                for m in re.finditer(r"\b([A-Za-z][A-Za-z\s]{2,20})\s*\(?(\d+(?:\.\d+)?%)\)?", sf.value):
                    ing_name = m.group(1).strip().lower()
                    spec_pct = m.group(2)
                    # Match last word (e.g. "honey")
                    short_name = ing_name.split()[-1]
                    for art_k, art_pct in art_pcts.items():
                        if short_name in art_k and art_pct != spec_pct:
                            findings.append(
                                DeterministicFinding(
                                    kind="SPEC_MISMATCH",
                                    title=f"Ingredient Percentage Clash ({short_name.title()})",
                                    detail=(
                                        f"Current artwork prints '{art_k.title()} ({art_pct})', "
                                        f"whereas Content Sheet cell {sf.cell_ref} lists '{spec_pct}'."
                                    ),
                                    evidence=f"Artwork: {art_pct} vs XLSX {sf.cell_ref}: {spec_pct}",
                                )
                            )

            # 2b. Barcode digits comparison
            if any(k in sf.key.lower() for k in ("upc", "barcode", "gtin", "ean")):
                spec_digits = re.sub(r"\D", "", sf.value)
                if len(spec_digits) >= 8:
                    for el in artwork.elements:
                        if el.category == "BARCODE" or "barcode" in el.text.lower() or "upc" in el.text.lower():
                            art_digits = re.sub(r"\D", "", el.text)
                            if len(art_digits) >= 8 and art_digits != spec_digits:
                                findings.append(
                                    DeterministicFinding(
                                        kind="SPEC_MISMATCH",
                                        title="Barcode Number Mismatch (Artwork vs. Spec Sheet)",
                                        detail=(
                                            f"Artwork barcode reads '{art_digits}' while Content Sheet "
                                            f"cell {sf.cell_ref} lists '{sf.value}'."
                                        ),
                                        evidence=f"Artwork {el.id}: {art_digits} vs XLSX {sf.cell_ref}: {sf.value}",
                                    )
                                )

    logger.info("Deterministic checks produced %d findings", len(findings))
    return linked_categories, findings
