"""Amazon India scraper implementation."""

import logging
from typing import Optional
from urllib.parse import quote_plus

from platforms.base import BaseScraper, ScrapedProduct

logger = logging.getLogger(__name__)


class AmazonScraper(BaseScraper):
    """Scraper for Amazon India product listings."""

    platform_slug = "amazon"
    platform_name = "Amazon"
    base_url = "https://www.amazon.in"

    async def search_products(self, query: str, limit: int = 5) -> list[ScrapedProduct]:
        """Search Amazon for products matching `query`."""
        search_url = f"{self.base_url}/s?k={quote_plus(query)}"
        logger.info("[amazon] Searching: %s", search_url)
        html = await self.fetch_html(search_url)
        if not html:
            return []

        soup = self.parse_html(html)
        cards = soup.select("div[data-component-type='s-search-result']")[:limit]
        results: list[ScrapedProduct] = []
        for card in cards:
            title_el = card.select_one("h2 a span, h2 span")
            price_el = card.select_one(".a-price .a-offscreen, .a-price-whole")
            link_el = card.select_one("h2 a")
            img_el = card.select_one("img.s-image")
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
                    image_url=img_el.get("src") if img_el else None,
                    in_stock=True,
                )
            )
        return results

    async def get_product_details(self, product_url: str) -> Optional[ScrapedProduct]:
        """Fetch product details from an Amazon product page."""
        html = await self.fetch_html(product_url)
        if not html:
            return None
        soup = self.parse_html(html)
        title_el = soup.select_one("#productTitle")
        price_el = soup.select_one(".a-price-whole")
        img_el = soup.select_one("#landingImage")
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
            image_url=img_el.get("src") if img_el else None,
        )
