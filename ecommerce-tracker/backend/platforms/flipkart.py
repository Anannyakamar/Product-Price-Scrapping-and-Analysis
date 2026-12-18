"""Flipkart scraper implementation."""

import logging
from typing import Optional
from urllib.parse import quote_plus

from platforms.base import BaseScraper, ScrapedProduct

logger = logging.getLogger(__name__)


class FlipkartScraper(BaseScraper):
    """Scraper for Flipkart product listings."""

    platform_slug = "flipkart"
    platform_name = "Flipkart"
    base_url = "https://www.flipkart.com"

    async def search_products(self, query: str, limit: int = 5) -> list[ScrapedProduct]:
        """Search Flipkart for products matching `query`."""
        search_url = f"{self.base_url}/search?q={quote_plus(query)}"
        logger.info("[flipkart] Searching: %s", search_url)
        html = await self.fetch_html(search_url)
        if not html:
            return []

        soup = self.parse_html(html)
        cards = soup.select("div[data-id]")[:limit]
        results: list[ScrapedProduct] = []
        for card in cards:
            title_el = card.select_one("div.KzDlHZ, a.wjcEIp, a.IRpwTa, a[title]")
            price_el = card.select_one("div.Nx9bqj, div._30jeq3")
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
                    title=title_el.get("title") or title_el.get_text(strip=True),
                    price=price,
                    product_url=full_url,
                )
            )
        return results

    async def get_product_details(self, product_url: str) -> Optional[ScrapedProduct]:
        """Fetch product details from a Flipkart product page."""
        html = await self.fetch_html(product_url)
        if not html:
            return None
        soup = self.parse_html(html)
        title_el = soup.select_one("span.VU-ZEz, span.B_NuCI")
        price_el = soup.select_one("div.Nx9bqj, div._30jeq3")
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
