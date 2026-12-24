from datetime import date, timedelta
from decimal import Decimal
from types import SimpleNamespace

from app.services.signals import entry_signal, exit_signal


def candidate(score: str):
    return SimpleNamespace(
        total_score=Decimal(score),
        short_strike=Decimal("5000"),
        long_strike=Decimal("4950"),
        dte=45,
        credit_mid=Decimal("12.50"),
        width=Decimal("50"),
        return_on_risk=Decimal("0.3333"),
        short_delta=Decimal("-0.15"),
        breakeven=Decimal("4987.50"),
        max_loss=Decimal("3750"),
        warnings=[],
    )


def limits():
    return SimpleNamespace(
        take_profit_min_pct=Decimal("0.50"),
        take_profit_max_pct=Decimal("0.75"),
        stop_loss_multiple=Decimal("2.00"),
        delta_exit_abs=Decimal("0.30"),
        expiration_risk_dte=7,
    )


def position(**overrides):
    base = dict(
        expiration=date.today() + timedelta(days=30),
        entry_credit=Decimal("10"),
        current_mark=Decimal("8"),
        percent_max_profit_captured=Decimal("0.20"),
        short_delta=Decimal("-0.15"),
    )
    base.update(overrides)
    return SimpleNamespace(**base)


def test_entry_signal_no_candidates_is_no_trade():
    signal = entry_signal([])
    assert signal.verdict == "NO_TRADE"
    assert signal.candidate_count == 0


def test_entry_signal_grades_best_candidate():
    assert entry_signal([candidate("82"), candidate("60")]).verdict == "ENTER"
    assert entry_signal([candidate("60")]).verdict == "WATCH"
    assert entry_signal([candidate("40")]).verdict == "NO_TRADE"


def test_exit_signal_hold_reports_levels():
    signal = exit_signal(position(), limits())
    assert signal.verdict == "HOLD"
    assert signal.take_profit_price == Decimal("5.00")
    assert signal.stop_loss_price == Decimal("20.00")
    assert signal.dte == 30


def test_exit_signal_triggers():
    assert exit_signal(position(percent_max_profit_captured=Decimal("0.55")), limits()).verdict == "TAKE_PROFIT"
    assert exit_signal(position(current_mark=Decimal("21")), limits()).verdict == "STOP_LOSS"
    assert exit_signal(position(short_delta=Decimal("-0.35")), limits()).verdict == "DELTA_BREACH"
    near = position(expiration=date.today() + timedelta(days=5))
    assert exit_signal(near, limits()).verdict == "EXPIRATION_RISK"


def test_entry_signal_corrupt_candidate_does_not_crash():
    # Zero width divided by zero in the reasons; a NaN score raised
    # decimal.InvalidOperation in max()/comparisons.
    zero_width = candidate("82")
    zero_width.width = Decimal("0")
    signal = entry_signal([zero_width])
    assert signal.verdict == "ENTER"
    assert any("width unavailable" in r for r in signal.reasons)
    nan_score = candidate("82")
    nan_score.total_score = Decimal("NaN")
    assert entry_signal([nan_score]).verdict == "NO_TRADE"
    # A corrupt candidate must not hide a usable one.
    assert entry_signal([nan_score, candidate("60")]).verdict == "WATCH"


def test_exit_signal_non_finite_metrics_do_not_crash():
    signal = exit_signal(
        position(percent_max_profit_captured=Decimal("NaN"),
                 current_mark=Decimal("Infinity"),
                 short_delta=Decimal("NaN")),
        limits(),
    )
    assert signal.verdict == "HOLD"
