"""Background price tracking scheduler with single-instance execution guard."""

import asyncio
import logging
import os
from typing import Optional

from database.connection import SessionLocal
from database.models import Platform, ProductPrice
from platforms import PLATFORM_SCRAPERS
from services.notification_service import NotificationService
from services.price_history import PriceHistoryService

logger = logging.getLogger(__name__)


class TrackerScheduler:
    """Periodically refreshes tracked product prices in the background."""

    def __init__(self, interval_seconds: Optional[int] = None) -> None:
        self.interval_seconds = interval_seconds or int(
            os.getenv("TRACKER_INTERVAL_SECONDS", "1800")
        )
        self._task: Optional[asyncio.Task] = None
        self._running = False
        self._lock = asyncio.Lock()

    def start(self) -> None:
        """Start the background scheduler if not already running."""
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._loop())
        logger.info("TrackerScheduler started (interval=%ds)", self.interval_seconds)

    async def stop(self) -> None:
        """Stop the background scheduler cleanly."""
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None
        logger.info("TrackerScheduler stopped")

    async def _loop(self) -> None:
        """Main periodic loop."""
        while self._running:
            await asyncio.sleep(self.interval_seconds)
            if self._running:
                await self.refresh_all_prices()

    async def refresh_all_prices(self) -> dict[str, int]:
        """Refresh prices for all tracked ProductPrice listings without overlap."""
        if self._lock.locked():
            logger.info("Price refresh already in progress; skipping overlapping run.")
            return {"updated": 0, "failed": 0}

        async with self._lock:
            updated = 0
            failed = 0
            db = SessionLocal()
            try:
                listings = (
                    db.query(ProductPrice, Platform.slug)
                    .join(Platform, ProductPrice.platform_id == Platform.id)
                    .all()
                )
                for listing, slug in listings:
                    scraper_cls = PLATFORM_SCRAPERS.get(slug)
                    if not scraper_cls:
                        continue
                    scraper = scraper_cls()
                    try:
                        details = await scraper.get_product_details(listing.product_url)
                        if details is None:
                            failed += 1
                            continue
                        listing.price = details.price
                        listing.in_stock = details.in_stock
                        db.commit()
                        PriceHistoryService.record_price(
                            db, listing.product_id, listing.platform_id, details.price, details.currency
                        )
                        NotificationService.evaluate_alerts(db, listing.product_id, details.price)
                        updated += 1
                    except Exception as exc:
                        logger.warning("Failed refreshing listing #%d: %s", listing.id, exc)
                        failed += 1
            finally:
                db.close()
            return {"updated": updated, "failed": failed}
