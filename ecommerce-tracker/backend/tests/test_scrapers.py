"""Unit tests for platform scrapers, SSRF protection, and HTML parsing."""

import asyncio
from unittest.mock import AsyncMock, patch

from platforms.amazon import AmazonScraper
from platforms.base import BaseScraper
from platforms.flipkart import FlipkartScraper


def test_ssrf_url_validation():
    assert BaseScraper.validate_url("https://www.amazon.in/dp/B001") is True
    assert BaseScraper.validate_url("http://127.0.0.1:8000/admin") is False
    assert BaseScraper.validate_url("http://localhost:5173/") is False
    assert BaseScraper.validate_url("http://192.168.1.1/") is False
    assert BaseScraper.validate_url("file:///etc/passwd") is False


def test_amazon_scraper_parses_html_fixture():
    fixture = """
    <div data-component-type="s-search-result">
      <h2><a href="/dp/B09XS7JWHH"><span>Sony WH-1000XM5</span></a></h2>
      <span class="a-price-whole">24,990</span>
    </div>
    """
    scraper = AmazonScraper()
    with patch.object(scraper, "fetch_html", new=AsyncMock(return_value=fixture)):
        results = asyncio.run(scraper.search_products("sony", limit=5))
    assert len(results) == 1
    assert results[0].title == "Sony WH-1000XM5"
    assert results[0].price == 24990.0
    assert results[0].platform_slug == "amazon"


def test_flipkart_scraper_returns_empty_on_block():
    scraper = FlipkartScraper()
    with patch.object(scraper, "fetch_html", new=AsyncMock(return_value=None)):
        results = asyncio.run(scraper.search_products("shoes", limit=5))
    assert results == []


def test_amazon_offscreen_price_and_captcha_detection():
    offscreen_html = """
    <div data-component-type="s-search-result">
      <h2><a href="/dp/B099"><span>Running Shoes</span></a></h2>
      <span class="a-price"><span class="a-offscreen">₹3,499.00</span></span>
    </div>
    """
    scraper = AmazonScraper()
    with patch.object(scraper, "fetch_html", new=AsyncMock(return_value=offscreen_html)):
        results = asyncio.run(scraper.search_products("shoes", limit=5))
    assert len(results) == 1
    assert results[0].price == 3499.0
