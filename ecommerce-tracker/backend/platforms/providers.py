"""Authorized e-commerce data provider interfaces (official APIs & affiliate feeds)."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
import os
from typing import Optional

import httpx


@dataclass
class ProviderResult:
    """Standardized result returned by an authorized data provider."""

    platform: str
    data_source: str
    status: str  # SUCCESS | API_CREDENTIALS_MISSING | AUTH_FAILED | RATE_LIMITED | ERROR
    title: Optional[str] = None
    product_url: Optional[str] = None
    price: Optional[float] = None
    currency: str = "INR"
    in_stock: Optional[bool] = None
    image_url: Optional[str] = None
    error: Optional[str] = None
    extracted_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


class AuthorizedDataProvider(ABC):
    """Base interface for official/affiliate product data providers."""

    platform_slug: str = ""

    @abstractmethod
    def is_configured(self) -> bool:
        """Return True if required API credentials are present in environment."""

    @abstractmethod
    async def search(self, query: str) -> list[ProviderResult]:
        """Search products via authorized API or return structured status."""


class AmazonCreatorsProvider(AuthorizedDataProvider):
    """Amazon India Associates Creators API provider interface."""

    platform_slug = "amazon"

    def is_configured(self) -> bool:
        return bool(
            os.getenv("AMAZON_ACCESS_KEY", "").strip()
            and os.getenv("AMAZON_SECRET_KEY", "").strip()
            and os.getenv("AMAZON_PARTNER_TAG", "").strip()
        )

    async def search(self, query: str) -> list[ProviderResult]:
        if not self.is_configured():
            return [
                ProviderResult(
                    platform="amazon",
                    data_source="amazon_creators_api",
                    status="API_CREDENTIALS_MISSING",
                    error="Missing AMAZON_ACCESS_KEY, AMAZON_SECRET_KEY, or AMAZON_PARTNER_TAG",
                )
            ]
        return [
            ProviderResult(
                platform="amazon",
                data_source="amazon_creators_api",
                status="ERROR",
                error="Live Creators API signing not executed in offline mode",
            )
        ]


class FlipkartAffiliateProvider(AuthorizedDataProvider):
    """Flipkart Affiliate API provider interface."""

    platform_slug = "flipkart"

    def is_configured(self) -> bool:
        return bool(
            os.getenv("FLIPKART_AFFILIATE_ID", "").strip()
            and os.getenv("FLIPKART_AFFILIATE_TOKEN", "").strip()
        )

    async def search(self, query: str) -> list[ProviderResult]:
        if not self.is_configured():
            return [
                ProviderResult(
                    platform="flipkart",
                    data_source="flipkart_affiliate_api",
                    status="API_CREDENTIALS_MISSING",
                    error="Missing FLIPKART_AFFILIATE_ID or FLIPKART_AFFILIATE_TOKEN",
                )
            ]
        headers = {
            "Fk-Affiliate-Id": os.getenv("FLIPKART_AFFILIATE_ID", "").strip(),
            "Fk-Affiliate-Token": os.getenv("FLIPKART_AFFILIATE_TOKEN", "").strip(),
        }
        url = "https://affiliate-api.flipkart.net/affiliate/1.0/search.json"
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.get(url, params={"query": query, "resultCount": 5}, headers=headers)
            if resp.status_code in {401, 403}:
                return [
                    ProviderResult(
                        platform="flipkart",
                        data_source="flipkart_affiliate_api",
                        status="AUTH_FAILED",
                        error=f"Flipkart Affiliate API auth failed (HTTP {resp.status_code})",
                    )
                ]
            resp.raise_for_status()
            payload = resp.json()
        except Exception as exc:
            return [
                ProviderResult(
                    platform="flipkart",
                    data_source="flipkart_affiliate_api",
                    status="ERROR",
                    error=str(exc),
                )
            ]

        results: list[ProviderResult] = []
        for item in payload.get("products", []):
            info = item.get("productBaseInfoV1", {})
            title = info.get("title")
            price = (info.get("flipkartSellingPrice") or {}).get("amount")
            prod_url = info.get("productUrl")
            if not (title and price and float(price) > 0 and prod_url):
                continue
            results.append(
                ProviderResult(
                    platform="flipkart",
                    data_source="flipkart_affiliate_api",
                    status="SUCCESS",
                    title=title,
                    product_url=prod_url,
                    price=float(price),
                    currency=(info.get("flipkartSellingPrice") or {}).get("currency", "INR"),
                    in_stock=info.get("inStock", True),
                )
            )
        return results


class NoPublicApiProvider(AuthorizedDataProvider):
    """Placeholder interface for platforms without a public self-serve API."""

    def __init__(self, platform_slug: str) -> None:
        self.platform_slug = platform_slug

    def is_configured(self) -> bool:
        return False

    async def search(self, query: str) -> list[ProviderResult]:
        return [
            ProviderResult(
                platform=self.platform_slug,
                data_source="none",
                status="NO_VERIFIED_AUTHORIZED_SOURCE",
                error=f"No public self-serve API available for {self.platform_slug}",
            )
        ]
