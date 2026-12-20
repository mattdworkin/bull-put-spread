from datetime import datetime, timedelta, timezone

from app.services.calculations import is_quote_stale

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
