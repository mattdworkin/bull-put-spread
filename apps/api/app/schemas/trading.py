import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


json_model_config = ConfigDict(from_attributes=True, json_encoders={Decimal: float})


class UnderlyingQuote(BaseModel):
    model_config = json_model_config

    symbol: str
    price: Decimal
    bid: Decimal | None = None
    ask: Decimal | None = None
    last_updated: datetime


class OptionContract(BaseModel):
    model_config = json_model_config

    symbol: str
    underlying: Literal["SPX"]
    expiration: date
    expiration_type: Literal["AM", "PM", "UNKNOWN"]
    dte: int
    strike: Decimal
    option_type: Literal["PUT", "CALL"]
    bid: Decimal | None
    ask: Decimal | None
    mid: Decimal | None
    delta: Decimal | None
    theta: Decimal | None = None
    vega: Decimal | None = None
    gamma: Decimal | None = None
    volume: int | None = None
    open_interest: int | None = None
    broker_contract_id: str | None = None
    last_updated: datetime


class BullPutSpreadCandidate(BaseModel):
    model_config = json_model_config

    underlying: Literal["SPX"]
    expiration: date
    expiration_type: Literal["AM", "PM", "UNKNOWN"]
    dte: int
    short_put: OptionContract
    long_put: OptionContract
    width: Decimal
    credit_mid: Decimal
    credit_bid: Decimal
    credit_ask: Decimal
    max_profit: Decimal
    max_loss: Decimal
    breakeven: Decimal
    return_on_risk: Decimal
    short_delta: Decimal
    net_delta: Decimal
    distance_to_short_strike_pct: Decimal
    liquidity_score: Decimal
    risk_score: Decimal
    total_score: Decimal
    warnings: list[str] = Field(default_factory=list)


class CandidateRead(BaseModel):
    model_config = json_model_config

    id: uuid.UUID
    underlying: str
    expiration: date
    expiration_type: str
    dte: int
    short_put_contract_id: str
    long_put_contract_id: str
    short_strike: Decimal
    long_strike: Decimal
    width: Decimal
    credit_mid: Decimal
    credit_bid: Decimal
    credit_ask: Decimal
    max_profit: Decimal
    max_loss: Decimal
    breakeven: Decimal
    return_on_risk: Decimal
    short_delta: Decimal
    net_delta: Decimal
    distance_to_short_strike_pct: Decimal
    liquidity_score: Decimal
    risk_score: Decimal
    total_score: Decimal
    warnings: list[str]
    status: str
    created_at: datetime
    updated_at: datetime


class RiskLimitsBase(BaseModel):
    model_config = json_model_config

    max_loss_per_trade: Decimal = Decimal("5000")
    max_portfolio_max_loss: Decimal = Decimal("25000")
    max_open_positions: int = 5
    max_short_delta_abs: Decimal = Decimal("1.00")
    max_daily_loss: Decimal = Decimal("5000")
    min_credit_pct_of_width: Decimal = Decimal("0.20")
    min_return_on_risk: Decimal = Decimal("0.08")
    target_short_delta_min: Decimal = Decimal("-0.20")
    target_short_delta_max: Decimal = Decimal("-0.10")
    target_dte: int = 45
    min_dte: int = 35
    max_dte: int = 55
    allowed_expiration_types: list[str] = Field(default_factory=lambda: ["PM"])
    live_trading_enabled: bool = False
    manual_approval_required: bool = True
    quote_stale_minutes: int = 15
    take_profit_min_pct: Decimal = Decimal("0.50")
    take_profit_max_pct: Decimal = Decimal("0.75")
    stop_loss_multiple: Decimal = Decimal("2.00")
    delta_exit_abs: Decimal = Decimal("0.30")
    expiration_risk_dte: int = 7


class RiskLimitsRead(RiskLimitsBase):
    id: uuid.UUID
    updated_at: datetime


class RiskLimitsUpdate(BaseModel):
    model_config = json_model_config

    max_loss_per_trade: Decimal | None = None
    max_portfolio_max_loss: Decimal | None = None
    max_open_positions: int | None = None
    max_short_delta_abs: Decimal | None = None
    max_daily_loss: Decimal | None = None
    min_credit_pct_of_width: Decimal | None = None
    min_return_on_risk: Decimal | None = None
    target_short_delta_min: Decimal | None = None
    target_short_delta_max: Decimal | None = None
    target_dte: int | None = None
    min_dte: int | None = None
    max_dte: int | None = None
    allowed_expiration_types: list[str] | None = None
    live_trading_enabled: bool | None = None
    manual_approval_required: bool | None = None
    quote_stale_minutes: int | None = None
    take_profit_min_pct: Decimal | None = None
    take_profit_max_pct: Decimal | None = None
    stop_loss_multiple: Decimal | None = None
    delta_exit_abs: Decimal | None = None
    expiration_risk_dte: int | None = None

    @model_validator(mode="after")
    def _reject_explicit_nulls(self) -> "RiskLimitsUpdate":
        # Fields are optional so a partial update can omit them, but every
        # risk-limit column is non-nullable: an explicit JSON null would be
        # setattr'd onto the row and fail the commit with a 500. Reject it
        # as the 422 it is; omitting the field leaves it unchanged.
        null_fields = sorted(
            field for field in self.model_fields_set if getattr(self, field) is None
        )
        if null_fields:
            raise ValueError(
                f"risk limit fields must not be null: {', '.join(null_fields)}"
            )
        return self


class RiskDecision(BaseModel):
    model_config = json_model_config

    approved: bool
    hard_blocks: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    metrics: dict[str, Any] = Field(default_factory=dict)


class OrderLeg(BaseModel):
    model_config = json_model_config

    action: Literal["SELL_TO_OPEN", "BUY_TO_OPEN", "SELL_TO_CLOSE", "BUY_TO_CLOSE"]
    option_type: Literal["PUT", "CALL"]
    strike: Decimal
    expiration: date
    quantity: int
    broker_contract_id: str | None = None
    delta: Decimal | None = None


class SpreadOrder(BaseModel):
    model_config = json_model_config

    strategy: Literal["BULL_PUT_SPREAD"] = "BULL_PUT_SPREAD"
    underlying: Literal["SPX"] = "SPX"
    quantity: int = 1
    price_type: Literal["NET_CREDIT", "MARKET"] = "NET_CREDIT"
    limit_price: Decimal
    time_in_force: Literal["DAY"] = "DAY"
    candidate_id: uuid.UUID | None = None
    manual_approval_id: uuid.UUID | None = None
    dry_run: bool = False
    legs: list[OrderLeg]


class OrderPreview(BaseModel):
    model_config = json_model_config

    approved: bool
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    estimated_max_loss: Decimal | None = None
    estimated_credit: Decimal | None = None


class OrderResult(BaseModel):
    model_config = json_model_config

    accepted: bool
    status: str
    order_id: uuid.UUID | None = None
    position_id: uuid.UUID | None = None
    fill_price: Decimal | None = None
    errors: list[str] = Field(default_factory=list)


class CancelResult(BaseModel):
    model_config = json_model_config

    accepted: bool
    order_id: str
    status: str
    errors: list[str] = Field(default_factory=list)


class PositionRead(BaseModel):
    model_config = json_model_config

    id: uuid.UUID
    strategy: str
    underlying: str
    expiration: date
    expiration_type: str
    quantity: int
    short_strike: Decimal
    long_strike: Decimal
    entry_credit: Decimal
    entry_time: datetime
    current_mark: Decimal | None
    unrealized_pnl: Decimal | None
    realized_pnl: Decimal | None
    percent_max_profit_captured: Decimal | None
    short_delta: Decimal | None
    net_delta: Decimal | None
    distance_to_short_strike_pct: Decimal | None
    max_loss: Decimal | None
    status: str
    exit_signal: str | None
    broker_order_id: str | None
    broker_position_id: str | None
    created_at: datetime
    updated_at: datetime


class OrderRead(BaseModel):
    model_config = json_model_config

    id: uuid.UUID
    position_id: uuid.UUID | None
    order_type: str
    status: str
    quantity: int
    limit_price: Decimal
    broker_order_id: str | None
    legs: list[dict[str, Any]]
    submitted_at: datetime
    filled_at: datetime | None
    fill_price: Decimal | None
    error_message: str | None


class AuditLogRead(BaseModel):
    model_config = json_model_config

    id: uuid.UUID
    event_type: str
    entity_type: str | None
    entity_id: str | None
    details: dict[str, Any]
    created_at: datetime


class ScanResponse(BaseModel):
    model_config = json_model_config

    symbol: str
    spot_price: Decimal
    candidates_created: int
    candidates: list[CandidateRead]

