from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Order, Position
from app.schemas import CancelResult, OrderPreview, OrderResult, PositionRead, SpreadOrder
from app.services.broker.base import Broker
from app.services.calculations import calculate_max_loss, money


class PaperBroker(Broker):
    def __init__(self, db: Session) -> None:
        self.db = db

    def preview_order(self, order: SpreadOrder) -> OrderPreview:
        errors = self._validate_order(order)
        max_loss = None
        if not errors:
            sell_leg, buy_leg = self._opening_legs(order)
            width = sell_leg.strike - buy_leg.strike
            max_loss = calculate_max_loss(width, order.limit_price, order.quantity)
        return OrderPreview(
            approved=not errors,
            errors=errors,
            estimated_max_loss=max_loss,
            estimated_credit=order.limit_price if not errors else None,
        )

    def place_order(self, order: SpreadOrder) -> OrderResult:
        preview = self.preview_order(order)
        if not preview.approved:
            order_row = Order(
                order_type="OPEN",
                status="REJECTED",
                quantity=order.quantity,
                limit_price=order.limit_price,
                legs=[leg.model_dump(mode="json") for leg in order.legs],
                error_message="; ".join(preview.errors),
            )
            self.db.add(order_row)
            self.db.commit()
            self.db.refresh(order_row)
            return OrderResult(accepted=False, status="REJECTED", order_id=order_row.id, errors=preview.errors)

        sell_leg, buy_leg = self._opening_legs(order)
        fill_price = money(order.limit_price)
        now = datetime.now(timezone.utc)
        order_row = Order(
            order_type="OPEN",
            status="FILLED",
            quantity=order.quantity,
            limit_price=order.limit_price,
            broker_order_id=f"PAPER-{uuid4()}",
            legs=[leg.model_dump(mode="json") for leg in order.legs],
            submitted_at=now,
            filled_at=now,
            fill_price=fill_price,
        )
        self.db.add(order_row)
        self.db.flush()
        width = sell_leg.strike - buy_leg.strike
        position = Position(
            strategy=order.strategy,
            underlying=order.underlying,
            expiration=sell_leg.expiration,
            expiration_type="PM",
            quantity=order.quantity,
            short_strike=sell_leg.strike,
            long_strike=buy_leg.strike,
            entry_credit=fill_price,
            entry_time=now,
            current_mark=fill_price,
            unrealized_pnl=Decimal("0"),
            realized_pnl=Decimal("0"),
            percent_max_profit_captured=Decimal("0"),
            short_delta=sell_leg.delta,
            net_delta=(-sell_leg.delta if sell_leg.delta is not None else Decimal("0"))
            + (buy_leg.delta or Decimal("0")),
            distance_to_short_strike_pct=None,
            max_loss=calculate_max_loss(width, fill_price, order.quantity),
            status="OPEN",
            broker_order_id=order_row.broker_order_id,
            broker_position_id=f"PAPER-POS-{uuid4()}",
        )
        self.db.add(position)
        self.db.flush()
        order_row.position_id = position.id
        self.db.commit()
        self.db.refresh(order_row)
        self.db.refresh(position)
        return OrderResult(
            accepted=True,
            status="FILLED",
            order_id=order_row.id,
            position_id=position.id,
            fill_price=fill_price,
        )

    def cancel_order(self, order_id: str) -> CancelResult:
        order = self.db.get(Order, order_id)
        if order is None:
            return CancelResult(accepted=False, order_id=order_id, status="NOT_FOUND", errors=["order not found"])
        if order.status == "FILLED":
            return CancelResult(accepted=False, order_id=order_id, status="FILLED", errors=["filled orders cannot cancel"])
        order.status = "CANCELLED"
        self.db.commit()
        return CancelResult(accepted=True, order_id=order_id, status="CANCELLED")

    def get_order_status(self, order_id: str) -> str:
        order = self.db.get(Order, order_id)
        return order.status if order else "NOT_FOUND"

    def get_positions(self) -> list[PositionRead]:
        positions = self.db.scalars(select(Position).order_by(Position.created_at.desc())).all()
        return [PositionRead.model_validate(position) for position in positions]

    def _validate_order(self, order: SpreadOrder) -> list[str]:
        errors: list[str] = []
        if order.price_type == "MARKET":
            errors.append("market orders are not allowed")
        if order.price_type != "NET_CREDIT":
            errors.append("order must be a net credit limit order")
        if order.limit_price <= 0:
            errors.append("limit price must be positive")
        if order.time_in_force != "DAY":
            errors.append("time in force must be DAY")
        if len(order.legs) != 2:
            errors.append("bull put spread requires exactly two legs")
            return errors
        try:
            sell_leg, buy_leg = self._opening_legs(order)
        except ValueError as exc:
            errors.append(str(exc))
            return errors
        if sell_leg.option_type != "PUT" or buy_leg.option_type != "PUT":
            errors.append("both legs must be puts")
        if sell_leg.expiration != buy_leg.expiration:
            errors.append("both legs must have the same expiration")
        if sell_leg.quantity != buy_leg.quantity or sell_leg.quantity != order.quantity:
            errors.append("leg quantities must match order quantity")
        if sell_leg.strike <= buy_leg.strike:
            errors.append("short put strike must be higher than long put strike")
        if not buy_leg.broker_contract_id:
            errors.append("long leg is missing broker contract id")
        if not sell_leg.broker_contract_id:
            errors.append("short leg is missing broker contract id")
        return errors

    def _opening_legs(self, order: SpreadOrder):
        sell_legs = [leg for leg in order.legs if leg.action == "SELL_TO_OPEN"]
        buy_legs = [leg for leg in order.legs if leg.action == "BUY_TO_OPEN"]
        if len(sell_legs) != 1 or len(buy_legs) != 1:
            raise ValueError("order must include one SELL_TO_OPEN leg and one BUY_TO_OPEN leg")
        return sell_legs[0], buy_legs[0]

