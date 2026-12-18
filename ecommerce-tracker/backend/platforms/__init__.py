"""Platform scraper modules for supported e-commerce websites."""

from platforms.ajio import AjioScraper
from platforms.amazon import AmazonScraper
from platforms.base import BaseScraper, ScrapedProduct
from platforms.flipkart import FlipkartScraper
from platforms.meesho import MeeshoScraper
from platforms.myntra import MyntraScraper
from platforms.nykaa import NykaaScraper

PLATFORM_SCRAPERS: dict[str, type[BaseScraper]] = {
    "amazon": AmazonScraper,
    "flipkart": FlipkartScraper,
    "nykaa": NykaaScraper,
    "myntra": MyntraScraper,
    "meesho": MeeshoScraper,
    "ajio": AjioScraper,
}

__all__ = [
    "BaseScraper",
    "ScrapedProduct",
    "AmazonScraper",
    "FlipkartScraper",
    "NykaaScraper",
    "MyntraScraper",
    "MeeshoScraper",
    "AjioScraper",
    "PLATFORM_SCRAPERS",
]
