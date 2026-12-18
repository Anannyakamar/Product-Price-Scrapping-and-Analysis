"""Comprehensive tests for ML/statistical price prediction, evaluation, and API endpoints."""

from datetime import datetime, timedelta, timezone

from database.models import Platform, PriceHistory, Product
from services.price_prediction import PricePredictionService


def _seed_history(db, prices: list[float], hourly: bool = False) -> int:
    p = Product(name="Test Forecast Item", normalized_name="test forecast item")
    plat = Platform(name="Amazon", slug="amazon", base_url="https://www.amazon.in")
    db.add_all([p, plat])
    db.commit()
    db.refresh(p)
    db.refresh(plat)

    base = datetime(2026, 1, 1, tzinfo=timezone.utc)
    step = timedelta(hours=1) if hourly else timedelta(days=1)
    for idx, val in enumerate(prices):
        db.add(
            PriceHistory(
                product_id=p.id,
                platform_id=plat.id,
                price=val,
                recorded_at=base + step * idx,
            )
        )
    db.commit()
    return p.id


def test_prediction_nonexistent_product_returns_404(client):
    assert client.get("/api/analytics/products/999999/prediction").status_code == 404
    assert client.get("/api/analytics/products/999999/prediction/evaluation").status_code == 404
    assert client.get("/api/analytics/products/999999/prediction/models").status_code == 404


def test_prediction_insufficient_data(client, test_db):
    db = test_db()
    pid = _seed_history(db, [1000.0, 1020.0])
    db.close()

    res = client.get(f"/api/analytics/products/{pid}/prediction?horizon=7&model=auto")
    assert res.status_code == 200
    data = res.json()
    assert data["insufficient_data"] is True
    assert data["reliability"] == "INSUFFICIENT_DATA"
    assert data["recommendation"]["action"] == "INSUFFICIENT_DATA"


def test_prediction_models_and_horizons(client, test_db):
    db = test_db()
    series = [1000 + i * 10 for i in range(20)]
    pid = _seed_history(db, series)
    db.close()

    for model in ("auto", "moving_average", "exponential_smoothing", "arima"):
        res = client.get(f"/api/analytics/products/{pid}/prediction?horizon=15&model={model}")
        assert res.status_code == 200
        data = res.json()
        assert data["insufficient_data"] is False
        assert len(data["forecast"]) == 15
        assert data["forecast"][0]["timestamp"] < data["forecast"][1]["timestamp"]
        assert data["recommendation"]["is_estimate"] is True

    # Invalid horizon
    assert client.get(f"/api/analytics/products/{pid}/prediction?horizon=99").status_code == 422

    # Evaluation & models endpoints
    ev = client.get(f"/api/analytics/products/{pid}/prediction/evaluation").json()
    assert ev["insufficient_data"] is False
    assert "moving_average" in ev["models"]
    assert "mae" in ev["models"]["moving_average"]

    mods = client.get(f"/api/analytics/products/{pid}/prediction/models").json()
    assert mods["observations"] == 20
    assert all(m["eligible"] is True for m in mods["models"])


def test_invalid_and_duplicate_prices_filtered(test_db):
    db = test_db()
    p = Product(name="Clean Test", normalized_name="clean test")
    plat = Platform(name="Flipkart", slug="flipkart", base_url="https://www.flipkart.com")
    db.add_all([p, plat])
    db.commit()
    db.refresh(p)
    db.refresh(plat)

    ts = datetime(2026, 2, 1, tzinfo=timezone.utc)
    db.add_all(
        [
            PriceHistory(product_id=p.id, platform_id=plat.id, price=-50.0, recorded_at=ts),
            PriceHistory(product_id=p.id, platform_id=plat.id, price=0.0, recorded_at=ts + timedelta(days=1)),
            PriceHistory(product_id=p.id, platform_id=plat.id, price=500.0, recorded_at=ts + timedelta(days=2)),
            PriceHistory(product_id=p.id, platform_id=plat.id, price=520.0, recorded_at=ts + timedelta(days=2)),
        ]
    )
    db.commit()
    prepared = PricePredictionService.prepare_series(db, p.id)
    assert prepared["prices"] == [520.0]
    db.close()
