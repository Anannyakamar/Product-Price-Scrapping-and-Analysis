"""Analytics service computing real-time statistics from database records."""

from typing import Any

from sqlalchemy import func
from sqlalchemy.orm import Session

from database.models import Platform, PriceHistory, Product, ProductPrice


class AnalyticsService:
    """Provides dashboard and platform-level analytics from persisted data."""

    @staticmethod
    def get_dashboard_stats(db: Session) -> dict[str, Any]:
        """Compute overall dashboard KPIs from actual database records."""
        total_products = db.query(func.count(Product.id)).scalar() or 0
        total_platforms = db.query(func.count(Platform.id)).scalar() or 0

        recent_updates = (
            db.query(ProductPrice, Product.name, Platform.name)
            .join(Product, ProductPrice.product_id == Product.id)
            .join(Platform, ProductPrice.platform_id == Platform.id)
            .order_by(ProductPrice.last_scraped_at.desc())
            .limit(10)
            .all()
        )

        drops = 0
        increases = 0
        product_ids = [p.id for p in db.query(Product.id).all()]
        for pid in product_ids:
            last_two = (
                db.query(PriceHistory.price)
                .filter(PriceHistory.product_id == pid)
                .order_by(PriceHistory.recorded_at.desc(), PriceHistory.id.desc())
                .limit(2)
                .all()
            )
            if len(last_two) == 2:
                latest_price, prev_price = last_two[0][0], last_two[1][0]
                if latest_price < prev_price:
                    drops += 1
                elif latest_price > prev_price:
                    increases += 1

        return {
            "total_products": total_products,
            "total_platforms": total_platforms,
            "price_drops": drops,
            "price_increases": increases,
            "recent_updates": [
                {
                    "product_id": price.product_id,
                    "product_name": prod_name,
                    "platform": plat_name,
                    "price": price.price,
                    "currency": price.currency,
                    "last_scraped_at": price.last_scraped_at.isoformat(),
                }
                for price, prod_name, plat_name in recent_updates
            ],
        }

    @staticmethod
    def get_platform_stats(db: Session) -> list[dict[str, Any]]:
        """Return tracked product count and average price per platform."""
        rows = (
            db.query(
                Platform.id,
                Platform.name,
                Platform.slug,
                Platform.is_active,
                func.count(ProductPrice.id).label("tracked_count"),
                func.avg(ProductPrice.price).label("avg_price"),
            )
            .outerjoin(ProductPrice, Platform.id == ProductPrice.platform_id)
            .group_by(Platform.id)
            .all()
        )
        return [
            {
                "id": r.id,
                "name": r.name,
                "slug": r.slug,
                "is_active": r.is_active,
                "tracked_products": r.tracked_count,
                "average_price": round(float(r.avg_price), 2) if r.avg_price else None,
            }
            for r in rows
        ]
