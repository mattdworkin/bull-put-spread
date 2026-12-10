from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import SessionLocal
from app.jobs.scheduler import build_scheduler
from app.routers import audit_logs, candidates, health, orders, positions, risk_limits


def create_app() -> FastAPI:
    settings = get_settings()

    # Lifespan replaces the deprecated @app.on_event startup/shutdown hooks.
    # The scheduler is only built when enabled, started once the app is
    # serving, and stopped (without waiting) on shutdown, as before.
    lifespan = None
    if settings.enable_scheduler:
        scheduler = build_scheduler(SessionLocal)

        @asynccontextmanager
        async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
            scheduler.start()
            try:
                yield
            finally:
                scheduler.shutdown(wait=False)

    api = FastAPI(title="SPX Spread Trader", version="0.1.0", lifespan=lifespan)
    api.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        # Dashboard uses plain API requests, not browser credentials;
        # keep credentialed CORS off so widening origins stays safe.
        allow_credentials=False,
        # Only what the dashboard actually sends: GET/POST/PUT requests
        # with a JSON content type (see apps/web/lib/api.ts). Narrowing
        # from "*" keeps a widened origin list from blessing the rest.
        allow_methods=["GET", "POST", "PUT"],
        allow_headers=["Content-Type"],
    )
    api.include_router(health.router)
    api.include_router(risk_limits.router)
    api.include_router(candidates.scan_router)
    api.include_router(candidates.router)
    api.include_router(positions.router)
    api.include_router(orders.router)
    api.include_router(audit_logs.router)
    return api


app = create_app()
