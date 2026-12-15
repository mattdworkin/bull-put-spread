from decimal import Decimal
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AuditLog, OptionSnapshot, Position, SpreadCandidate
from app.routers._converters import candidate_row_to_service_candidate
from app.schemas.trading import CandidateRead, OrderResult, ScanResponse
from app.services.broker import SpreadOrderBuilder, get_broker
from app.services.market_data import get_market_data_provider
from app.services.risk import RiskEngine, get_or_create_risk_limits
from app.services.scanner import BullPutSpreadScanner, ScannerConfig

router = APIRouter(prefix="/api/candidates", tags=["candidates"])

# A candidate's lifecycle is WATCHING -> APPROVED/REJECTED -> PAPER_TRADED
# (or PAPER_REJECTED when the broker refuses the order). Once paper-traded,
# the decision is history: re-approving, re-rejecting, or trading it again
# must not silently rewrite it or open a duplicate position.
_PRE_TRADE_STATUSES = frozenset({"WATCHING", "APPROVED", "REJECTED"})
_TRADABLE_STATUSES = frozenset({"WATCHING", "APPROVED"})


def _require_status(row: SpreadCandidate, allowed: frozenset, action: str) -> None:
    """Reject a transition that does not apply to the candidate's state.

    409, not 400: the request is well-formed but conflicts with the
    candidate's current lifecycle state.
    """
    if row.status not in allowed:
        raise HTTPException(
            status_code=409,
            detail=f"cannot {action} candidate in status {row.status}",
        )


@router.post("", include_in_schema=False)
def forbidden_post_candidates():
    raise HTTPException(status_code=405, detail="use POST /api/scan")


@router.get("", response_model=list[CandidateRead])
def list_candidates(db: Session = Depends(get_db)):
    rows = db.scalars(select(SpreadCandidate).order_by(SpreadCandidate.created_at.desc())).all()
    return [CandidateRead.model_validate(row) for row in rows]


@router.get("/{candidate_id}", response_model=CandidateRead)
def get_candidate(candidate_id: UUID, db: Session = Depends(get_db)):
    return CandidateRead.model_validate(_get_candidate(candidate_id, db))


@router.post("/{candidate_id}/approve", response_model=CandidateRead)
def approve_candidate(candidate_id: UUID, db: Session = Depends(get_db)):
    row = _get_candidate(candidate_id, db)
    _require_status(row, _PRE_TRADE_STATUSES, "approve")
    row.status = "APPROVED"
    db.add(AuditLog(event_type="APPROVE", entity_type="candidate", entity_id=str(row.id), details={"manual": True}))
    db.commit()
    db.refresh(row)
    return CandidateRead.model_validate(row)


@router.post("/{candidate_id}/reject", response_model=CandidateRead)
def reject_candidate(candidate_id: UUID, db: Session = Depends(get_db)):
    row = _get_candidate(candidate_id, db)
    _require_status(row, _PRE_TRADE_STATUSES, "reject")
    row.status = "REJECTED"
    db.add(AuditLog(event_type="REJECT", entity_type="candidate", entity_id=str(row.id), details={"manual": True}))
    db.commit()
    db.refresh(row)
    return CandidateRead.model_validate(row)


@router.post("/{candidate_id}/paper-trade", response_model=OrderResult)
def paper_trade_candidate(candidate_id: UUID, quantity: Annotated[int, Query(ge=1)] = 1, db: Session = Depends(get_db)):
    # Query(ge=1) covers HTTP callers; the CLI calls this directly,
    # bypassing FastAPI validation. Reject before any risk check or
    # audit write: the order builder's ValueError would otherwise
    # surface as a 500 (HTTP) or a traceback (CLI).
    if quantity < 1:
        raise HTTPException(status_code=422, detail="quantity must be at least 1")
    row = _get_candidate(candidate_id, db)
    _require_status(row, _TRADABLE_STATUSES, "paper-trade")
    short_snapshot = _latest_snapshot(row.short_put_contract_id, db)
    long_snapshot = _latest_snapshot(row.long_put_contract_id, db)
    candidate = candidate_row_to_service_candidate(row, short_snapshot, long_snapshot)
    limits = get_or_create_risk_limits(db)
    positions = db.scalars(select(Position)).all()
    decision = RiskEngine().validate_candidate(candidate, limits, positions)
    if not decision.approved:
        db.add(
            AuditLog(
                event_type="RISK_BLOCK",
                entity_type="candidate",
                entity_id=str(row.id),
                details=decision.model_dump(mode="json"),
            )
        )
        db.commit()
        raise HTTPException(status_code=400, detail=decision.model_dump(mode="json"))

    order = SpreadOrderBuilder().build_opening_order(candidate, quantity=quantity, candidate_id=row.id)
    result = get_broker(db).place_order(order)
    row.status = "PAPER_TRADED" if result.accepted else "PAPER_REJECTED"
    db.add(
        AuditLog(
            event_type="PAPER_TRADE",
            entity_type="candidate",
            entity_id=str(row.id),
            details=result.model_dump(mode="json"),
        )
    )
    db.commit()
    return result


scan_router = APIRouter(tags=["scan"])


@scan_router.post("/api/scan", response_model=ScanResponse)
def scan(db: Session = Depends(get_db)):
    provider = get_market_data_provider()
    quote = provider.get_underlying_price("SPX")
    chain = provider.get_option_chain("SPX")
    limits = get_or_create_risk_limits(db)
    for contract in chain:
        db.add(
            OptionSnapshot(
                underlying=contract.underlying,
                spot_price=quote.price,
                expiration=contract.expiration,
                expiration_type=contract.expiration_type,
                strike=contract.strike,
                option_type=contract.option_type,
                bid=contract.bid,
                ask=contract.ask,
                mid=contract.mid,
                delta=contract.delta,
                theta=contract.theta,
                vega=contract.vega,
                gamma=contract.gamma,
                volume=contract.volume,
                open_interest=contract.open_interest,
                broker_contract_id=contract.broker_contract_id,
                captured_at=contract.last_updated,
            )
        )
    scanner_config = ScannerConfig(
        min_dte=limits.min_dte,
        max_dte=limits.max_dte,
        target_dte=limits.target_dte,
        allowed_expiration_types=tuple(limits.allowed_expiration_types or ["PM"]),
        target_short_delta_min=limits.target_short_delta_min,
        target_short_delta_max=limits.target_short_delta_max,
        min_credit_pct_of_width=limits.min_credit_pct_of_width,
        min_return_on_risk=limits.min_return_on_risk,
        quote_stale_minutes=limits.quote_stale_minutes,
    )
    candidates = BullPutSpreadScanner().scan("SPX", chain, quote.price, scanner_config)
    rows: list[SpreadCandidate] = []
    for candidate in candidates:
        row = SpreadCandidate(
            underlying=candidate.underlying,
            expiration=candidate.expiration,
            expiration_type=candidate.expiration_type,
            dte=candidate.dte,
            short_put_contract_id=candidate.short_put.broker_contract_id or "",
            long_put_contract_id=candidate.long_put.broker_contract_id or "",
            short_strike=candidate.short_put.strike,
            long_strike=candidate.long_put.strike,
            width=candidate.width,
            credit_mid=candidate.credit_mid,
            credit_bid=candidate.credit_bid,
            credit_ask=candidate.credit_ask,
            max_profit=candidate.max_profit,
            max_loss=candidate.max_loss,
            breakeven=candidate.breakeven,
            return_on_risk=candidate.return_on_risk,
            short_delta=candidate.short_delta,
            net_delta=candidate.net_delta,
            distance_to_short_strike_pct=candidate.distance_to_short_strike_pct,
            liquidity_score=candidate.liquidity_score,
            risk_score=candidate.risk_score,
            total_score=candidate.total_score,
            warnings=candidate.warnings,
        )
        db.add(row)
        rows.append(row)
    db.flush()
    db.add(
        AuditLog(
            event_type="SCAN",
            entity_type="candidate",
            details={"symbol": "SPX", "spot_price": float(quote.price), "candidates_created": len(rows)},
        )
    )
    db.commit()
    for row in rows:
        db.refresh(row)
    return ScanResponse(
        symbol="SPX",
        spot_price=quote.price,
        candidates_created=len(rows),
        candidates=[CandidateRead.model_validate(row) for row in rows],
    )


def _get_candidate(candidate_id: UUID, db: Session) -> SpreadCandidate:
    row = db.get(SpreadCandidate, candidate_id)
    if row is None:
        raise HTTPException(status_code=404, detail="candidate not found")
    return row


def _latest_snapshot(contract_id: str, db: Session) -> OptionSnapshot:
    row = db.scalar(
        select(OptionSnapshot)
        .where(OptionSnapshot.broker_contract_id == contract_id)
        .order_by(OptionSnapshot.captured_at.desc())
    )
    if row is None:
        raise HTTPException(status_code=404, detail=f"option snapshot not found for {contract_id}")
    return row
