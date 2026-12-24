from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from app.services.calculations import (
    calculate_distance_to_short_strike_pct,
    calculate_max_profit,
    calculate_percent_max_profit_captured,
    calculate_return_on_risk,
    is_quote_stale,
    to_decimal,
)

NOW = datetime(2026, 12, 19, 12, 0, tzinfo=timezone.utc)


def test_fresh_and_stale_quotes():
    assert not is_quote_stale(NOW - timedelta(minutes=14), 15, NOW)
    assert is_quote_stale(NOW - timedelta(minutes=16), 15, NOW)


def test_naive_timestamps_are_read_as_utc_on_both_sides():
    # A naive `now` against an aware quote time used to raise TypeError.
    assert is_quote_stale(NOW - timedelta(minutes=16), 15,
                           NOW.replace(tzinfo=None))
    assert not is_quote_stale((NOW - timedelta(minutes=1)).replace(tzinfo=None),
                              15, NOW)
    assert is_quote_stale((NOW - timedelta(minutes=16)).replace(tzinfo=None),
                          15, NOW.replace(tzinfo=None))


def test_non_finite_inputs_are_rejected_at_the_boundary():
    # NaN/Infinity used to slip past the <= 0 guards and raise
    # decimal.InvalidOperation inside quantize(); now a clear ValueError.
    for bad in (Decimal("NaN"), Decimal("Infinity"), Decimal("-Infinity"),
                float("nan"), float("inf"), "nan", "-inf"):
        with pytest.raises(ValueError):
            to_decimal(bad)
    with pytest.raises(ValueError):
        calculate_max_profit(Decimal("Infinity"))
    with pytest.raises(ValueError):
        calculate_return_on_risk(Decimal("100"), Decimal("NaN"))
    with pytest.raises(ValueError):
        calculate_distance_to_short_strike_pct(Decimal("NaN"), Decimal("90"))
    with pytest.raises(ValueError):
        calculate_percent_max_profit_captured(Decimal("NaN"), Decimal("0.5"))


def test_finite_calculations_unchanged():
    assert calculate_max_profit(Decimal("1.25")) == Decimal("125.00")
    assert calculate_return_on_risk(Decimal("125"), Decimal("375")) == Decimal("0.3333")
    assert calculate_return_on_risk(Decimal("125"), Decimal("0")) == Decimal("0")
