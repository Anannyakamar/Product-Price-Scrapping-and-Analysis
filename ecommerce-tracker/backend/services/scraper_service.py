"""Orchestrates concurrent scraping across platforms and persists results."""

import asyncio
import logging
from typing import Optional

from sqlalchemy.orm import Session

from database.models import Platform, ProductPrice
from platforms import PLATFORM_SCRAPERS, ScrapedProduct
from platforms.providers import FlipkartAffiliateProvider
from services.price_history import PriceHistoryService
from services.product_matcher import ProductMatcherService

logger = logging.getLogger(__name__)


class ScraperService:
    """Coordinates platform scrapers and stores matched products and prices."""

    @staticmethod
    async def search_all_platforms(
        query: str,
        platforms: Optional[list[str]] = None,
        limit_per_platform: int = 3,
    ) -> list[ScrapedProduct]:
        """Run search_products concurrently across selected or all platforms."""
        selected_slugs = platforms or list(PLATFORM_SCRAPERS.keys())
        tasks = []
        for slug in selected_slugs:
            slug_lower = slug.lower()
            if slug_lower == "flipkart":
                fk_provider = FlipkartAffiliateProvider()
                if fk_provider.is_configured():
                    async def _fk_search(q: str, lim: int) -> list[ScrapedProduct]:
                        res = await fk_provider.search(q)
                        return [
                            ScrapedProduct(
                                platform_slug="flipkart",
                                platform_name="Flipkart",
                                title=r.title or "",
                                price=r.price or 0.0,
                                product_url=r.product_url or "",
                                currency=r.currency,
                                in_stock=bool(r.in_stock),
                            )
                            for r in res[:lim]
                            if r.status == "SUCCESS" and r.title and r.price and r.product_url
                        ]

                    tasks.append(_fk_search(query, limit_per_platform))
                    continue

            scraper_cls = PLATFORM_SCRAPERS.get(slug_lower)
            if scraper_cls is None:
                logger.warning("Unknown platform slug requested: %s", slug)
                continue
            scraper = scraper_cls()
            tasks.append(scraper.search_products(query, limit=limit_per_platform))

        if not tasks:
            return []

        results_nested = await asyncio.gather(*tasks, return_exceptions=True)
        flattened: list[ScrapedProduct] = []
        for result in results_nested:
            if isinstance(result, Exception):
                logger.error("Scraper task failed: %s", result)
                continue
            flattened.extend(result)
        return flattened

    @staticmethod
    def save_scraped_products(db: Session, items: list[ScrapedProduct]) -> list[int]:
        """Persist scraped products, platform prices, and price history snapshots."""
        product_ids: list[int] = []
        for item in items:
            platform = (
                db.query(Platform).filter(Platform.slug == item.platform_slug).first()
            )
            if not platform:
                platform = Platform(
                    name=item.platform_name,
                    slug=item.platform_slug,
                    base_url=item.product_url.split("/search")[0],
                )
                db.add(platform)
                db.commit()
                db.refresh(platform)

            product = ProductMatcherService.find_or_create_product(
                db=db,
                title=item.title,
                brand=item.brand,
                category=item.category,
                image_url=item.image_url,
            )

            existing_price = (
                db.query(ProductPrice)
                .filter(
                    ProductPrice.product_id == product.id,
                    ProductPrice.platform_id == platform.id,
                )
                .first()
            )
            if existing_price:
                existing_price.price = item.price
                existing_price.original_price = item.original_price
                existing_price.product_url = item.product_url
                existing_price.in_stock = item.in_stock
                existing_price.rating = item.rating
            else:
                db.add(
                    ProductPrice(
                        product_id=product.id,
                        platform_id=platform.id,
                        price=item.price,
                        original_price=item.original_price,
                        currency=item.currency,
                        product_url=item.product_url,
                        in_stock=item.in_stock,
                        rating=item.rating,
                    )
                )
            db.commit()

            PriceHistoryService.record_price(
                db=db,
                product_id=product.id,
                platform_id=platform.id,
                price=item.price,
                currency=item.currency,
            )
            if product.id not in product_ids:
                product_ids.append(product.id)
        return product_ids
