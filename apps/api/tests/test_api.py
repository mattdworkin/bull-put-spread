from fastapi.testclient import TestClient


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

