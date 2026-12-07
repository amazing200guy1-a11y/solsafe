"""Tests for SolSafe C++17 consumer safety engine and FastAPI routes."""

from fastapi.testclient import TestClient

from backend.main import app
from backend.safety_bridge import evaluate_consumer_safety

client = TestClient(app)


def test_health() -> None:
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["track"] == "Consumer Apps"


def test_consumer_safety_scores_safe_vs_risky() -> None:
    safe = evaluate_consumer_safety(
        {
            "reserve_usd": 800_000.0,
            "volume_24h_usd": 300_000.0,
            "buys_24h": 400,
            "sells_24h": 350,
            "top10_holder_pct": 18.0,
            "trade_usd": 100.0,
            "mintable": False,
            "freezable": False,
        }
    )
    assert safe["verdict"] == "SAFE"
    assert safe["safety_score"] >= 80

    risky = evaluate_consumer_safety(
        {
            "reserve_usd": 2_000.0,
            "volume_24h_usd": 500.0,
            "buys_24h": 10,
            "sells_24h": 90,
            "top10_holder_pct": 75.0,
            "trade_usd": 200.0,
            "mintable": True,
            "freezable": True,
        }
    )
    assert risky["verdict"] == "RISKY"
    assert risky["safety_score"] < 50


def test_fiat_rates_endpoint() -> None:
    resp = client.get("/api/fiat-rates")
    assert resp.status_code == 200
    body = resp.json()
    assert "ngn" in body["rates"]
    assert "usd" in body["rates"]
