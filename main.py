"""
Root entrypoint for EskoForge backend.

Run from project root (`d:\\EskoForge`):
    .venv\\Scripts\\uvicorn.exe main:app --reload --host 127.0.0.1 --port 8000
or:
    .venv\\Scripts\\python.exe main.py
"""

import uvicorn
from backend.core.settings import settings
from backend.main import app

__all__ = ["app"]

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
    )
