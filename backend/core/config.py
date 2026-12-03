"""
Runtime configuration, filesystem paths, and environment bootstrap helpers.
"""

from pathlib import Path
from backend.core.settings import settings

# --- Canonical Workspace Paths ---
BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = BACKEND_DIR.parent
DATA_DIR = PROJECT_ROOT / "data"
SAMPLES_DIR = DATA_DIR / "samples"
SESSIONS_DIR = DATA_DIR / "sessions"
LOGS_DIR = PROJECT_ROOT / "logs"

# --- Official Sample File Paths ---
SAMPLE_CARTON_PDF = SAMPLES_DIR / "DancingFish_Granola_Berry_US_Carton.pdf"
SAMPLE_SPEC_XLSX = SAMPLES_DIR / "DancingFish_Granola_BerryCrunch_US_Content_Sheet.xlsx"

SAMPLE_PRODUCT_EMAIL = (
    "Hi team, we are moving Berry Crunch from 480 g to 600 g from the next production run. "
    "We are also simplifying the recipe: the oil is now sunflower oil only, and we are "
    "replacing the honey with date syrup. Please remove the line \"Start tapping, swishing & "
    "shaking your tail fins!\" as marketing is replacing it with new copy \"Berry good mornings "
    "start with a splash of crunch\". The new barcode is coming from the GS1 team next week, "
    "so leave that empty for now."
)


def ensure_runtime_directories() -> None:
    """Create required runtime directories if they do not yet exist."""
    for directory in (DATA_DIR, SAMPLES_DIR, SESSIONS_DIR, LOGS_DIR):
        directory.mkdir(parents=True, exist_ok=True)


def get_active_vision_model() -> str:
    """Return configured vision model, falling back to GEMINI_MODEL."""
    return settings.GEMINI_VISION_MODEL.strip() or settings.GEMINI_MODEL


def is_gemini_configured() -> bool:
    """Check whether a non-empty Gemini API key is present."""
    return bool(settings.GEMINI_API_KEY and settings.GEMINI_API_KEY.strip())
