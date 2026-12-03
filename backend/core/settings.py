"""
Pydantic-backed environment settings for EskoForge backend.
Loads values from backend/.env (if present) with safe defaults.
"""

import json
from pathlib import Path
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables / .env file."""

    model_config = SettingsConfigDict(
        env_file=str(Path(__file__).resolve().parents[1] / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- App Metadata ---
    APP_NAME: str = "EskoForge AI Revision Brief Studio"
    APP_VERSION: str = "0.1.0"
    ENV: str = Field(default="development", description="development | production")
    DEBUG: bool = True
    HOST: str = "127.0.0.1"
    PORT: int = 8000
    CORS_ORIGINS: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173",
        description="Comma-separated, '*', or JSON list of allowed CORS origins",
    )

    @property
    def cors_origins_list(self) -> list[str]:
        raw = (self.CORS_ORIGINS or "").strip()
        if not raw:
            return ["*"]
        if raw.startswith("["):
            try:
                parsed = json.loads(raw)
                if isinstance(parsed, list):
                    return [str(x).strip() for x in parsed if str(x).strip()]
            except json.JSONDecodeError:
                pass
        return [item.strip().strip('"').strip("'") for item in raw.split(",") if item.strip()]

    # --- Google Gemini API (google-genai SDK) ---
    GEMINI_API_KEY: str = Field(default="", description="Google AI Studio / Gemini API key")
    GEMINI_MODEL: str = Field(
        default="gemini-2.5-flash",
        description="Default Gemini multimodal/reasoning model ID (override in .env)",
    )
    GEMINI_VISION_MODEL: str = Field(
        default="",
        description="Optional dedicated vision model ID; falls back to GEMINI_MODEL if blank",
    )
    GEMINI_TEMPERATURE: float = 0.1

    @field_validator("GEMINI_MODEL", "GEMINI_VISION_MODEL", mode="before")
    @classmethod
    def clean_model_id(cls, v: str) -> str:
        if not isinstance(v, str):
            return v
        cleaned = v.strip().strip('"').strip("'")
        # Auto-heal if another ENV_VAR= got glued onto the same line
        if "=" in cleaned:
            cleaned = cleaned.split("=")[0]
            for prefix in ("GEMINI_", "LLM_", "SSE_", "LOG_", "PDF_"):
                if prefix in cleaned:
                    cleaned = cleaned.split(prefix)[0]
        if cleaned.startswith("models/"):
            cleaned = cleaned[len("models/"):]
        return cleaned.strip()

    # --- Timeouts & Network Resilience (seconds) ---
    LLM_REQUEST_TIMEOUT_SEC: float = 120.0       # Hard timeout per Gemini API call
    LLM_MAX_RETRIES: int = 3                     # Retries on transient network / 429 / 503
    LLM_RETRY_BASE_DELAY_SEC: float = 1.5        # Exponential backoff base delay
    LLM_RETRY_MAX_DELAY_SEC: float = 12.0        # Cap backoff delay

    # --- SSE (Server-Sent Events) Session Protection ---
    SSE_SESSION_TIMEOUT_SEC: float = 240.0       # Max lifetime of a single SSE stream
    SSE_HEARTBEAT_INTERVAL_SEC: float = 10.0     # Keep-alive ping interval to detect dead sockets
    SSE_IDLE_TIMEOUT_SEC: float = 130.0          # Abort stream if producer stalls with no events

    # --- PDF Rendering & Upload Guardrails ---
    PDF_RENDER_DPI: int = 200
    MAX_UPLOAD_SIZE_MB: int = 25

    # --- Logging ---
    LOG_LEVEL: str = "INFO"
    LOG_MAX_BYTES: int = 1* 1024 * 1024         # 1 MB per rotating log file
    LOG_BACKUP_COUNT: int = 5


settings = Settings()
