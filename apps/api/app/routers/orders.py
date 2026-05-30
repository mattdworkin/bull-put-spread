from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Order
from app.schemas.trading import OrderRead

router = APIRouter(prefix="/api/orders", tags=["orders"])


@router.get("", response_model=list[OrderRead])
def list_orders(db: Session = Depends(get_db)):
    rows = db.scalars(select(Order).order_by(Order.submitted_at.desc())).all()
    return [OrderRead.model_validate(row) for row in rows]

