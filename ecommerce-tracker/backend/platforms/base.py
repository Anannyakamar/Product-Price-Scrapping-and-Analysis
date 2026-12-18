"""Base scraper class with SSRF protection, retries, rate limiting, and structured errors."""

from abc import ABC, abstractmethod
import asyncio
from dataclasses import dataclass
import ipaddress
import logging
import os
import re
from typing import Optional
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


@dataclass
class ScrapedProduct:
    """Standardized product representation returned by every platform scraper."""

    platform_slug: str
    platform_name: str
    title: str
    price: float
    product_url: str
    currency: str = "INR"
    original_price: Optional[float] = None
    brand: Optional[str] = None
    category: Optional[str] = None
    image_url: Optional[str] = None
    in_stock: bool = True
    rating: Optional[float] = None


class BaseScraper(ABC):
    """Abstract base class defining the common interface for e-commerce scrapers."""

    platform_slug: str = ""
    platform_name: str = ""
    base_url: str = ""

    def __init__(
        self,
        timeout: Optional[float] = None,
        max_retries: int = 2,
        rate_limit_delay: float = 0.5,
    ) -> None:
        self.timeout = timeout or float(os.getenv("SCRAPER_TIMEOUT", "15"))
        self.max_retries = max_retries
        self.rate_limit_delay = rate_limit_delay
        self.last_error: Optional[str] = None
        self.headers = {
            "User-Agent": os.getenv(
                "SCRAPER_USER_AGENT",
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-IN,en;q=0.9",
        }

    @staticmethod
    def validate_url(url: str) -> bool:
        """Validate URL scheme and block private/loopback hosts to prevent SSRF."""
        try:
            parsed = urlparse(url)
        except ValueError:
            return False
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            return False
        host = parsed.hostname.lower()
        if host in {"localhost", "127.0.0.1", "::1"}:
            return False
        try:
            ip = ipaddress.ip_address(host)
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
                return False
        except ValueError:
            # Hostname is a domain name, not a raw IP
            pass
        return True

    @staticmethod
    def parse_price(raw_text: str) -> Optional[float]:
        """Extract numeric price from formatted currency text."""
        match = re.search(r"(\d+(?:\.\d+)?)", raw_text.replace(",", ""))
        if not match:
            return None
        try:
            value = float(match.group(1))
            return value if value > 0 else None
        except ValueError:
            return None

    async def fetch_html(self, url: str) -> Optional[str]:
        """Fetch raw HTML with SSRF validation, rate limiting, and retry handling."""
        self.last_error = None
        if not self.validate_url(url):
            self.last_error = f"Blocked unsafe or invalid URL: {url}"
            logger.warning("[%s] %s", self.platform_slug, self.last_error)
            return None

        for attempt in range(self.max_retries + 1):
            if self.rate_limit_delay > 0 and attempt > 0:
                await asyncio.sleep(self.rate_limit_delay * attempt)
            try:
                async with httpx.AsyncClient(
                    headers=self.headers, timeout=self.timeout, follow_redirects=True
                ) as client:
                    response = await client.get(url)
                    content_type = response.headers.get("content-type", "")
                    logger.info(
                        "[%s] HTTP %d | final_url=%s | content_type=%s | body_len=%d",
                        self.platform_slug,
                        response.status_code,
                        str(response.url),
                        content_type,
                        len(response.text),
                    )
                    if response.status_code in {403, 429, 503}:
                        self.last_error = (
                            f"Access restricted (HTTP {response.status_code}) by {self.platform_name}"
                        )
                        logger.warning("[%s] %s", self.platform_slug, self.last_error)
                        continue
                    response.raise_for_status()
                    text = response.text
                    lower_text = text.lower()
                    if any(
                        marker in lower_text
                        for marker in (
                            "validatecaptcha",
                            "type the characters you see in this image",
                            "are you a human?",
                        )
                    ):
                        self.last_error = (
                            f"Blocked by anti-bot/CAPTCHA page on {self.platform_name}"
                        )
                        logger.warning("[%s] %s", self.platform_slug, self.last_error)
                        return None
                    return text
            except httpx.HTTPError as exc:
                self.last_error = f"HTTP error fetching {url}: {exc}"
                logger.warning("[%s] Attempt %d failed: %s", self.platform_slug, attempt + 1, exc)
        return None

    @staticmethod
    def parse_html(html: str) -> BeautifulSoup:
        """Parse HTML string into a BeautifulSoup document."""
        return BeautifulSoup(html, "lxml")

    @abstractmethod
    async def search_products(self, query: str, limit: int = 5) -> list[ScrapedProduct]:
        """Search for products matching `query` on the platform."""

    @abstractmethod
    async def get_product_details(self, product_url: str) -> Optional[ScrapedProduct]:
        """Fetch detailed product and pricing information from a product URL."""
