"""Stage 1 end-to-end integration test: Scheduler -> Scraper -> PriceHistory -> Alerts."""

import asyncio
from unittest.mock import AsyncMock, patch

from database.models import Platform, PriceAlert, PriceHistory, Product, ProductPrice
from platforms.amazon import AmazonScraper
from platforms.base import ScrapedProduct
from services.scheduler_service import TrackerScheduler


def test_scheduler_updates_price_history_and_triggers_alert(test_db):
    db = test_db()
    p = Product(name="Stage1 Headphones", normalized_name="stage1 headphones")
    plat = Platform(name="Amazon", slug="amazon", base_url="https://www.amazon.in")
    db.add_all([p, plat])
    db.commit()
    db.refresh(p)
    db.refresh(plat)

    db.add(
        ProductPrice(
            product_id=p.id,
            platform_id=plat.id,
            price=3000.0,
            product_url="https://www.amazon.in/dp/stage1",
        )
    )
    db.add(PriceHistory(product_id=p.id, platform_id=plat.id, price=3000.0))
    db.add(PriceAlert(product_id=p.id, target_price=2500.0, is_active=True, status="active"))
    db.commit()
    pid = p.id
    db.close()

    mocked_details = ScrapedProduct(
        platform_slug="amazon",
        platform_name="Amazon",
        title="Stage1 Headphones",
        price=2200.0,
        product_url="https://www.amazon.in/dp/stage1",
        in_stock=True,
    )

    scheduler = TrackerScheduler(interval_seconds=60)
    with (
        patch("services.scheduler_service.SessionLocal", test_db),
        patch.object(AmazonScraper, "get_product_details", new=AsyncMock(return_value=mocked_details)),
    ):
        result = asyncio.run(scheduler.refresh_all_prices())

    assert result["updated"] == 1
    assert result["failed"] == 0

    db = test_db()
    current = db.query(ProductPrice).filter(ProductPrice.product_id == pid).first()
    assert current.price == 2200.0

    history = (
        db.query(PriceHistory)
        .filter(PriceHistory.product_id == pid)
        .order_by(PriceHistory.id.asc())
        .all()
    )
    assert len(history) == 2
    assert history[0].price == 3000.0
    assert history[1].price == 2200.0

    alert = db.query(PriceAlert).filter(PriceAlert.product_id == pid).first()
    assert alert.status == "triggered"
    assert alert.triggered_price == 2200.0
    db.close()
