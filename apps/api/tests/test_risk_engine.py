from decimal import Decimal

from app.models import Position, RiskLimit
from app.services.market_data import MockMarketDataProvider
from app.services.risk import RiskEngine
from app.services.scanner import BullPutSpreadScanner


def _candidate():
    provider = MockMarketDataProvider()
    return BullPutSpreadScanner().scan("SPX", provider.get_option_chain("SPX"), provider.get_underlying_price("SPX").price)[0]


def test_risk_engine_blocks_per_trade_max_loss():
    candidate = _candidate()
    limits = RiskLimit(max_loss_per_trade=Decimal("100"))

    decision = RiskEngine().validate_candidate(candidate, limits, [])

    assert not decision.approved
    assert "max loss exceeds per-trade limit" in decision.hard_blocks


def test_risk_engine_blocks_duplicate_open_position():
    candidate = _candidate()
    limits = RiskLimit()
    position = Position(
        underlying="SPX",
        expiration=candidate.expiration,
        expiration_type="PM",
        quantity=1,
        short_strike=candidate.short_put.strike,
        long_strike=candidate.long_put.strike,
        entry_credit=candidate.credit_mid,
        max_loss=candidate.max_loss,
        short_delta=candidate.short_delta,
        status="OPEN",
    )

    decision = RiskEngine().validate_candidate(candidate, limits, [position])

    assert not decision.approved
    assert "candidate duplicates an existing open position" in decision.hard_blocks


def test_risk_engine_blocks_minimum_credit_and_return():
    candidate = _candidate().model_copy(
        update={
            "credit_mid": Decimal("0.10"),
            "max_profit": Decimal("10"),
            "max_loss": Decimal("4990"),
            "return_on_risk": Decimal("0.002"),
        }
    )
    limits = RiskLimit(min_credit_pct_of_width=Decimal("0.20"), min_return_on_risk=Decimal("0.08"))

    decision = RiskEngine().validate_candidate(candidate, limits, [])

    assert not decision.approved
    assert "credit is below minimum" in decision.hard_blocks
    assert "return on risk is below minimum" in decision.hard_blocks


def test_risk_engine_blocks_portfolio_cap():
    candidate = _candidate()
    limits = RiskLimit(max_portfolio_max_loss=candidate.max_loss - Decimal("1"))

    decision = RiskEngine().validate_candidate(candidate, limits, [])

    assert not decision.approved
    assert "portfolio max loss would exceed limit" in decision.hard_blocks

