from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy.orm import Session

from app.services.market_data import get_market_data_provider
from app.services.monitor import PositionMonitor


def build_scheduler(db_factory) -> BackgroundScheduler:
    scheduler = BackgroundScheduler(timezone="America/New_York")

    def monitor_positions() -> None:
        db: Session = db_factory()
        try:
            PositionMonitor(db, get_market_data_provider()).refresh_open_positions()
        finally:
            db.close()

    scheduler.add_job(monitor_positions, "interval", minutes=5, id="monitor_positions", replace_existing=True)
    return scheduler

