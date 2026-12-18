from datetime import date
from decimal import Decimal
from uuid import UUID

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.models import Position
from app.routers.candidates import paper_trade_candidate


def test_api_smoke_flow(client: TestClient):
    assert client.get("/health").json() == {"status": "ok"}

    limits = client.get("/api/config/risk-limits")
    assert limits.status_code == 200
    assert limits.json()["live_trading_enabled"] is False

    updated = client.put("/api/config/risk-limits", json={"max_open_positions": 10})
    assert updated.status_code == 200
    assert updated.json()["max_open_positions"] == 10

    scan = client.post("/api/scan")
    assert scan.status_code == 200
    body = scan.json()
    assert body["candidates_created"] > 0
    candidate_id = body["candidates"][0]["id"]

    assert client.get("/api/candidates").status_code == 200
    assert client.get(f"/api/candidates/{candidate_id}").status_code == 200
    assert client.post(f"/api/candidates/{candidate_id}/approve").status_code == 200

    paper = client.post(f"/api/candidates/{candidate_id}/paper-trade")
    assert paper.status_code == 200
    assert paper.json()["status"] == "FILLED"

    positions = client.get("/api/positions")
    assert positions.status_code == 200
    position_id = positions.json()[0]["id"]
    assert client.get(f"/api/positions/{position_id}").status_code == 200
    assert client.post(f"/api/positions/{position_id}/close-paper").status_code == 200

    assert client.get("/api/orders").status_code == 200
    assert client.get("/api/audit-logs").status_code == 200


def test_risk_limits_update_rejects_explicit_nulls(client: TestClient):
    before = client.get("/api/config/risk-limits").json()

    # Every risk-limit column is non-nullable, so an explicit null used to
    # be setattr'd onto the row and fail the commit with a 500. Omitting a
    # field still means "leave it unchanged"; null is a 422.
    for field in ("max_open_positions", "max_loss_per_trade", "manual_approval_required"):
        response = client.put("/api/config/risk-limits", json={field: None})
        assert response.status_code == 422, field

    assert client.get("/api/config/risk-limits").json() == before


def test_cors_preflight_only_allows_dashboard_methods_and_headers(client: TestClient):
    origin = {"Origin": "http://localhost:3000"}
    for method in ("GET", "POST", "PUT"):
        response = client.options(
            "/api/config/risk-limits",
            headers={**origin, "Access-Control-Request-Method": method,
                     "Access-Control-Request-Headers": "content-type"},
        )
        assert response.status_code == 200, method
        assert response.headers["access-control-allow-origin"] == origin["Origin"]
        assert "content-type" in response.headers["access-control-allow-headers"].lower()
    # Methods/headers the dashboard never sends stay unblessed.
    for method, headers in (("DELETE", "content-type"), ("PUT", "authorization")):
        response = client.options(
            "/api/config/risk-limits",
            headers={**origin, "Access-Control-Request-Method": method,
                     "Access-Control-Request-Headers": headers},
        )
        assert response.status_code == 400, (method, headers)



def test_candidate_terminal_states_are_final(client: TestClient):
    scan = client.post("/api/scan")
    assert scan.status_code == 200
    candidates = scan.json()["candidates"]
    assert len(candidates) >= 2
    traded_id = candidates[0]["id"]
    rejected_id = candidates[1]["id"]

    # Rejected candidates cannot be traded, but a human may reconsider.
    assert client.post(f"/api/candidates/{rejected_id}/reject").status_code == 200
    assert client.post(f"/api/candidates/{rejected_id}/paper-trade").status_code == 409
    assert client.post(f"/api/candidates/{rejected_id}/approve").status_code == 200

    # Once paper-traded, the decision is final: no re-trade (which used to
    # open a duplicate position), no rewriting it back to APPROVED/REJECTED.
    assert client.post(f"/api/candidates/{traded_id}/approve").status_code == 200
    assert client.post(f"/api/candidates/{traded_id}/paper-trade").status_code == 200
    assert client.get(f"/api/candidates/{traded_id}").json()["status"] == "PAPER_TRADED"
    assert len(client.get("/api/positions").json()) == 1
    for action in ("approve", "reject", "paper-trade"):
        response = client.post(f"/api/candidates/{traded_id}/{action}")
        assert response.status_code == 409, action
        assert "PAPER_TRADED" in response.json()["detail"]
    assert len(client.get("/api/positions").json()) == 1


def test_paper_trade_rejects_quantity_below_one(client: TestClient, db_session):
    scan = client.post("/api/scan")
    assert scan.status_code == 200
    candidate_id = scan.json()["candidates"][0]["id"]
    status_before = client.get(f"/api/candidates/{candidate_id}").json()["status"]

    for quantity in (0, -2):
        response = client.post(
            f"/api/candidates/{candidate_id}/paper-trade",
            params={"quantity": quantity},
        )
        assert response.status_code == 422, quantity
    # The CLI calls the handler directly, bypassing FastAPI validation,
    # so the handler itself must reject it too (not raise ValueError).
    with pytest.raises(HTTPException) as excinfo:
        paper_trade_candidate(UUID(candidate_id), quantity=0, db=db_session)
    assert excinfo.value.status_code == 422

    # Nothing traded, and the candidate was not rewritten.
    assert client.get("/api/positions").json() == []
    assert client.get(f"/api/candidates/{candidate_id}").json()["status"] == status_before


def test_close_paper_position_with_zero_mark(client: TestClient, db_session):
    # A current_mark of exactly 0 means the spread is worthless (max
    # profit captured), not that the mark is missing. The close used to
    # fall back to entry_credit via `or`, recording a fill at a price
    # the spread never traded at.
    position = Position(
        underlying="SPX",
        expiration=date(2027, 1, 15),
        quantity=1,
        short_strike=Decimal("5000"),
        long_strike=Decimal("4990"),
        entry_credit=Decimal("1.25"),
        current_mark=Decimal("0"),
        unrealized_pnl=Decimal("125.00"),
        status="OPEN",
    )
    db_session.add(position)
    db_session.commit()

    response = client.post(f"/api/positions/{position.id}/close-paper")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "CLOSED"
    assert body["current_mark"] == 0
    assert body["realized_pnl"] == 125.00

    orders = client.get("/api/orders").json()
    assert len(orders) == 1
    assert orders[0]["fill_price"] == 0
    assert orders[0]["limit_price"] == 0
