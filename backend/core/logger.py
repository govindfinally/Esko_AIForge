"""
Centralized structured logging for every EskoForge backend module.

Writes to:
  - Console (clean, timestamped output)
  - logs/app.log      (all INFO+ logs across modules, rotating)
  - logs/error.log    (WARNING+ errors with tracebacks, rotating)
  - logs/ai_calls.log (dedicated trace of Gemini API latency, retries, timeouts, token usage)
"""

from contextvars import ContextVar
import logging
from logging.handlers import RotatingFileHandler
import sys

from backend.core.config import LOGS_DIR, ensure_runtime_directories
from backend.core.settings import settings

# Context variable so every log line inside a request/session automatically carries session_id
_session_id_ctx: ContextVar[str] = ContextVar("session_id", default="-")
_LOGGING_INITIALIZED = False


def set_log_session_id(session_id: str) -> None:
    """Bind a session/request ID to all subsequent log entries in the current async task."""
    _session_id_ctx.set(session_id or "-")


def clear_log_session_id() -> None:
    """Reset session/request ID context."""
    _session_id_ctx.set("-")


class SessionContextFilter(logging.Filter):
    """Injects `session_id` into every LogRecord."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.session_id = _session_id_ctx.get()
        return True


def setup_logging() -> None:
    """Initialize root & AI-specific rotating file + console loggers once."""
    global _LOGGING_INITIALIZED
    if _LOGGING_INITIALIZED:
        return

    ensure_runtime_directories()

    level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)
    log_format = (
        "%(asctime)s | %(levelname)-8s | sid=%(session_id)s | "
        "%(name)s:%(lineno)d | %(message)s"
    )
    formatter = logging.Formatter(log_format, datefmt="%Y-%m-%d %H:%M:%S")
    ctx_filter = SessionContextFilter()

    root_logger = logging.getLogger("eskoforge")
    root_logger.setLevel(level)
    root_logger.propagate = False

    # 1. Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    console_handler.addFilter(ctx_filter)
    root_logger.addHandler(console_handler)

    # 2. Rotating app.log (INFO+)
    app_file_handler = RotatingFileHandler(
        LOGS_DIR / "app.log",
        maxBytes=settings.LOG_MAX_BYTES,
        backupCount=settings.LOG_BACKUP_COUNT,
        encoding="utf-8",
    )
    app_file_handler.setLevel(level)
    app_file_handler.setFormatter(formatter)
    app_file_handler.addFilter(ctx_filter)
    root_logger.addHandler(app_file_handler)

    # 3. Rotating error.log (WARNING+)
    err_file_handler = RotatingFileHandler(
        LOGS_DIR / "error.log",
        maxBytes=settings.LOG_MAX_BYTES,
        backupCount=settings.LOG_BACKUP_COUNT,
        encoding="utf-8",
    )
    err_file_handler.setLevel(logging.WARNING)
    err_file_handler.setFormatter(formatter)
    err_file_handler.addFilter(ctx_filter)
    root_logger.addHandler(err_file_handler)

    # 4. Dedicated AI calls logger (logs/ai_calls.log)
    ai_logger = logging.getLogger("eskoforge.ai")
    ai_file_handler = RotatingFileHandler(
        LOGS_DIR / "ai_calls.log",
        maxBytes=settings.LOG_MAX_BYTES,
        backupCount=settings.LOG_BACKUP_COUNT,
        encoding="utf-8",
    )
    ai_file_handler.setLevel(logging.INFO)
    ai_file_handler.setFormatter(formatter)
    ai_file_handler.addFilter(ctx_filter)
    ai_logger.addHandler(ai_file_handler)

    _LOGGING_INITIALIZED = True


def get_logger(module_name: str) -> logging.Logger:
    """Return a module-scoped logger under the `eskoforge` namespace."""
    setup_logging()
    name = module_name if module_name.startswith("eskoforge") else f"eskoforge.{module_name}"
    return logging.getLogger(name)
