from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Position
from app.schemas import OptionContract
from app.services.calculations import (
    calculate_distance_to_short_strike_pct,
    calculate_net_delta,
    calculate_percent_max_profit_captured,
    calculate_unrealized_pnl,
    money,
)
from app.services.market_data import MarketDataProvider
from app.services.risk import get_or_create_risk_limits


class PositionMonitor:
    def __init__(self, db: Session, market_data_provider: MarketDataProvider) -> None:
        self.db = db
        self.market_data_provider = market_data_provider

    def refresh_open_positions(self) -> list[Position]:
        limits = get_or_create_risk_limits(self.db)
        quote = self.market_data_provider.get_underlying_price("SPX")
        chain = self.market_data_provider.get_option_chain("SPX")
        positions = self.db.scalars(
            select(Position).where(Position.status.in_(["OPEN", "TAKE_PROFIT_SIGNAL", "STOP_LOSS_SIGNAL", "DELTA_BREACH_SIGNAL", "EXPIRATION_RISK_SIGNAL"]))
        ).all()
        for position in positions:
            short_put = self._find_contract(chain, position.expiration, position.short_strike)
            long_put = self._find_contract(chain, position.expiration, position.long_strike)
            if short_put is None or long_put is None or short_put.mid is None or long_put.mid is None:
                position.exit_signal = "ERROR"
                position.status = "ERROR"
                continue
            current_mark = money(short_put.mid - long_put.mid)
            position.current_mark = current_mark
            position.unrealized_pnl = calculate_unrealized_pnl(position.entry_credit, current_mark, position.quantity)
            position.percent_max_profit_captured = calculate_percent_max_profit_captured(position.entry_credit, current_mark)
            position.short_delta = short_put.delta
            position.net_delta = calculate_net_delta(short_put.delta or Decimal("0"), long_put.delta or Decimal("0"))
            position.distance_to_short_strike_pct = calculate_distance_to_short_strike_pct(quote.price, position.short_strike)
            signal = self._exit_signal(position, short_put, limits)
            position.exit_signal = signal
            if signal:
                position.status = signal
        self.db.commit()
        return list(positions)

    def _exit_signal(self, position: Position, short_put: OptionContract, limits: object) -> str | None:
        captured = position.percent_max_profit_captured or Decimal("0")
        if captured >= getattr(limits, "take_profit_min_pct", Decimal("0.50")):
            return "TAKE_PROFIT_SIGNAL"
        if position.current_mark and position.current_mark >= position.entry_credit * getattr(limits, "stop_loss_multiple", Decimal("2.00")):
            return "STOP_LOSS_SIGNAL"
        if short_put.delta is not None and abs(short_put.delta) > getattr(limits, "delta_exit_abs", Decimal("0.30")):
            return "DELTA_BREACH_SIGNAL"
        if self._dte(position.expiration) <= getattr(limits, "expiration_risk_dte", 7):
            return "EXPIRATION_RISK_SIGNAL"
        return None

    def _find_contract(self, chain: list[OptionContract], expiration: date, strike: Decimal) -> OptionContract | None:
        for contract in chain:
            if contract.option_type == "PUT" and contract.expiration == expiration and contract.strike == strike:
                return contract
        return None

    @staticmethod
    def _dte(expiration: date) -> int:
        return max(0, (expiration - date.today()).days)

