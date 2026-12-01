"""
The error contract of the API and the helpers for safe data fetching.

Every error the API returns is built here, so the body shape and the
request identifier are the same no matter which handler produced it. The
data fetching helpers report failures explicitly instead of returning default
values, which would show misleading numbers such as a $0.00 price.
"""

import functools
import logging
from collections.abc import Callable
from typing import Any, TypeVar

from fastapi.responses import JSONResponse
from observability.logging import request_context
from starlette.exceptions import HTTPException

logger = logging.getLogger(__name__)

T = TypeVar("T")


def build_error_response(
    status_code: int,
    code: str,
    message: str,
    detail: str | None = None,
    request_id: str | None = None,
    source: str | None = None,
) -> JSONResponse:
    """Build the one error body the API returns.

    The body carries the machine readable code, a message, the request
    identifier and a top level ``detail`` for callers that read it directly.
    """

    from api.models.common import ErrorDetail, ErrorResponse

    body = ErrorResponse(
        error=ErrorDetail(
            code=code,
            message=message,
            detail=detail,
            source=source,
        ),
        detail=message,
        request_id=request_id or request_context(),
    )
    return JSONResponse(status_code=status_code, content=body.model_dump())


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

        {"error": {"code": "DATA_UNAVAILABLE", "message": "...", "detail": "..."},
         "detail": "...", "request_id": "..."}
        with status 503.

    Every other failure is left to the application handlers: an
    ``HTTPException`` keeps its own status code, and an unexpected error is
    reported as an internal error instead of being labelled as missing data.
    """

    import asyncio

    if asyncio.iscoroutinefunction(func):

        @functools.wraps(func)
        async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
            request_id = request_context()
            try:
                return await func(*args, **kwargs)
            except DataFetchError as e:
                logger.error(
                    f"[{request_id}] DataFetchError in {func.__name__}: {e.detail} "
                    f"(source={e.source})",
                    exc_info=True,
                )
                return build_error_response(
                    status_code=503,
                    code="DATA_UNAVAILABLE",
                    message=e.detail,
                    detail=e.detail,
                    request_id=request_id,
                    source=e.source,
                )
            except HTTPException:
                raise
            except Exception as e:
                logger.error(
                    f"[{request_id}] Unexpected error in {func.__name__}: {e}",
                    exc_info=True,
                )
                return build_error_response(
                    status_code=500,
                    code="INTERNAL_ERROR",
                    message="Internal server error",
                    detail=str(e),
                    request_id=request_id,
                )

        return async_wrapper
    else:

        @functools.wraps(func)
        def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
            request_id = request_context()
            try:
                return func(*args, **kwargs)
            except DataFetchError as e:
                logger.error(
                    f"[{request_id}] DataFetchError in {func.__name__}: {e.detail} "
                    f"(source={e.source})",
                    exc_info=True,
                )
                return build_error_response(
                    status_code=503,
                    code="DATA_UNAVAILABLE",
                    message=e.detail,
                    detail=e.detail,
                    request_id=request_id,
                    source=e.source,
                )
            except HTTPException:
                raise
            except Exception as e:
                logger.error(
                    f"[{request_id}] Unexpected error in {func.__name__}: {e}",
                    exc_info=True,
                )
                return build_error_response(
                    status_code=500,
                    code="INTERNAL_ERROR",
                    message="Internal server error",
                    detail=str(e),
                    request_id=request_id,
                )

        return sync_wrapper
