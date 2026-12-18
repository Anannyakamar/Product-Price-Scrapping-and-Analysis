"""Tests for EDA, moving averages, price volatility, and Z-score anomaly detection."""

from database.models import Platform, PriceHistory, Product, ProductPrice


def test_advanced_analytics_empty_db(client):
    eda = client.get("/api/analytics/eda")
    assert eda.status_code == 200
    assert eda.json()["total_price_records"] == 0
    assert eda.json()["distribution"] is None

    ma = client.get("/api/analytics/products/1/moving-averages")
    assert ma.status_code == 200
    assert ma.json()["count"] == 0

    vol = client.get("/api/analytics/products/1/volatility")
    assert vol.status_code == 200
    assert vol.json()["insufficient_data"] is True

    anom = client.get("/api/analytics/products/1/anomalies")
    assert anom.status_code == 200
    assert anom.json()["insufficient_data"] is True


def test_advanced_analytics_with_series(client, test_db):
    db = test_db()
    p = Product(name="Laptop", normalized_name="laptop")
    plat = Platform(name="Amazon", slug="amazon", base_url="https://www.amazon.in")
    db.add_all([p, plat])
    db.commit()
    db.refresh(p)
    db.refresh(plat)

    db.add(
        ProductPrice(
            product_id=p.id,
            platform_id=plat.id,
            price=50000.0,
            product_url="https://www.amazon.in/dp/laptop",
        )
    )
    for price in [50000.0, 50500.0, 49800.0, 50200.0, 50100.0, 50300.0, 85000.0]:
        db.add(PriceHistory(product_id=p.id, platform_id=plat.id, price=price))
    db.commit()
    pid = p.id
    db.close()

    eda = client.get("/api/analytics/eda").json()
    assert eda["distribution"]["min"] == 50000.0
    assert eda["total_history_records"] == 7

    ma = client.get(f"/api/analytics/products/{pid}/moving-averages").json()
    assert ma["count"] == 7
    assert "sma_7" in ma["series"][-1]
    assert "ema_7" in ma["series"][-1]

    vol = client.get(f"/api/analytics/products/{pid}/volatility").json()
    assert vol["insufficient_data"] is False
    assert vol["std_dev"] > 0

    anom = client.get(f"/api/analytics/products/{pid}/anomalies").json()
    assert anom["insufficient_data"] is False
    assert len(anom["anomalies"]) == 1
    assert anom["anomalies"][0]["price"] == 85000.0
    assert anom["anomalies"][0]["direction"] == "spike"
