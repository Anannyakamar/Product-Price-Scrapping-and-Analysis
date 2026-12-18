"""Tests for remaining scrapers, scheduler behavior, alert evaluation, and API edge cases."""

import asyncio
from unittest.mock import AsyncMock, patch

from database.models import Platform, PriceAlert, Product, ProductPrice
from platforms.ajio import AjioScraper
from platforms.meesho import MeeshoScraper
from platforms.myntra import MyntraScraper
from platforms.nykaa import NykaaScraper
from services.notification_service import NotificationService
from services.scheduler_service import TrackerScheduler


def test_nykaa_myntra_meesho_ajio_parsers():
    nykaa_html = """
    <div class="productWrapper">
      <a href="/lipstick/p/123">
        <div class="css-xrzmfa">Matte Lipstick</div>
        <span class="css-111z9ua">₹599</span>
      </a>
    </div>
    """
    nykaa = NykaaScraper()
    with patch.object(nykaa, "fetch_html", new=AsyncMock(return_value=nykaa_html)):
        res = asyncio.run(nykaa.search_products("lipstick"))
    assert len(res) == 1 and res[0].price == 599.0

    myntra_html = """
    <li class="product-base">
      <a href="/tshirts/123">
        <h4 class="product-product">Cotton T-Shirt</h4>
        <span class="product-discountedPrice">Rs. 799</span>
      </a>
    </li>
    """
    myntra = MyntraScraper()
    with patch.object(myntra, "fetch_html", new=AsyncMock(return_value=myntra_html)):
        res = asyncio.run(myntra.search_products("tshirt"))
    assert len(res) == 1 and res[0].price == 799.0

    meesho_html = """
    <a href="/kurti/p/abc">
      <p>Printed Kurti</p>
      <h5>₹449</h5>
    </a>
    """
    meesho = MeeshoScraper()
    with patch.object(meesho, "fetch_html", new=AsyncMock(return_value=meesho_html)):
        res = asyncio.run(meesho.search_products("kurti"))
    assert len(res) == 1 and res[0].price == 449.0

    ajio_html = """
    <div class="item rilrtl-products-list__item">
      <a class="rilrtl-products-list__link" href="/p/456">
        <div class="nameCls">Denim Jacket</div>
        <span class="price">₹1,999</span>
      </a>
    </div>
    """
    ajio = AjioScraper()
    with patch.object(ajio, "fetch_html", new=AsyncMock(return_value=ajio_html)):
        res = asyncio.run(ajio.search_products("jacket"))
    assert len(res) == 1 and res[0].price == 1999.0


def test_alert_evaluation_and_duplicate_prevention(test_db):
    db = test_db()
    p = Product(name="Watch", normalized_name="watch")
    db.add(p)
    db.commit()
    db.refresh(p)

    alert = NotificationService.create_alert(db, product_id=p.id, target_price=1500.0)
    assert alert.status == "active"

    # Price above target should not trigger
    assert NotificationService.evaluate_alerts(db, p.id, 1800.0) == []

    # Price at or below target triggers once
    triggered = NotificationService.evaluate_alerts(db, p.id, 1400.0)
    assert len(triggered) == 1
    assert triggered[0]["triggered_price"] == 1400.0

    # Second evaluation must not duplicate trigger
    assert NotificationService.evaluate_alerts(db, p.id, 1200.0) == []
    db.close()


def test_scheduler_init_and_graceful_stop():
    scheduler = TrackerScheduler(interval_seconds=60)
    assert scheduler.interval_seconds == 60
    assert scheduler._running is False

    async def _run():
        scheduler.start()
        assert scheduler._running is True
        await scheduler.stop()
        assert scheduler._running is False

    asyncio.run(_run())


def test_api_validation_and_404_edge_cases(client):
    assert client.post("/api/products/", json={"name": "A"}).status_code == 422
    assert client.get("/api/products/999999").status_code == 404
    assert client.put("/api/products/999999", json={"name": "Valid Name"}).status_code == 404
    assert client.delete("/api/products/999999").status_code == 404
    assert client.get("/api/comparison/999999").status_code == 404
    assert client.get("/api/products/999999/price-stats").status_code == 404
