from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.trading import RiskLimitsRead, RiskLimitsUpdate
from app.services.risk import get_or_create_risk_limits

router = APIRouter(prefix="/api/config/risk-limits", tags=["risk-limits"])


@router.get("", response_model=RiskLimitsRead)
def read_risk_limits(db: Session = Depends(get_db)):
    return get_or_create_risk_limits(db)


@router.put("", response_model=RiskLimitsRead)
def update_risk_limits(payload: RiskLimitsUpdate, db: Session = Depends(get_db)):
    limits = get_or_create_risk_limits(db)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(limits, field, value)
    db.commit()
    db.refresh(limits)
    return limits

