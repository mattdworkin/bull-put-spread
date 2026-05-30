from sqlalchemy.orm import Session

from app.config import get_settings
from app.services.broker.base import Broker
from app.services.broker.paper import PaperBroker


def get_broker(db: Session) -> Broker:
    settings = get_settings()
    if settings.broker_mode == "paper":
        return PaperBroker(db)
    if settings.broker_mode in {"dry_run_live", "live"}:
        raise RuntimeError("Live broker modes are intentionally not implemented in v1")
    raise ValueError(f"Unsupported BROKER_MODE={settings.broker_mode}")

