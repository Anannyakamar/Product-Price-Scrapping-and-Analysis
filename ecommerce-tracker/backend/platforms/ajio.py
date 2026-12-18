"""Ajio scraper implementation."""

import logging
from typing import Optional
from urllib.parse import quote_plus

from platforms.base import BaseScraper, ScrapedProduct

logger = logging.getLogger(__name__)


class AjioScraper(BaseScraper):
    """Scraper for Ajio fashion & lifestyle product listings."""

    platform_slug = "ajio"
    platform_name = "Ajio"
    base_url = "https://www.ajio.com"

    async def search_products(self, query: str, limit: int = 5) -> list[ScrapedProduct]:
        """Search Ajio for products matching `query`."""
        search_url = f"{self.base_url}/search/?text={quote_plus(query)}"
        logger.info("[ajio] Searching: %s", search_url)
        html = await self.fetch_html(search_url)
        if not html:
            return []

        soup = self.parse_html(html)
        cards = soup.select("div.item.rilrtl-products-list__item")[:limit]
        results: list[ScrapedProduct] = []
        for card in cards:
            title_el = card.select_one("div.nameCls")
            price_el = card.select_one("span.price")
            link_el = card.select_one("a.rilrtl-products-list__link")
            if not (title_el and price_el and link_el):
                continue
            price = self.parse_price(price_el.get_text(strip=True))
            if price is None:
                continue
            href = link_el.get("href", "")
            full_url = f"{self.base_url}{href}" if href.startswith("/") else href
            results.append(
                ScrapedProduct(
                    platform_slug=self.platform_slug,
                    platform_name=self.platform_name,
                    title=title_el.get_text(strip=True),
                    price=price,
                    product_url=full_url,
                )
            )
        return results

    async def get_product_details(self, product_url: str) -> Optional[ScrapedProduct]:
        """Fetch product details from an Ajio product page."""
        html = await self.fetch_html(product_url)
        if not html:
            return None
        soup = self.parse_html(html)
        title_el = soup.select_one("h1.prod-name, h1")
        price_el = soup.select_one("div.prod-sp, span.price")
        if not (title_el and price_el):
            return None
        price = self.parse_price(price_el.get_text(strip=True))
        if price is None:
            return None
        return ScrapedProduct(
            platform_slug=self.platform_slug,
            platform_name=self.platform_name,
            title=title_el.get_text(strip=True),
            price=price,
            product_url=product_url,
        )
