from app.models import OptionSnapshot, SpreadCandidate
from app.schemas import BullPutSpreadCandidate, OptionContract


def option_snapshot_to_contract(snapshot: OptionSnapshot) -> OptionContract:
    return OptionContract(
        symbol=snapshot.broker_contract_id or f"{snapshot.underlying}-{snapshot.expiration}-{snapshot.strike}",
        underlying="SPX",
        expiration=snapshot.expiration,
        expiration_type=snapshot.expiration_type,  # type: ignore[arg-type]
        dte=max(0, (snapshot.expiration - snapshot.captured_at.date()).days),
        strike=snapshot.strike,
        option_type=snapshot.option_type,  # type: ignore[arg-type]
        bid=snapshot.bid,
        ask=snapshot.ask,
        mid=snapshot.mid,
        delta=snapshot.delta,
        theta=snapshot.theta,
        vega=snapshot.vega,
        gamma=snapshot.gamma,
        volume=snapshot.volume,
        open_interest=snapshot.open_interest,
        broker_contract_id=snapshot.broker_contract_id,
        last_updated=snapshot.captured_at,
    )


def candidate_row_to_service_candidate(
    row: SpreadCandidate,
    short_snapshot: OptionSnapshot,
    long_snapshot: OptionSnapshot,
) -> BullPutSpreadCandidate:
    return BullPutSpreadCandidate(
        underlying="SPX",
        expiration=row.expiration,
        expiration_type=row.expiration_type,  # type: ignore[arg-type]
        dte=row.dte,
        short_put=option_snapshot_to_contract(short_snapshot),
        long_put=option_snapshot_to_contract(long_snapshot),
        width=row.width,
        credit_mid=row.credit_mid,
        credit_bid=row.credit_bid,
        credit_ask=row.credit_ask,
        max_profit=row.max_profit,
        max_loss=row.max_loss,
        breakeven=row.breakeven,
        return_on_risk=row.return_on_risk,
        short_delta=row.short_delta,
        net_delta=row.net_delta,
        distance_to_short_strike_pct=row.distance_to_short_strike_pct,
        liquidity_score=row.liquidity_score,
        risk_score=row.risk_score,
        total_score=row.total_score,
        warnings=row.warnings or [],
    )

