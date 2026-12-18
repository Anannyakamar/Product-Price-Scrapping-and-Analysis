"""Mocked unit tests for authorized e-commerce data providers."""

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

from platforms.providers import (
    AmazonCreatorsProvider,
    FlipkartAffiliateProvider,
    NoPublicApiProvider,
    ProviderResult,
)


def test_amazon_provider_missing_credentials(monkeypatch):
    monkeypatch.delenv("AMAZON_ACCESS_KEY", raising=False)
    monkeypatch.delenv("AMAZON_SECRET_KEY", raising=False)
    monkeypatch.delenv("AMAZON_PARTNER_TAG", raising=False)
    provider = AmazonCreatorsProvider()
    assert provider.is_configured() is False
    res = asyncio.run(provider.search("shoes"))
    assert res[0].status == "API_CREDENTIALS_MISSING"


def test_flipkart_provider_missing_credentials(monkeypatch):
    monkeypatch.delenv("FLIPKART_AFFILIATE_ID", raising=False)
    monkeypatch.delenv("FLIPKART_AFFILIATE_TOKEN", raising=False)
    provider = FlipkartAffiliateProvider()
    assert provider.is_configured() is False
    res = asyncio.run(provider.search("shoes"))
    assert res[0].status == "API_CREDENTIALS_MISSING"


def test_no_public_api_providers():
    for slug in ("myntra", "nykaa", "meesho", "ajio"):
        provider = NoPublicApiProvider(slug)
        assert provider.is_configured() is False
        res = asyncio.run(provider.search("shoes"))
        assert res[0].status == "NO_VERIFIED_AUTHORIZED_SOURCE"
        assert isinstance(res[0], ProviderResult)


def test_flipkart_provider_mocked_success_and_auth_error(monkeypatch):
    monkeypatch.setenv("FLIPKART_AFFILIATE_ID", "test_id")
    monkeypatch.setenv("FLIPKART_AFFILIATE_TOKEN", "test_token")
    provider = FlipkartAffiliateProvider()

    mock_ok = MagicMock()
    mock_ok.status_code = 200
    mock_ok.json.return_value = {
        "products": [
            {
                "productBaseInfoV1": {
                    "title": "Running Shoes",
                    "flipkartSellingPrice": {"amount": 1999.0, "currency": "INR"},
                    "productUrl": "https://www.flipkart.com/running-shoes/p/123",
                    "inStock": True,
                }
            }
        ]
    }
    mock_ok.raise_for_status = MagicMock()

    with patch("httpx.AsyncClient.get", new=AsyncMock(return_value=mock_ok)):
        res = asyncio.run(provider.search("shoes"))
    assert len(res) == 1
    assert res[0].status == "SUCCESS"
    assert res[0].price == 1999.0

    mock_auth_err = MagicMock()
    mock_auth_err.status_code = 401
    with patch("httpx.AsyncClient.get", new=AsyncMock(return_value=mock_auth_err)):
        res_err = asyncio.run(provider.search("shoes"))
    assert res_err[0].status == "AUTH_FAILED"
