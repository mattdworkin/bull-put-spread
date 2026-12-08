from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import SessionLocal
from app.jobs.scheduler import build_scheduler
from app.routers import audit_logs, candidates, health, orders, positions, risk_limits


def create_app() -> FastAPI:
    settings = get_settings()
    api = FastAPI(title="SPX Spread Trader", version="0.1.0")
    api.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        # Dashboard uses plain API requests, not browser credentials;
        # keep credentialed CORS off so widening origins stays safe.
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    api.include_router(health.router)
    api.include_router(risk_limits.router)
    api.include_router(candidates.scan_router)
    api.include_router(candidates.router)
    api.include_router(positions.router)
    api.include_router(orders.router)
    api.include_router(audit_logs.router)

    if settings.enable_scheduler:
        scheduler = build_scheduler(SessionLocal)

        @api.on_event("startup")
        def start_scheduler() -> None:
            scheduler.start()

        @api.on_event("shutdown")
        def stop_scheduler() -> None:
            scheduler.shutdown(wait=False)

    return api


app = create_app()

