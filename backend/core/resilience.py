"""
Timeout, retry, and SSE failure/network resilience utilities for EskoForge.

Handles:
  1. Transient internet drops, DNS/connection errors, HTTP 429/503 with exponential backoff.
  2. Strict per-call hard timeouts (`LLM_REQUEST_TIMEOUT_SEC`) so API calls never hang forever.
  3. SSE (Server-Sent Events) guarded stream wrapper with:
     - Heartbeat pings (`SSE_HEARTBEAT_INTERVAL_SEC`) to keep proxies alive & detect dead sockets.
     - Idle timeout (`SSE_IDLE_TIMEOUT_SEC`) if an AI step stalls.
     - Total session timeout (`SSE_SESSION_TIMEOUT_SEC`) so no stream leaks indefinitely.
     - Clean JSON `error` / `timeout` SSE events so the React UI can display retry prompts cleanly.
"""

import asyncio
import json
import time
from typing import Any, AsyncGenerator, Awaitable, Callable, TypeVar

from backend.core.logger import get_logger
from backend.core.settings import settings

logger = get_logger("resilience")
ai_logger = get_logger("ai.resilience")

T = TypeVar("T")


class ExternalServiceTimeoutError(Exception):
    """Raised when an external AI / network call exceeds its hard timeout."""


class ExternalServiceUnavailableError(Exception):
    """Raised when internet/API fails after exhausting all retries."""


def _is_retryable_error(exc: Exception) -> bool:
    """Identify transient network, timeout, rate-limit (429), or 5xx errors."""
    if isinstance(exc, (asyncio.TimeoutError, TimeoutError, ConnectionError, OSError)):
        return True
    msg = str(exc).lower()
    transient_markers = (
        "429",
        "resource_exhausted",
        "rate limit",
        "500",
        "502",
        "503",
        "504",
        "unavailable",
        "connection reset",
        "timed out",
        "temporary failure",
        "network",
        "getaddrinfo",
    )
    return any(marker in msg for marker in transient_markers)


async def run_with_timeout_and_retry(
    operation_name: str,
    coro_factory: Callable[[], Awaitable[T]],
    timeout_sec: float | None = None,
    max_retries: int | None = None,
) -> T:
    """
    Execute an async operation (e.g. Gemini API call) with hard timeout + exponential backoff.

    Raises:
        ExternalServiceTimeoutError: If the final attempt timed out.
        ExternalServiceUnavailableError: If internet/API failed across all retries.
    """
    timeout = timeout_sec or settings.LLM_REQUEST_TIMEOUT_SEC
    retries = max_retries if max_retries is not None else settings.LLM_MAX_RETRIES
    last_exc: Exception | None = None

    for attempt in range(1, retries + 1):
        started = time.perf_counter()
        try:
            ai_logger.info(
                "START %s (attempt %d/%d, timeout=%.1fs)",
                operation_name,
                attempt,
                retries,
                timeout,
            )
            result = await asyncio.wait_for(coro_factory(), timeout=timeout)
            elapsed = time.perf_counter() - started
            ai_logger.info("SUCCESS %s in %.2fs", operation_name, elapsed)
            return result

        except asyncio.TimeoutError as exc:
            elapsed = time.perf_counter() - started
            last_exc = exc
            ai_logger.warning(
                "TIMEOUT %s after %.2fs (attempt %d/%d)",
                operation_name,
                elapsed,
                attempt,
                retries,
            )
        except Exception as exc:
            elapsed = time.perf_counter() - started
            last_exc = exc
            retryable = _is_retryable_error(exc)
            ai_logger.warning(
                "ERROR %s after %.2fs (attempt %d/%d, retryable=%s): %s",
                operation_name,
                elapsed,
                attempt,
                retries,
                retryable,
                exc,
            )
            if not retryable:
                raise

        if attempt < retries:
            delay = min(
                settings.LLM_RETRY_BASE_DELAY_SEC * (2 ** (attempt - 1)),
                settings.LLM_RETRY_MAX_DELAY_SEC,
            )
            ai_logger.info("Retrying %s in %.1fs...", operation_name, delay)
            await asyncio.sleep(delay)

    if isinstance(last_exc, asyncio.TimeoutError):
        raise ExternalServiceTimeoutError(
            f"{operation_name} timed out after {retries} attempts ({timeout:.0f}s each). "
            "Check your internet connection or try again."
        ) from last_exc

    raise ExternalServiceUnavailableError(
        f"{operation_name} failed after {retries} attempts due to network/API error: {last_exc}"
    ) from last_exc


def format_sse_event(event_type: str, payload: dict[str, Any]) -> str:
    """Format a standard Server-Sent Event frame."""
    return f"event: {event_type}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"


async def guarded_sse_stream(
    event_generator: AsyncGenerator[tuple[str, dict[str, Any]], None],
    session_timeout_sec: float | None = None,
    idle_timeout_sec: float | None = None,
    heartbeat_interval_sec: float | None = None,
) -> AsyncGenerator[str, None]:
    """
    Wraps an async `(event_type, payload)` producer into a resilient SSE stream:
      - Emits periodic `heartbeat` events so browsers/proxies know the connection is alive.
      - Aborts cleanly with an `event: timeout` frame if idle or total session timeout expires.
      - Catches network/API exceptions and emits a structured `event: error` frame instead of crashing.
    """
    total_limit = session_timeout_sec or settings.SSE_SESSION_TIMEOUT_SEC
    idle_limit = idle_timeout_sec or settings.SSE_IDLE_TIMEOUT_SEC
    heartbeat = heartbeat_interval_sec or settings.SSE_HEARTBEAT_INTERVAL_SEC

    stream_start = time.monotonic()
    last_event_time = stream_start
    iterator = event_generator.__aiter__()
    pending_next: asyncio.Task[tuple[str, dict[str, Any]]] | None = None

    try:
        while True:
            now = time.monotonic()
            if (now - stream_start) >= total_limit:
                logger.warning("SSE session timeout reached (%.1fs)", total_limit)
                yield format_sse_event(
                    "timeout",
                    {
                        "code": "SSE_SESSION_TIMEOUT",
                        "message": f"Streaming session exceeded {int(total_limit)}s limit.",
                        "recoverable": True,
                    },
                )
                return

            if (now - last_event_time) >= idle_limit:
                logger.warning("SSE idle timeout reached (%.1fs without events)", idle_limit)
                yield format_sse_event(
                    "timeout",
                    {
                        "code": "SSE_IDLE_TIMEOUT",
                        "message": f"No updates received for {int(idle_limit)}s. Connection closed safely.",
                        "recoverable": True,
                    },
                )
                return

            if pending_next is None:
                pending_next = asyncio.create_task(iterator.__anext__())

            done, _ = await asyncio.wait({pending_next}, timeout=heartbeat)
            if not done:
                yield format_sse_event("heartbeat", {"ts": int(time.time())})
                continue

            try:
                event_type, payload = pending_next.result()
                pending_next = None
                last_event_time = time.monotonic()
                yield format_sse_event(event_type, payload)
            except StopAsyncIteration:
                pending_next = None
                return

    except (ExternalServiceTimeoutError, ExternalServiceUnavailableError) as exc:
        logger.error("SSE stream aborted due to upstream service failure: %s", exc)
        yield format_sse_event(
            "error",
            {"code": "UPSTREAM_FAILURE", "message": str(exc), "recoverable": True},
        )
    except asyncio.CancelledError:
        logger.info("SSE client disconnected; cleaning up stream.")
        raise
    except Exception as exc:
        logger.exception("Unexpected error inside SSE stream: %s", exc)
        yield format_sse_event(
            "error",
            {
                "code": "INTERNAL_STREAM_ERROR",
                "message": "An unexpected error occurred during processing. Please retry.",
                "recoverable": True,
            },
        )
    finally:
        if pending_next is not None and not pending_next.done():
            pending_next.cancel()
        await event_generator.aclose()
