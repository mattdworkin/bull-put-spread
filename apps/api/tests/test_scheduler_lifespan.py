from types import SimpleNamespace

from fastapi.testclient import TestClient

from app import main


def test_scheduler_starts_and_stops_with_app_lifespan(monkeypatch):
    calls = []
    fake_scheduler = SimpleNamespace(
        start=lambda: calls.append("start"),
        shutdown=lambda wait: calls.append(("shutdown", wait)),
    )
    monkeypatch.setattr(
        main, "get_settings",
        lambda: SimpleNamespace(enable_scheduler=True,
                                cors_origins=["http://localhost:3000"]),
    )
    monkeypatch.setattr(main, "build_scheduler", lambda _factory: fake_scheduler)

    api = main.create_app()
    assert calls == []  # built, but not started before the app serves
    with TestClient(api) as client:
        assert client.get("/health").status_code == 200
        assert calls == ["start"]
    assert calls == ["start", ("shutdown", False)]


def test_scheduler_not_built_when_disabled(monkeypatch):
    monkeypatch.setattr(
        main, "get_settings",
        lambda: SimpleNamespace(enable_scheduler=False,
                                cors_origins=["http://localhost:3000"]),
    )

    def fail(_factory):
        raise AssertionError("scheduler built while disabled")

    monkeypatch.setattr(main, "build_scheduler", fail)
    with TestClient(main.create_app()) as client:
        assert client.get("/health").status_code == 200
