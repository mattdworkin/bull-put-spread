from app.config import get_settings
from app.models import RiskLimit
from sqlalchemy import select
from sqlalchemy.orm import Session


def get_or_create_risk_limits(db: Session) -> RiskLimit:
    limits = db.scalar(select(RiskLimit).order_by(RiskLimit.updated_at.desc()))
    if limits is not None:
        return limits
    settings = get_settings()
    limits = RiskLimit(
        live_trading_enabled=settings.live_trading_enabled,
        manual_approval_required=settings.require_manual_approval,
    )
    db.add(limits)
    db.commit()
    db.refresh(limits)
    return limits

