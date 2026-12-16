import logging
import time
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import DataError

from app.admission import AdmissionMiddleware
from app.config import get_settings, mail_problems
from app.db import get_engine
from app.routers import (
    advisor,
    auth,
    bookings,
    deposits,
    events,
    listings,
    locations,
    oauth,
    password,
    reviews,
    telegram,
)
from app.schemas import Health
from app.telemetry import setup_logging, setup_otel

setup_logging()
log = logging.getLogger("turaq.http")

if get_settings().env not in ("local", "compose", "test"):
    for _problem in mail_problems(get_settings()):
        log.warning("mail setup: %s", _problem)

_public_docs = get_settings().env != "prod"
app = FastAPI(
    docs_url="/docs" if _public_docs else None,
    redoc_url="/redoc" if _public_docs else None,
    title="Turaq API",
    version="0.1.0",
    summary="Long-term rentals in Kazakhstan with the full monthly cost in KZT",
    servers=[{"url": "/", "description": "Same origin"}],
)


@app.exception_handler(DataError)
def invalid_data(_request: Request, _exc: DataError) -> JSONResponse:
    # An id beyond int32 or a NUL byte in a string is the caller's mistake, not a server fault.
    return JSONResponse({"detail": "Invalid value"}, status_code=422)


app.add_middleware(AdmissionMiddleware)  # added first, so it runs closest to the routes
app.add_middleware(GZipMiddleware, minimum_size=1024)
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origins.split(","),
    allow_methods=["GET", "POST", "PATCH"],
    allow_headers=["Authorization", "Content-Type", "Idempotency-Key"],
)


@app.middleware("http")
async def access_log(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    start = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        # Log the failure with its route and trace_id, return a generic body (no internals).
        log.exception("unhandled error")
        response = JSONResponse({"detail": "Internal server error"}, status_code=500)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    if "/deposit" in request.url.path:  # every answer, errors included, says it is a sandbox
        response.headers["X-Turaq-Sandbox"] = "no-money-moves"
    route = request.scope.get("route")
    if request.url.path not in ("/healthz", "/readyz"):
        log.info(
            "request",
            extra={
                "route": getattr(route, "path", "unmatched"),
                "user_id": getattr(request.state, "user_id", None),
                "status": response.status_code,
                "duration_ms": round((time.perf_counter() - start) * 1000, 1),
            },
        )
    return response


for r in (
    advisor.router,
    auth.router,
    oauth.router,
    password.router,
    listings.router,
    bookings.router,
    reviews.router,
    deposits.router,
    events.router,
    locations.router,
    telegram.router,
):
    app.include_router(r)


@app.get("/healthz", response_model=Health, tags=["ops"], operation_id="liveness")
async def healthz() -> Health:
    # async: answers on the event loop, even when every worker thread is busy
    return Health(status="ok")


@app.get(
    "/readyz",
    response_model=Health,
    tags=["ops"],
    operation_id="readiness",
    responses={503: {"model": Health}},
)
def readyz(response: Response) -> Health:
    try:
        with get_engine().connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:  # noqa: BLE001
        response.status_code = 503
        return Health(status="db_unavailable")
    return Health(status="ok")


setup_otel(app)
