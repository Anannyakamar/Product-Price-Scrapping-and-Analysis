"""Myntra scraper implementation."""

import logging
from typing import Optional
from urllib.parse import quote_plus

from platforms.base import BaseScraper, ScrapedProduct

logger = logging.getLogger(__name__)


class MyntraScraper(BaseScraper):
    """Scraper for Myntra fashion & lifestyle product listings."""

    platform_slug = "myntra"
    platform_name = "Myntra"
    base_url = "https://www.myntra.com"

    async def search_products(self, query: str, limit: int = 5) -> list[ScrapedProduct]:
        """Search Myntra for products matching `query`."""
        search_url = f"{self.base_url}/{quote_plus(query)}"
        logger.info("[myntra] Searching: %s", search_url)
        html = await self.fetch_html(search_url)
        if not html:
            return []

        soup = self.parse_html(html)
        cards = soup.select("li.product-base")[:limit]
        results: list[ScrapedProduct] = []
        for card in cards:
            title_el = card.select_one("h4.product-product")
            price_el = card.select_one("span.product-discountedPrice, div.product-price")
            link_el = card.select_one("a[href]")
            if not (title_el and price_el and link_el):
                continue
            price = self.parse_price(price_el.get_text(strip=True))
            if price is None:
                continue
            href = link_el.get("href", "")
            full_url = f"{self.base_url}/{href.lstrip('/')}" if not href.startswith("http") else href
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
        """Fetch product details from a Myntra product page."""
        html = await self.fetch_html(product_url)
        if not html:
            return None
        soup = self.parse_html(html)
        title_el = soup.select_one("h1.pdp-name, h1")
        price_el = soup.select_one("span.pdp-price strong, span.pdp-price")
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
