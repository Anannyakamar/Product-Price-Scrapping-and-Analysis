"""Nykaa scraper implementation."""

import logging
from typing import Optional
from urllib.parse import quote_plus

from platforms.base import BaseScraper, ScrapedProduct

logger = logging.getLogger(__name__)


class NykaaScraper(BaseScraper):
    """Scraper for Nykaa beauty & lifestyle product listings."""

    platform_slug = "nykaa"
    platform_name = "Nykaa"
    base_url = "https://www.nykaa.com"

    async def search_products(self, query: str, limit: int = 5) -> list[ScrapedProduct]:
        """Search Nykaa for products matching `query`."""
        search_url = f"{self.base_url}/search/result/?q={quote_plus(query)}"
        logger.info("[nykaa] Searching: %s", search_url)
        html = await self.fetch_html(search_url)
        if not html:
            return []

        soup = self.parse_html(html)
        cards = soup.select("div.productWrapper, div.css-d5z3ro")[:limit]
        results: list[ScrapedProduct] = []
        for card in cards:
            title_el = card.select_one("div.css-xrzmfa, h2")
            price_el = card.select_one("span.css-111z9ua, span.css-1jczs19")
            link_el = card.select_one("a[href]")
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
        """Fetch product details from a Nykaa product page."""
        html = await self.fetch_html(product_url)
        if not html:
            return None
        soup = self.parse_html(html)
        title_el = soup.select_one("h1.css-1gc4x7i, h1")
        price_el = soup.select_one("span.css-1jczs19")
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
