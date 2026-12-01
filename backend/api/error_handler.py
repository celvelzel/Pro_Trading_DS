"""
Error handler utilities for safe data fetching with explicit error reporting.

Instead of silently swallowing exceptions and returning default values
(which causes users to see misleading data like $0.00 prices), these
functions return structured (value, error) tuples for proper error handling.
"""

import functools
import logging
import uuid
from typing import Any, Callable, TypeVar

from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)

T = TypeVar("T")


class DataFetchError(Exception):
    """Raised when an external data source (yfinance, etc.) fails."""

    def __init__(self, detail: str, source: str = "unknown"):
        self.detail = detail
        self.source = source
        super().__init__(detail)


def handle_data_errors(func: Callable) -> Callable:
    """Decorator that catches DataFetchError and returns a structured 503 response.

    Usage::

        @handle_data_errors
        def fetch_price(symbol: str) -> dict:
            ...

    On failure returns::

        {"error": {"code": "DATA_UNAVAILABLE", "detail": "...", "request_id": "..."}}
        with status 503.
    """

    import asyncio

    if asyncio.iscoroutinefunction(func):

        @functools.wraps(func)
        async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
            request_id = str(uuid.uuid4())[:8]
            try:
                return await func(*args, **kwargs)
            except DataFetchError as e:
                logger.error(
                    f"[{request_id}] DataFetchError in {func.__name__}: {e.detail} "
                    f"(source={e.source})",
                    exc_info=True,
                )
                return JSONResponse(
                    status_code=503,
                    content={
                        "error": {
                            "code": "DATA_UNAVAILABLE",
                            "detail": e.detail,
                            "source": e.source,
                            "request_id": request_id,
                        }
                    },
                )
            except Exception as e:
                logger.error(
                    f"[{request_id}] Unexpected error in {func.__name__}: {e}",
                    exc_info=True,
                )
                return JSONResponse(
                    status_code=503,
                    content={
                        "error": {
                            "code": "DATA_UNAVAILABLE",
                            "detail": str(e),
                            "source": "unknown",
                            "request_id": request_id,
                        }
                    },
                )

        return async_wrapper
    else:

        @functools.wraps(func)
        def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
            request_id = str(uuid.uuid4())[:8]
            try:
                return func(*args, **kwargs)
            except DataFetchError as e:
                logger.error(
                    f"[{request_id}] DataFetchError in {func.__name__}: {e.detail} "
                    f"(source={e.source})",
                    exc_info=True,
                )
                return JSONResponse(
                    status_code=503,
                    content={
                        "error": {
                            "code": "DATA_UNAVAILABLE",
                            "detail": e.detail,
                            "source": e.source,
                            "request_id": request_id,
                        }
                    },
                )
            except Exception as e:
                logger.error(
                    f"[{request_id}] Unexpected error in {func.__name__}: {e}",
                    exc_info=True,
                )
                return JSONResponse(
                    status_code=503,
                    content={
                        "error": {
                            "code": "DATA_UNAVAILABLE",
                            "detail": str(e),
                            "source": "unknown",
                            "request_id": request_id,
                        }
                    },
                )

        return sync_wrapper
