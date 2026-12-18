"""API integration tests for health, CRUD, comparison, history, analytics, and alerts."""

from database.models import Platform, PriceHistory, Product, ProductPrice


def test_health_endpoints(client):
    for path in ("/health", "/api/health"):
        res = client.get(path)
        assert res.status_code == 200
        assert res.json() == {
            "status": "healthy",
            "message": "Ecommerce Tracker API is running",
        }


def test_product_crud_lifecycle(client):
    # Create
    create_res = client.post(
        "/api/products/",
        json={"name": "Sony WH-1000XM5", "brand": "Sony", "category": "Audio"},
    )
    assert create_res.status_code == 201
    product = create_res.json()
    pid = product["id"]
    assert product["name"] == "Sony WH-1000XM5"

    # Duplicate prevention
    dup_res = client.post(
        "/api/products/",
        json={"name": "Sony WH-1000XM5", "brand": "Sony"},
    )
    assert dup_res.status_code == 409

    # List with search & sort
    list_res = client.get("/api/products/?q=Sony&sort=name")
    assert list_res.status_code == 200
    assert list_res.json()["total"] == 1

    # Get by ID
    get_res = client.get(f"/api/products/{pid}")
    assert get_res.status_code == 200
    assert get_res.json()["brand"] == "Sony"

    # Update
    upd_res = client.put(f"/api/products/{pid}", json={"brand": "Sony India"})
    assert upd_res.status_code == 200
    assert upd_res.json()["brand"] == "Sony India"

    # Delete
    del_res = client.delete(f"/api/products/{pid}")
    assert del_res.status_code == 200
    assert del_res.json()["deleted"] is True

    # Verify deleted
    assert client.get(f"/api/products/{pid}").status_code == 404


def test_comparison_history_analytics_and_alerts(client, test_db):
    db = test_db()
    p = Product(name="Test Sneakers", normalized_name="test sneakers", brand="Nike")
    plat1 = Platform(name="Amazon", slug="amazon", base_url="https://www.amazon.in")
    plat2 = Platform(name="Flipkart", slug="flipkart", base_url="https://www.flipkart.com")
    db.add_all([p, plat1, plat2])
    db.commit()
    db.refresh(p)
    db.refresh(plat1)
    db.refresh(plat2)

    db.add_all(
        [
            ProductPrice(
                product_id=p.id,
                platform_id=plat1.id,
                price=2999.0,
                original_price=3999.0,
                product_url="https://www.amazon.in/dp/test",
            ),
            ProductPrice(
                product_id=p.id,
                platform_id=plat2.id,
                price=2499.0,
                original_price=3999.0,
                product_url="https://www.flipkart.com/test",
            ),
            PriceHistory(product_id=p.id, platform_id=plat1.id, price=3200.0),
            PriceHistory(product_id=p.id, platform_id=plat2.id, price=2499.0),
        ]
    )
    db.commit()
    pid = p.id
    db.close()

    # Comparison
    comp = client.get(f"/api/comparison/{pid}")
    assert comp.status_code == 200
    assert comp.json()["best_deal"]["platform"] == "Flipkart"
    assert comp.json()["max_savings"] == 500.0

    # History & Price Stats
    hist = client.get(f"/api/products/{pid}/history")
    assert hist.status_code == 200
    assert hist.json()["count"] == 2

    stats = client.get(f"/api/products/{pid}/price-stats")
    assert stats.status_code == 200
    assert stats.json()["lowest_price"] == 2499.0
    assert stats.json()["highest_price"] == 3200.0

    # Analytics
    dash = client.get("/api/analytics/dashboard")
    assert dash.status_code == 200
    assert dash.json()["total_products"] == 1
    assert dash.json()["total_platforms"] == 2

    plats = client.get("/api/analytics/platforms")
    assert plats.status_code == 200
    assert len(plats.json()["platforms"]) == 2

    # Alerts
    alert_res = client.post(
        "/api/alerts/", json={"product_id": pid, "target_price": 2600.0}
    )
    assert alert_res.status_code == 201
    alerts_list = client.get(f"/api/alerts/?product_id={pid}")
    assert alerts_list.status_code == 200
    assert alerts_list.json()["count"] == 1
