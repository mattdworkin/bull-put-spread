from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AuditLog, Order, Position
from app.schemas.trading import PositionRead
from app.services.calculations import money
from app.services.market_data import get_market_data_provider
from app.services.monitor import PositionMonitor

router = APIRouter(prefix="/api/positions", tags=["positions"])


@router.get("", response_model=list[PositionRead])
def list_positions(refresh: bool = False, db: Session = Depends(get_db)):
    if refresh:
        PositionMonitor(db, get_market_data_provider()).refresh_open_positions()
    rows = db.scalars(select(Position).order_by(Position.created_at.desc())).all()
    return [PositionRead.model_validate(row) for row in rows]


@router.get("/{position_id}", response_model=PositionRead)
def get_position(position_id: UUID, db: Session = Depends(get_db)):
    return PositionRead.model_validate(_get_position(position_id, db))


@router.post("/{position_id}/close-paper", response_model=PositionRead)
def close_paper_position(position_id: UUID, db: Session = Depends(get_db)):
    position = _get_position(position_id, db)
    if position.status == "CLOSED":
        return PositionRead.model_validate(position)
    # A mark of exactly 0 is a real price (the spread expired worthless,
    # max profit), not a missing mark: `or` would fall back to the entry
    # credit and record a close that never happened at that price.
    close_price = money(
        position.current_mark
        if position.current_mark is not None
        else position.entry_credit
    )
    now = datetime.now(timezone.utc)
    position.realized_pnl = (
        position.unrealized_pnl if position.unrealized_pnl is not None else 0
    )
    position.status = "CLOSED"
    position.exit_signal = None
    order = Order(
        position_id=position.id,
        order_type="CLOSE",
        status="FILLED",
        quantity=position.quantity,
        limit_price=close_price,
        broker_order_id=f"PAPER-CLOSE-{position.id}",
        legs=[
            {
                "action": "BUY_TO_CLOSE",
                "option_type": "PUT",
                "strike": str(position.short_strike),
                "expiration": position.expiration.isoformat(),
                "quantity": position.quantity,
            },
            {
                "action": "SELL_TO_CLOSE",
                "option_type": "PUT",
                "strike": str(position.long_strike),
                "expiration": position.expiration.isoformat(),
                "quantity": position.quantity,
            },
        ],
        submitted_at=now,
        filled_at=now,
        fill_price=close_price,
    )
    db.add(order)
    db.add(
        AuditLog(
            event_type="PAPER_CLOSE",
            entity_type="position",
            entity_id=str(position.id),
            details={"fill_price": str(close_price), "realized_pnl": str(position.realized_pnl)},
        )
    )
    db.commit()
    db.refresh(position)
    return PositionRead.model_validate(position)


def _get_position(position_id: UUID, db: Session) -> Position:
    row = db.get(Position, position_id)
    if row is None:
        raise HTTPException(status_code=404, detail="position not found")
    return row

