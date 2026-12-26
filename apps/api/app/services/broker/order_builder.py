from decimal import Decimal
from uuid import UUID

from app.schemas import BullPutSpreadCandidate, OrderLeg, SpreadOrder
from app.services.calculations import money


class SpreadOrderBuilder:
    def build_opening_order(
        self,
        candidate: BullPutSpreadCandidate,
        quantity: int = 1,
        limit_price: Decimal | None = None,
        candidate_id: UUID | None = None,
        manual_approval_id: UUID | None = None,
        dry_run: bool = False,
    ) -> SpreadOrder:
        if quantity < 1:
            raise ValueError("quantity must be at least 1")
        # `limit_price or credit_mid` silently replaced an explicit
        # Decimal("0") limit with the mid credit, and a negative or
        # non-finite credit reached money()/the broker unchecked
        # (quantize raises InvalidOperation on NaN/Infinity). A
        # NET_CREDIT order needs a real, positive credit either way.
        credit = limit_price if limit_price is not None \
            else candidate.credit_mid
        if not credit.is_finite() or credit <= 0:
            raise ValueError(
                f"limit_price/credit must be finite and > 0, got {credit!r}")
        credit = money(credit)
        # A positive credit under half a cent (e.g. Decimal("0.004"))
        # passes the check above but rounds to a $0.00 limit price:
        # that is not a NET_CREDIT order anyone meant to place.
        if credit <= 0:
            raise ValueError(
                "limit_price/credit rounds to $0.00; a NET_CREDIT order "
                "needs a credit of at least $0.01")
        return SpreadOrder(
            strategy="BULL_PUT_SPREAD",
            underlying=candidate.underlying,
            quantity=quantity,
            price_type="NET_CREDIT",
            limit_price=credit,
            time_in_force="DAY",
            candidate_id=candidate_id,
            manual_approval_id=manual_approval_id,
            dry_run=dry_run,
            legs=[
                OrderLeg(
                    action="SELL_TO_OPEN",
                    option_type="PUT",
                    strike=candidate.short_put.strike,
                    expiration=candidate.expiration,
                    quantity=quantity,
                    broker_contract_id=candidate.short_put.broker_contract_id,
                    delta=candidate.short_put.delta,
                ),
                OrderLeg(
                    action="BUY_TO_OPEN",
                    option_type="PUT",
                    strike=candidate.long_put.strike,
                    expiration=candidate.expiration,
                    quantity=quantity,
                    broker_contract_id=candidate.long_put.broker_contract_id,
                    delta=candidate.long_put.delta,
                ),
            ],
        )

