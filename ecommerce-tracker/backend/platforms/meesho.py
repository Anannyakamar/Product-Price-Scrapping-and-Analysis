"""Meesho scraper implementation."""

import logging
from typing import Optional
from urllib.parse import quote_plus

from platforms.base import BaseScraper, ScrapedProduct

logger = logging.getLogger(__name__)


class MeeshoScraper(BaseScraper):
    """Scraper for Meesho product listings."""

    platform_slug = "meesho"
    platform_name = "Meesho"
    base_url = "https://www.meesho.com"

    async def search_products(self, query: str, limit: int = 5) -> list[ScrapedProduct]:
        """Search Meesho for products matching `query`."""
        search_url = f"{self.base_url}/search?q={quote_plus(query)}"
        logger.info("[meesho] Searching: %s", search_url)
        html = await self.fetch_html(search_url)
        if not html:
            return []

        soup = self.parse_html(html)
        cards = soup.select("div.ProductList__GridCol-sc-8lnc8o-0, a[href*='/p/']")[:limit]
        results: list[ScrapedProduct] = []
        for card in cards:
            title_el = card.select_one("p, h4, h5")
            price_el = card.select_one("h5, span")
            href = card.get("href") or (card.select_one("a[href]") or {}).get("href", "")
            if not (title_el and price_el and href):
                continue
            price = self.parse_price(price_el.get_text(strip=True))
            if price is None:
                continue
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
        """Fetch product details from a Meesho product page."""
        html = await self.fetch_html(product_url)
        if not html:
            return None
        soup = self.parse_html(html)
        title_el = soup.select_one("h1, span[class*='Title']")
        price_el = soup.select_one("h4[class*='Price'], h4")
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
