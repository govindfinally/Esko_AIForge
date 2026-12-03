"""
Local JSON file session persistence (`data/sessions/{session_id}/state.json`).
Zero database setup overhead, instant reload, survives demo restarts cleanly.
"""

from pathlib import Path
from backend.core.config import SESSIONS_DIR, ensure_runtime_directories
from backend.core.logger import get_logger
from backend.models.schemas import SessionState

logger = get_logger("state.session_store")


def get_session_dir(session_id: str) -> Path:
    ensure_runtime_directories()
    d = SESSIONS_DIR / session_id
    d.mkdir(parents=True, exist_ok=True)
    return d


def get_session_image_path(session_id: str) -> Path:
    return get_session_dir(session_id) / "carton.png"


def save_session(state: SessionState) -> None:
    state.recompute_stats()
    path = get_session_dir(state.session_id) / "state.json"
    path.write_text(state.model_dump_json(indent=2), encoding="utf-8")
    logger.info("Saved session state -> %s", path)


def load_session(session_id: str) -> SessionState | None:
    path = SESSIONS_DIR / session_id / "state.json"
    if not path.exists():
        return None
    return SessionState.model_validate_json(path.read_text(encoding="utf-8"))
