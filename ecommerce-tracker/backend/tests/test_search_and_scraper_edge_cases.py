"""Integration tests for /api/products/search, partial scraper failures, and malformed HTML."""

from unittest.mock import AsyncMock, patch

from database.models import Platform, PriceHistory, Product, ProductPrice
from platforms.amazon import AmazonScraper
from platforms.flipkart import FlipkartScraper


def test_search_partial_failure_still_saves_valid_results(client, test_db):
    amazon_html = """
    <div data-component-type="s-search-result">
      <h2><a href="/dp/B001"><span>Running Shoes Pro</span></a></h2>
      <span class="a-price-whole">2,499</span>
    </div>
    """
    with (
        patch.object(AmazonScraper, "fetch_html", new=AsyncMock(return_value=amazon_html)),
        patch.object(FlipkartScraper, "fetch_html", new=AsyncMock(return_value=None)),
    ):
        res = client.get("/api/products/search?q=running+shoes&platforms=amazon,flipkart")

    assert res.status_code == 200
    data = res.json()
    assert data["total_results"] == 1
    assert data["results"][0]["platform_slug"] == "amazon"
    assert data["results"][0]["price"] == 2499.0
    assert len(data["product_ids"]) == 1

    db = test_db()
    assert db.query(Product).count() == 1
    assert db.query(Platform).count() == 1
    assert db.query(ProductPrice).count() == 1
    assert db.query(PriceHistory).count() == 1
    db.close()


def test_search_invalid_query_returns_422(client):
    assert client.get("/api/products/search?q=a").status_code == 422


def test_malformed_and_zero_price_html_rejected(client, test_db):
    bad_html = """
    <div data-component-type="s-search-result">
      <h2><a href="/dp/B002"><span>Broken Item</span></a></h2>
      <span class="a-price-whole">0</span>
    </div>
    <div data-component-type="s-search-result">
      <h2><a href="/dp/B003"><span>No Price Item</span></a></h2>
    </div>
    """
    with patch.object(AmazonScraper, "fetch_html", new=AsyncMock(return_value=bad_html)):
        res = client.get("/api/products/search?q=broken&platforms=amazon")

    assert res.status_code == 200
    assert res.json()["total_results"] == 0

    db = test_db()
    assert db.query(Product).count() == 0
    db.close()
