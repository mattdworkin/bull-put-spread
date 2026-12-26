from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models import Position
from app.schemas import OptionContract, SpreadOrder, UnderlyingQuote
from app.services.broker import PaperBroker, SpreadOrderBuilder
from app.services.market_data import MockMarketDataProvider
from app.services.monitor import PositionMonitor
from app.services.scanner import BullPutSpreadScanner


def _candidate():
    provider = MockMarketDataProvider()
    return BullPutSpreadScanner().scan("SPX", provider.get_option_chain("SPX"), provider.get_underlying_price("SPX").price)[0]


def test_order_builder_and_paper_broker_create_position(db_session: Session):
    candidate = _candidate()
    order = SpreadOrderBuilder().build_opening_order(candidate, quantity=1)

    result = PaperBroker(db_session).place_order(order)

    assert result.accepted
    assert result.status == "FILLED"
    assert result.order_id
    assert result.position_id


def test_paper_broker_rejects_market_orders(db_session: Session):
    order = SpreadOrder(
        underlying="SPX",
        quantity=1,
        price_type="MARKET",
        limit_price=Decimal("1"),
        legs=[],
    )

    result = PaperBroker(db_session).place_order(order)

    assert not result.accepted
    assert "market orders are not allowed" in result.errors
    assert "bull put spread requires exactly two legs" in result.errors


def test_paper_broker_rejects_missing_long_leg(db_session: Session):
    candidate = _candidate()
    order = SpreadOrderBuilder().build_opening_order(candidate)
    order.legs = order.legs[:1]

    result = PaperBroker(db_session).place_order(order)

    assert not result.accepted
    assert "bull put spread requires exactly two legs" in result.errors


def test_position_monitor_take_profit_signal(db_session: Session):
    expiration = date.today() + timedelta(days=45)
    position = Position(
        underlying="SPX",
        expiration=expiration,
        expiration_type="PM",
        quantity=1,
        short_strike=Decimal("5000"),
        long_strike=Decimal("4950"),
        entry_credit=Decimal("10"),
        current_mark=Decimal("10"),
        short_delta=Decimal("-0.15"),
        status="OPEN",
    )
    db_session.add(position)
    db_session.commit()

    refreshed = PositionMonitor(db_session, StaticProvider(expiration)).refresh_open_positions()

    assert refreshed[0].current_mark == Decimal("4.00")
    assert refreshed[0].unrealized_pnl == Decimal("600.00")
    assert refreshed[0].percent_max_profit_captured == Decimal("0.6000")
    assert refreshed[0].exit_signal == "TAKE_PROFIT_SIGNAL"


class StaticProvider:
    def __init__(self, expiration):
        self.expiration = expiration

    def get_underlying_price(self, symbol: str):
        return UnderlyingQuote(symbol=symbol, price=Decimal("5300"), last_updated=datetime.now(timezone.utc))

    def get_option_chain(self, symbol: str):
        now = datetime.now(timezone.utc)
        return [
            OptionContract(
                symbol="SPXW short",
                underlying="SPX",
                expiration=self.expiration,
                expiration_type="PM",
                dte=45,
                strike=Decimal("5000"),
                option_type="PUT",
                bid=Decimal("7.90"),
                ask=Decimal("8.10"),
                mid=Decimal("8.00"),
                delta=Decimal("-0.12"),
                volume=1000,
                open_interest=10000,
                broker_contract_id="SHORT",
                last_updated=now,
            ),
            OptionContract(
                symbol="SPXW long",
                underlying="SPX",
                expiration=self.expiration,
                expiration_type="PM",
                dte=45,
                strike=Decimal("4950"),
                option_type="PUT",
                bid=Decimal("3.90"),
                ask=Decimal("4.10"),
                mid=Decimal("4.00"),
                delta=Decimal("-0.08"),
                volume=1000,
                open_interest=10000,
                broker_contract_id="LONG",
                last_updated=now,
            ),
        ]



def test_order_builder_rejects_non_positive_or_non_finite_credit():
    import pytest

    candidate = _candidate()
    # An explicit zero limit used to fall through to credit_mid silently.
    for bad in (Decimal("0"), Decimal("-1.00"), Decimal("NaN"),
                Decimal("Infinity")):
        with pytest.raises(ValueError, match="finite and > 0"):
            SpreadOrderBuilder().build_opening_order(
                candidate, limit_price=bad)
    # Same for a corrupt candidate mid when no limit is given.
    corrupt = candidate.model_copy(update={"credit_mid": Decimal("NaN")})
    with pytest.raises(ValueError, match="finite and > 0"):
        SpreadOrderBuilder().build_opening_order(corrupt)
    # A valid explicit limit is used as given (rounded to cents).
    order = SpreadOrderBuilder().build_opening_order(
        candidate, limit_price=Decimal("1.234"))
    assert order.limit_price == Decimal("1.23")


def test_order_builder_rejects_credit_that_rounds_to_zero():
    import pytest

    candidate = _candidate()
    # Positive but under half a cent: passed the > 0 check, then
    # money() rounded it to a $0.00 NET_CREDIT limit price.
    for bad in (Decimal("0.001"), Decimal("0.004")):
        with pytest.raises(ValueError, match="rounds to"):
            SpreadOrderBuilder().build_opening_order(
                candidate, limit_price=bad)
    corrupt = candidate.model_copy(update={"credit_mid": Decimal("0.004")})
    with pytest.raises(ValueError, match="rounds to"):
        SpreadOrderBuilder().build_opening_order(corrupt)
    # Half a cent rounds half-up to the smallest real credit.
    order = SpreadOrderBuilder().build_opening_order(
        candidate, limit_price=Decimal("0.005"))
    assert order.limit_price == Decimal("0.01")
