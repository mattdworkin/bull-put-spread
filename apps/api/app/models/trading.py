import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Boolean, Date, DateTime, Integer, Numeric, String, Text, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base, JSONType


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )


class OptionSnapshot(Base):
    __tablename__ = "option_snapshots"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    underlying: Mapped[str] = mapped_column(String(16), index=True)
    spot_price: Mapped[Decimal] = mapped_column(Numeric(14, 4))
    expiration: Mapped[date] = mapped_column(Date, index=True)
    expiration_type: Mapped[str] = mapped_column(String(16), index=True)
    strike: Mapped[Decimal] = mapped_column(Numeric(14, 4), index=True)
    option_type: Mapped[str] = mapped_column(String(8), index=True)
    bid: Mapped[Decimal | None] = mapped_column(Numeric(14, 4), nullable=True)
    ask: Mapped[Decimal | None] = mapped_column(Numeric(14, 4), nullable=True)
    mid: Mapped[Decimal | None] = mapped_column(Numeric(14, 4), nullable=True)
    delta: Mapped[Decimal | None] = mapped_column(Numeric(14, 6), nullable=True)
    theta: Mapped[Decimal | None] = mapped_column(Numeric(14, 6), nullable=True)
    vega: Mapped[Decimal | None] = mapped_column(Numeric(14, 6), nullable=True)
    gamma: Mapped[Decimal | None] = mapped_column(Numeric(14, 8), nullable=True)
    volume: Mapped[int | None] = mapped_column(Integer, nullable=True)
    open_interest: Mapped[int | None] = mapped_column(Integer, nullable=True)
    broker_contract_id: Mapped[str | None] = mapped_column(String(128), index=True, nullable=True)
    captured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)


class SpreadCandidate(Base, TimestampMixin):
    __tablename__ = "spread_candidates"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    underlying: Mapped[str] = mapped_column(String(16), index=True)
    expiration: Mapped[date] = mapped_column(Date, index=True)
    expiration_type: Mapped[str] = mapped_column(String(16), default="UNKNOWN")
    dte: Mapped[int] = mapped_column(Integer, index=True)
    short_put_contract_id: Mapped[str] = mapped_column(String(128), index=True)
    long_put_contract_id: Mapped[str] = mapped_column(String(128), index=True)
    short_strike: Mapped[Decimal] = mapped_column(Numeric(14, 4), index=True)
    long_strike: Mapped[Decimal] = mapped_column(Numeric(14, 4), index=True)
    width: Mapped[Decimal] = mapped_column(Numeric(14, 4))
    credit_mid: Mapped[Decimal] = mapped_column(Numeric(14, 4))
    credit_bid: Mapped[Decimal] = mapped_column(Numeric(14, 4))
    credit_ask: Mapped[Decimal] = mapped_column(Numeric(14, 4))
    max_profit: Mapped[Decimal] = mapped_column(Numeric(14, 4))
    max_loss: Mapped[Decimal] = mapped_column(Numeric(14, 4))
    breakeven: Mapped[Decimal] = mapped_column(Numeric(14, 4))
    return_on_risk: Mapped[Decimal] = mapped_column(Numeric(14, 6))
    short_delta: Mapped[Decimal] = mapped_column(Numeric(14, 6))
    net_delta: Mapped[Decimal] = mapped_column(Numeric(14, 6))
    distance_to_short_strike_pct: Mapped[Decimal] = mapped_column(Numeric(14, 6))
    liquidity_score: Mapped[Decimal] = mapped_column(Numeric(8, 4))
    risk_score: Mapped[Decimal] = mapped_column(Numeric(8, 4))
    total_score: Mapped[Decimal] = mapped_column(Numeric(8, 4), index=True)
    warnings: Mapped[list[str]] = mapped_column(JSONType, default=list)
    status: Mapped[str] = mapped_column(String(32), default="WATCHING", index=True)


class Position(Base, TimestampMixin):
    __tablename__ = "positions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    strategy: Mapped[str] = mapped_column(String(64), default="BULL_PUT_SPREAD", index=True)
    underlying: Mapped[str] = mapped_column(String(16), index=True)
    expiration: Mapped[date] = mapped_column(Date, index=True)
    expiration_type: Mapped[str] = mapped_column(String(16), default="UNKNOWN")
    quantity: Mapped[int] = mapped_column(Integer)
    short_strike: Mapped[Decimal] = mapped_column(Numeric(14, 4), index=True)
    long_strike: Mapped[Decimal] = mapped_column(Numeric(14, 4), index=True)
    entry_credit: Mapped[Decimal] = mapped_column(Numeric(14, 4))
    entry_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    current_mark: Mapped[Decimal | None] = mapped_column(Numeric(14, 4), nullable=True)
    unrealized_pnl: Mapped[Decimal | None] = mapped_column(Numeric(14, 4), nullable=True)
    realized_pnl: Mapped[Decimal | None] = mapped_column(Numeric(14, 4), nullable=True)
    percent_max_profit_captured: Mapped[Decimal | None] = mapped_column(Numeric(14, 6), nullable=True)
    short_delta: Mapped[Decimal | None] = mapped_column(Numeric(14, 6), nullable=True)
    net_delta: Mapped[Decimal | None] = mapped_column(Numeric(14, 6), nullable=True)
    distance_to_short_strike_pct: Mapped[Decimal | None] = mapped_column(Numeric(14, 6), nullable=True)
    max_loss: Mapped[Decimal | None] = mapped_column(Numeric(14, 4), nullable=True)
    status: Mapped[str] = mapped_column(String(64), default="OPEN", index=True)
    exit_signal: Mapped[str | None] = mapped_column(String(64), nullable=True)
    broker_order_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    broker_position_id: Mapped[str | None] = mapped_column(String(128), nullable=True)


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    position_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True, index=True)
    order_type: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(64), index=True)
    quantity: Mapped[int] = mapped_column(Integer)
    limit_price: Mapped[Decimal] = mapped_column(Numeric(14, 4))
    broker_order_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    legs: Mapped[list[dict[str, object]]] = mapped_column(JSONType, default=list)
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    filled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    fill_price: Mapped[Decimal | None] = mapped_column(Numeric(14, 4), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)


class RiskLimit(Base):
    __tablename__ = "risk_limits"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    max_loss_per_trade: Mapped[Decimal] = mapped_column(Numeric(14, 4), default=Decimal("5000"))
    max_portfolio_max_loss: Mapped[Decimal] = mapped_column(Numeric(14, 4), default=Decimal("25000"))
    max_open_positions: Mapped[int] = mapped_column(Integer, default=5)
    max_short_delta_abs: Mapped[Decimal] = mapped_column(Numeric(14, 6), default=Decimal("1.00"))
    max_daily_loss: Mapped[Decimal] = mapped_column(Numeric(14, 4), default=Decimal("5000"))
    min_credit_pct_of_width: Mapped[Decimal] = mapped_column(Numeric(14, 6), default=Decimal("0.20"))
    min_return_on_risk: Mapped[Decimal] = mapped_column(Numeric(14, 6), default=Decimal("0.08"))
    target_short_delta_min: Mapped[Decimal] = mapped_column(Numeric(14, 6), default=Decimal("-0.20"))
    target_short_delta_max: Mapped[Decimal] = mapped_column(Numeric(14, 6), default=Decimal("-0.10"))
    target_dte: Mapped[int] = mapped_column(Integer, default=45)
    min_dte: Mapped[int] = mapped_column(Integer, default=35)
    max_dte: Mapped[int] = mapped_column(Integer, default=55)
    allowed_expiration_types: Mapped[list[str]] = mapped_column(JSONType, default=lambda: ["PM"])
    live_trading_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    manual_approval_required: Mapped[bool] = mapped_column(Boolean, default=True)
    quote_stale_minutes: Mapped[int] = mapped_column(Integer, default=15)
    take_profit_min_pct: Mapped[Decimal] = mapped_column(Numeric(14, 6), default=Decimal("0.50"))
    take_profit_max_pct: Mapped[Decimal] = mapped_column(Numeric(14, 6), default=Decimal("0.75"))
    stop_loss_multiple: Mapped[Decimal] = mapped_column(Numeric(14, 6), default=Decimal("2.00"))
    delta_exit_abs: Mapped[Decimal] = mapped_column(Numeric(14, 6), default=Decimal("0.30"))
    expiration_risk_dte: Mapped[int] = mapped_column(Integer, default=7)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    event_type: Mapped[str] = mapped_column(String(64), index=True)
    entity_type: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    entity_id: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    details: Mapped[dict[str, object]] = mapped_column(JSONType, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)

