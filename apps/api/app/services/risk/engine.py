from datetime import datetime, timezone
from decimal import Decimal
from typing import Iterable

from app.schemas import BullPutSpreadCandidate, RiskDecision
from app.services.calculations import calculate_max_loss, is_quote_stale, to_decimal


OPEN_POSITION_STATUSES = {
    "WATCHING",
    "ORDER_PENDING",
    "OPEN",
    "TAKE_PROFIT_SIGNAL",
    "STOP_LOSS_SIGNAL",
    "DELTA_BREACH_SIGNAL",
    "EXPIRATION_RISK_SIGNAL",
    "CLOSING_ORDER_PENDING",
}


class RiskEngine:
    def validate_candidate(
        self,
        candidate: BullPutSpreadCandidate,
        limits: object,
        open_positions: Iterable[object],
        daily_realized_pnl: Decimal = Decimal("0"),
        open_order_risk: Decimal = Decimal("0"),
    ) -> RiskDecision:
        hard_blocks: list[str] = []
        warnings: list[str] = list(candidate.warnings)
        positions = [position for position in open_positions if getattr(position, "status", "OPEN") in OPEN_POSITION_STATUSES]

        if candidate.short_put is None:
            hard_blocks.append("short put is missing")
        if candidate.long_put is None:
            hard_blocks.append("long put is missing")
        if candidate.max_loss is None or candidate.max_loss <= 0:
            hard_blocks.append("max loss cannot be calculated")
        # The checks below must not dereference/divide by the values just
        # hard-blocked as missing/invalid: a corrupt candidate should get
        # a blocked RiskDecision, not crash the validation it failed.
        credit_pct_of_width = (
            candidate.credit_mid / candidate.width
            if candidate.width is not None and candidate.width > 0
            else None
        )
        if credit_pct_of_width is None:
            hard_blocks.append("spread width cannot be calculated")

        now = datetime.now(timezone.utc)
        stale_minutes = int(self._limit(limits, "quote_stale_minutes", 15))
        legs = [leg for leg in (candidate.short_put, candidate.long_put) if leg is not None]
        if any(is_quote_stale(leg.last_updated, stale_minutes, now) for leg in legs):
            hard_blocks.append("quote data is stale")

        allowed_expiration_types = set(self._limit(limits, "allowed_expiration_types", ["PM"]) or [])
        if candidate.expiration_type not in allowed_expiration_types:
            hard_blocks.append("expiration type is not allowed")

        per_trade_limit = to_decimal(self._limit(limits, "max_loss_per_trade", Decimal("5000")))
        if candidate.max_loss is not None and candidate.max_loss > per_trade_limit:
            hard_blocks.append("max loss exceeds per-trade limit")

        min_credit_pct = to_decimal(self._limit(limits, "min_credit_pct_of_width", Decimal("0.20")))
        if credit_pct_of_width is not None and credit_pct_of_width < min_credit_pct:
            hard_blocks.append("credit is below minimum")

        min_return = to_decimal(self._limit(limits, "min_return_on_risk", Decimal("0.08")))
        if candidate.return_on_risk < min_return:
            hard_blocks.append("return on risk is below minimum")

        if len(positions) >= int(self._limit(limits, "max_open_positions", 5)):
            hard_blocks.append("max open positions limit would be exceeded")

        if self._is_duplicate(candidate, positions):
            hard_blocks.append("candidate duplicates an existing open position")

        portfolio_max_loss = (
            self._portfolio_max_loss(positions)
            + (candidate.max_loss if candidate.max_loss is not None else Decimal("0"))
            + to_decimal(open_order_risk)
        )
        portfolio_cap = to_decimal(self._limit(limits, "max_portfolio_max_loss", Decimal("25000")))
        if portfolio_max_loss > portfolio_cap:
            hard_blocks.append("portfolio max loss would exceed limit")

        short_delta_abs = self._short_delta_abs(positions) + abs(candidate.short_delta)
        max_short_delta_abs = to_decimal(self._limit(limits, "max_short_delta_abs", Decimal("1.00")))
        if short_delta_abs > max_short_delta_abs:
            hard_blocks.append("short delta exposure would exceed limit")

        max_daily_loss = to_decimal(self._limit(limits, "max_daily_loss", Decimal("5000")))
        if daily_realized_pnl <= -max_daily_loss:
            hard_blocks.append("daily loss limit has been reached")

        metrics = {
            "candidate_max_loss": candidate.max_loss,
            "candidate_credit_pct_of_width": credit_pct_of_width,
            "candidate_return_on_risk": candidate.return_on_risk,
            "portfolio_max_loss_after_trade": portfolio_max_loss,
            "open_positions": len(positions),
            "short_delta_abs_after_trade": short_delta_abs,
        }
        return RiskDecision(approved=not hard_blocks, hard_blocks=hard_blocks, warnings=warnings, metrics=metrics)

    @staticmethod
    def _limit(limits: object, name: str, default: object) -> object:
        value = getattr(limits, name, None)
        return default if value is None else value

    def _is_duplicate(self, candidate: BullPutSpreadCandidate, positions: list[object]) -> bool:
        if candidate.short_put is None or candidate.long_put is None:
            return False
        for position in positions:
            if (
                getattr(position, "underlying", None) == candidate.underlying
                and getattr(position, "expiration", None) == candidate.expiration
                and to_decimal(getattr(position, "short_strike", 0)) == candidate.short_put.strike
                and to_decimal(getattr(position, "long_strike", 0)) == candidate.long_put.strike
            ):
                return True
        return False

    def _portfolio_max_loss(self, positions: list[object]) -> Decimal:
        total = Decimal("0")
        for position in positions:
            if getattr(position, "max_loss", None) is not None:
                total += to_decimal(getattr(position, "max_loss"))
                continue
            width = to_decimal(getattr(position, "short_strike", 0)) - to_decimal(getattr(position, "long_strike", 0))
            credit = to_decimal(getattr(position, "entry_credit", 0))
            quantity = int(getattr(position, "quantity", 1))
            total += calculate_max_loss(width, credit, quantity)
        return total

    def _short_delta_abs(self, positions: list[object]) -> Decimal:
        total = Decimal("0")
        for position in positions:
            quantity = Decimal(int(getattr(position, "quantity", 1)))
            total += abs(to_decimal(getattr(position, "short_delta", 0) or 0)) * quantity
        return total
