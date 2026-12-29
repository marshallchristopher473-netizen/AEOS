"""Application-wide error handling that keeps student data out of the logs.

The web server prints any exception that escapes the application, together with
every exception chained to it. A PostgREST error can carry the rejected value
or the whole failing row, and a validation error carries the submitted value.
Nothing is therefore allowed to escape: only the operation and an error code
are logged, never an exception's message.
"""

import json
import logging
import re
import traceback
from pathlib import Path

import httpx
from fastapi import Request, Response, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from postgrest.exceptions import APIError

logger = logging.getLogger("aeos.errors")

APP_DIR = Path(__file__).resolve().parents[1]

# SQLSTATE ("23505"), PostgREST ("PGRST102") or HTTP status ("502").
_DATABASE_CODE = re.compile(r"[A-Z0-9]{3,8}")


def _operation(scope) -> str:
    # The route template, not the path: the path holds the caller's values.
    route = scope.get("route")
    return f"{scope['method']} {getattr(route, 'path', 'unmatched')}"


def _error_code(exc: Exception) -> str:
    if isinstance(exc, APIError):
        code = str(exc.code)
        return code if _DATABASE_CODE.fullmatch(code) else "unrecognized"
    if isinstance(exc, httpx.HTTPError):
        return type(exc).__name__
    # Not a database error, so there is no code to look up. The place in our
    # own source is what makes it possible to find without the traceback.
    place = "unknown"
    for frame, line in traceback.walk_tb(exc.__traceback__):
        path = Path(frame.f_code.co_filename)
        if path.is_relative_to(APP_DIR) and path != Path(__file__):
            place = f"{path.relative_to(APP_DIR).as_posix()}:{line}"
    return f"{type(exc).__name__} at={place}"


class SafeErrorMiddleware:
    """Answer an unhandled error with a plain 500 and a log line without data.

    This is middleware because Starlette re-raises after running a handler
    registered for ``Exception``, which would still hand the error to the
    web server to print.
    """

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        response_started = False

        async def tracked_send(message):
            nonlocal response_started
            response_started = response_started or message["type"] == "http.response.start"
            await send(message)

        try:
            await self.app(scope, receive, tracked_send)
        except Exception as exc:  # noqa: BLE001 - reported without content
            # CRITICAL, not ERROR: tests/security_mutations.py takes any output
            # line that starts with "ERROR " for a test run that broke.
            logger.critical("request failed: operation=%s code=%s", _operation(scope), _error_code(exc))
            if not response_started:
                response = JSONResponse(
                    {"detail": "Internal server error"},
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                )
                await response(scope, receive, send)


async def request_validation_error(_request: Request, exc: RequestValidationError) -> Response:
    """FastAPI's 422, without the submitted value.

    Some values cannot be written back as JSON (half of an emoji, NaN). The
    default handler crashes on them, and the crash logs the whole field.
    """
    errors = [{key: value for key, value in error.items() if key != "input"} for error in exc.errors()]
    return Response(
        # ASCII output, because a field name in "loc" can also hold half an emoji.
        json.dumps({"detail": jsonable_encoder(errors)}, ensure_ascii=True),
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        media_type="application/json",
    )
