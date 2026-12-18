"""Price comparison service for ranking platform offers and computing savings."""

from typing import Any

from sqlalchemy.orm import Session

from database.models import Platform, Product, ProductPrice


class PriceComparisonService:
    """Compares current prices for a product across all available platforms."""

    @staticmethod
    def compare_product_prices(db: Session, product_id: int) -> dict[str, Any]:
        """Return sorted platform offers, best deal, and max savings for a product."""
        product = db.query(Product).filter(Product.id == product_id).first()
        if not product:
            return {}

        rows = (
            db.query(ProductPrice, Platform)
            .join(Platform, ProductPrice.platform_id == Platform.id)
            .filter(ProductPrice.product_id == product_id)
            .order_by(ProductPrice.price.asc())
            .all()
        )

        offers = [
            {
                "platform": platform.name,
                "platform_slug": platform.slug,
                "price": price_row.price,
                "original_price": price_row.original_price,
                "currency": price_row.currency,
                "product_url": price_row.product_url,
                "in_stock": price_row.in_stock,
                "rating": price_row.rating,
                "last_scraped_at": price_row.last_scraped_at.isoformat(),
            }
            for price_row, platform in rows
        ]

        best_offer = offers[0] if offers else None
        highest_price = max((o["price"] for o in offers), default=0.0)
        lowest_price = best_offer["price"] if best_offer else 0.0

        return {
            "product": {
                "id": product.id,
                "name": product.name,
                "brand": product.brand,
                "category": product.category,
                "image_url": product.image_url,
            },
            "offers": offers,
            "best_deal": best_offer,
            "max_savings": round(highest_price - lowest_price, 2) if offers else 0.0,
        }
