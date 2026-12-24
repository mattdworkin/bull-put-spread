"""Entry/exit timing signals for SPX bull put spreads.

This is the indicator layer: given the scanner's candidates it answers
"is now a good time to enter?", and given an open paper position plus the
risk limits it answers "should I exit, and at what levels?".

The logic is real; in v1 the quotes feeding it are mock data
(MARKET_DATA_MODE=mock is the only mode). Every surface that shows these
signals must label the data as mock.
"""

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, InvalidOperation

# Entry verdict thresholds on the scanner's 0-100 total_score.
ENTER_MIN_SCORE = Decimal("70")
WATCH_MIN_SCORE = Decimal("55")


def _finite(value) -> Decimal | None:
    """value as a finite Decimal, else None.

    Decimal('NaN') comparisons raise InvalidOperation and a zero width
    divides by zero, so one corrupt candidate/position metric used to
    crash the whole signal instead of just being unusable.
    """
    try:
        number = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        return None
    return number if number.is_finite() else None


@dataclass
class EntrySignal:
    verdict: str  # ENTER | WATCH | NO_TRADE
    best_score: Decimal | None
    candidate_count: int
    reasons: list[str] = field(default_factory=list)


@dataclass
class ExitSignal:
    verdict: str  # HOLD | TAKE_PROFIT | STOP_LOSS | DELTA_BREACH | EXPIRATION_RISK
    reasons: list[str] = field(default_factory=list)
    take_profit_price: Decimal | None = None
    stop_loss_price: Decimal | None = None
    delta_limit: Decimal | None = None
    dte: int | None = None


def entry_signal(candidates: list) -> EntrySignal:
    """Score current entry conditions from scanner candidates.

    Candidates already passed the hard filters (35-55 DTE, PM-settled,
    short delta -0.20..-0.10, credit >= 20% of width, return on risk
    >= 8%), so the verdict grades how good the best setup is, not
    whether it is allowed.
    """
    if not candidates:
        return EntrySignal(
            verdict="NO_TRADE",
            best_score=None,
            candidate_count=0,
            reasons=["no candidate passed the entry filters (DTE, delta, credit, return on risk)"],
        )

    scored = [c for c in candidates if _finite(c.total_score) is not None]
    if not scored:
        return EntrySignal(
            verdict="NO_TRADE",
            best_score=None,
            candidate_count=len(candidates),
            reasons=["no candidate has a usable (finite) total score"],
        )
    best = max(scored, key=lambda c: _finite(c.total_score))
    width, credit = _finite(best.width), _finite(best.credit_mid)
    credit_pct = (f"{(credit / width * 100):.0f}% of width"
                  if width is not None and width > 0 and credit is not None
                  else "width unavailable")
    reasons = [
        f"best candidate score {best.total_score:.0f}/100 "
        f"({best.short_strike:.0f}/{best.long_strike:.0f} put spread, {best.dte} DTE)",
        f"credit {best.credit_mid} on {best.width:.0f} width "
        f"({credit_pct}), "
        f"return on risk {(best.return_on_risk * 100):.1f}%",
        f"short delta {best.short_delta}, breakeven {best.breakeven}, "
        f"max loss {best.max_loss} per contract",
        f"{len(candidates)} candidate(s) passed the filters",
    ]
    if best.warnings:
        reasons.append("warnings: " + "; ".join(best.warnings))

    if best.total_score >= ENTER_MIN_SCORE:
        verdict = "ENTER"
    elif best.total_score >= WATCH_MIN_SCORE:
        verdict = "WATCH"
        reasons.append(f"score below the {ENTER_MIN_SCORE:.0f} entry threshold; wait for a better setup")
    else:
        verdict = "NO_TRADE"
        reasons.append(f"score below the {WATCH_MIN_SCORE:.0f} watch threshold; conditions are poor")
    return EntrySignal(verdict=verdict, best_score=best.total_score, candidate_count=len(candidates), reasons=reasons)


def exit_signal(position, limits, today: date | None = None) -> ExitSignal:
    """Exit guidance for one open paper position, using the risk limits.

    Mirrors PositionMonitor's triggers (take profit, stop loss, delta
    breach, expiration risk) and reports the actual price levels so the
    decision is visible before any trigger fires.
    """
    today = today or date.today()
    dte = max(0, (position.expiration - today).days)
    take_profit_price = position.entry_credit * (Decimal("1") - limits.take_profit_min_pct)
    stop_loss_price = position.entry_credit * limits.stop_loss_multiple
    signal = ExitSignal(
        verdict="HOLD",
        take_profit_price=take_profit_price,
        stop_loss_price=stop_loss_price,
        delta_limit=limits.delta_exit_abs,
        dte=dte,
    )

    captured = _finite(position.percent_max_profit_captured)
    mark = _finite(position.current_mark)
    short_delta = _finite(position.short_delta)
    if captured is not None and captured >= limits.take_profit_min_pct:
        signal.verdict = "TAKE_PROFIT"
        signal.reasons.append(
            f"captured {(captured * 100):.0f}% of max profit "
            f"(target {(limits.take_profit_min_pct * 100):.0f}-{(limits.take_profit_max_pct * 100):.0f}%)"
        )
    elif mark is not None and mark >= stop_loss_price:
        signal.verdict = "STOP_LOSS"
        signal.reasons.append(f"mark {mark} reached stop {stop_loss_price} ({limits.stop_loss_multiple}x entry credit)")
    elif short_delta is not None and abs(short_delta) > limits.delta_exit_abs:
        signal.verdict = "DELTA_BREACH"
        signal.reasons.append(f"short delta {position.short_delta} beyond exit limit {limits.delta_exit_abs}")
    elif dte <= limits.expiration_risk_dte:
        signal.verdict = "EXPIRATION_RISK"
        signal.reasons.append(f"{dte} DTE remaining (exit by {limits.expiration_risk_dte} DTE)")

    if signal.verdict == "HOLD":
        bits = [f"{dte} DTE"]
        if captured is not None:
            bits.append(f"captured {(captured * 100):.0f}% of max profit")
        if mark is not None:
            bits.append(f"mark {mark} vs take-profit {take_profit_price:.2f} / stop {stop_loss_price:.2f}")
        if short_delta is not None:
            bits.append(f"short delta {position.short_delta} (exit beyond {limits.delta_exit_abs})")
        signal.reasons.append("; ".join(bits))
    return signal
