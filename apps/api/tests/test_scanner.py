from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from app.schemas import OptionContract
from app.services.market_data import MockMarketDataProvider
from app.services.scanner import BullPutSpreadScanner, ScannerConfig


def test_scanner_generates_sorted_pm_45_dte_candidates():
    provider = MockMarketDataProvider()
    chain = provider.get_option_chain("SPX")
    quote = provider.get_underlying_price("SPX")

    candidates = BullPutSpreadScanner().scan("SPX", chain, quote.price)

    assert candidates
    assert candidates == sorted(candidates, key=lambda item: item.total_score, reverse=True)
    assert {candidate.expiration_type for candidate in candidates} == {"PM"}
    assert {candidate.dte for candidate in candidates} == {45}
    assert all(Decimal("-0.20") <= candidate.short_delta <= Decimal("-0.10") for candidate in candidates)
    assert all(candidate.width in {Decimal("25"), Decimal("50"), Decimal("100")} for candidate in candidates)


def test_scanner_filters_by_dte_and_expiration_type():
    provider = MockMarketDataProvider()
    chain = provider.get_option_chain("SPX")
    quote = provider.get_underlying_price("SPX")

    candidates = BullPutSpreadScanner().scan(
        "SPX",
        chain,
        quote.price,
        ScannerConfig(min_dte=50, max_dte=55, target_dte=52),
    )

    assert candidates
    assert {candidate.dte for candidate in candidates} == {52}
    assert {candidate.expiration_type for candidate in candidates} == {"PM"}


def test_scanner_calculates_spread_math():
    candidate = BullPutSpreadScanner().scan(
        "SPX",
        MockMarketDataProvider().get_option_chain("SPX"),
        Decimal("5300"),
    )[0]

    assert candidate.max_profit == candidate.credit_mid * Decimal("100")
    assert candidate.max_loss == (candidate.width - candidate.credit_mid) * Decimal("100")
    assert candidate.breakeven == candidate.short_put.strike - candidate.credit_mid
    assert candidate.return_on_risk == (candidate.max_profit / candidate.max_loss).quantize(Decimal("0.0001"))


def test_scanner_rejects_stale_quotes():
    provider = MockMarketDataProvider()
    chain = provider.get_option_chain("SPX")
    stale = datetime.now(timezone.utc) - timedelta(minutes=30)
    chain = [contract.model_copy(update={"last_updated": stale}) for contract in chain]

    candidates = BullPutSpreadScanner().scan("SPX", chain, Decimal("5300"))

    assert candidates == []


def test_scanner_rejects_crossed_markets():
    provider = MockMarketDataProvider()
    chain = provider.get_option_chain("SPX")
    chain = [contract.model_copy(update={"bid": Decimal("10"), "ask": Decimal("9")}) for contract in chain]

    candidates = BullPutSpreadScanner().scan("SPX", chain, Decimal("5300"))

    assert candidates == []


def test_scanner_requires_long_leg():
    expiration = date.today() + timedelta(days=45)
    now = datetime.now(timezone.utc)
    short_put = _option(expiration, Decimal("5000"), Decimal("-0.15"), Decimal("25"), now)
    unrelated_long = _option(expiration, Decimal("4925"), Decimal("-0.05"), Decimal("8"), now)

    candidates = BullPutSpreadScanner().scan("SPX", [short_put, unrelated_long], Decimal("5300"))

    assert candidates == []


def _option(expiration, strike, delta, mid, now):
    return OptionContract(
        symbol=f"SPXW {expiration} P{strike}",
        underlying="SPX",
        expiration=expiration,
        expiration_type="PM",
        dte=45,
        strike=strike,
        option_type="PUT",
        bid=mid - Decimal("0.10"),
        ask=mid + Decimal("0.10"),
        mid=mid,
        delta=delta,
        volume=1000,
        open_interest=5000,
        broker_contract_id=f"MOCK-{strike}",
        last_updated=now,
    )
