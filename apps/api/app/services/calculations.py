from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP

SPX_MULTIPLIER = Decimal("100")


def to_decimal(value: object) -> Decimal:
    result = value if isinstance(value, Decimal) else Decimal(str(value))
    # NaN slips past every <= 0 guard below and Infinity/NaN then blow up
    # inside quantize() as decimal.InvalidOperation, far from the bad
    # input. Reject non-finite values here, at the boundary, instead of
    # inventing a 0 that would read as a real quote/risk number.
    if not result.is_finite():
        raise ValueError(f"non-finite numeric value: {value!r}")
    return result


def money(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def ratio(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


def calculate_max_profit(credit: Decimal, quantity: int = 1) -> Decimal:
    """Return the max profit for an SPX credit spread in dollars."""
    return money(to_decimal(credit) * SPX_MULTIPLIER * Decimal(quantity))


def calculate_max_loss(width: Decimal, credit: Decimal, quantity: int = 1) -> Decimal:
    """Return the defined max loss for an SPX vertical credit spread in dollars."""
    return money((to_decimal(width) - to_decimal(credit)) * SPX_MULTIPLIER * Decimal(quantity))


def calculate_breakeven(short_strike: Decimal, credit: Decimal) -> Decimal:
    """Return the short put strike minus net credit for a bull put spread."""
    return money(to_decimal(short_strike) - to_decimal(credit))


def calculate_return_on_risk(max_profit: Decimal, max_loss: Decimal) -> Decimal:
    """Return max profit divided by max loss, guarding against invalid zero risk."""
    max_loss = to_decimal(max_loss)
    if max_loss <= 0:
        return Decimal("0")
    return ratio(to_decimal(max_profit) / max_loss)


def calculate_net_delta(short_put_delta: Decimal, long_put_delta: Decimal) -> Decimal:
    """Return position delta for one bull put spread: short put delta plus long hedge delta."""
    return ratio((-to_decimal(short_put_delta)) + to_decimal(long_put_delta))


def calculate_distance_to_short_strike_pct(spot_price: Decimal, short_strike: Decimal) -> Decimal:
    """Return percent cushion between SPX spot and the short strike."""
    spot_price = to_decimal(spot_price)
    if spot_price <= 0:
        return Decimal("0")
    return ratio(((spot_price - to_decimal(short_strike)) / spot_price) * Decimal("100"))


def calculate_unrealized_pnl(entry_credit: Decimal, current_mark: Decimal, quantity: int = 1) -> Decimal:
    """Return open spread P/L in dollars from received credit minus current debit-to-close mark."""
    return money((to_decimal(entry_credit) - to_decimal(current_mark)) * SPX_MULTIPLIER * Decimal(quantity))


def calculate_percent_max_profit_captured(entry_credit: Decimal, current_mark: Decimal) -> Decimal:
    """Return the percentage of the original credit captured by mark-to-market decay."""
    entry_credit = to_decimal(entry_credit)
    if entry_credit <= 0:
        return Decimal("0")
    return ratio((entry_credit - to_decimal(current_mark)) / entry_credit)


def is_quote_stale(last_updated: datetime, max_age_minutes: int, now: datetime | None = None) -> bool:
    now = now or datetime.now(timezone.utc)
    # Naive timestamps are read as UTC on both sides; normalizing only
    # last_updated made a naive `now` raise TypeError against an aware
    # quote time (and vice versa the subtraction was already safe).
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    if last_updated.tzinfo is None:
        last_updated = last_updated.replace(tzinfo=timezone.utc)
    return (now - last_updated).total_seconds() > max_age_minutes * 60

