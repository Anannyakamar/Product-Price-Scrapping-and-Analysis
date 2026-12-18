"""Price history service for recording and analyzing historical price snapshots."""

from datetime import datetime
from typing import Any, Optional

from sqlalchemy.orm import Session

from database.models import Platform, PriceHistory


class PriceHistoryService:
    """Manages historical price records and price statistics for products."""

    @staticmethod
    def record_price(
        db: Session,
        product_id: int,
        platform_id: int,
        price: float,
        currency: str = "INR",
    ) -> Optional[PriceHistory]:
        """Insert a new historical price snapshot, avoiding duplicate consecutive prices."""
        latest = (
            db.query(PriceHistory)
            .filter(
                PriceHistory.product_id == product_id,
                PriceHistory.platform_id == platform_id,
            )
            .order_by(PriceHistory.recorded_at.desc(), PriceHistory.id.desc())
            .first()
        )
        if latest and latest.price == price and latest.currency == currency:
            return latest

        entry = PriceHistory(
            product_id=product_id,
            platform_id=platform_id,
            price=price,
            currency=currency,
        )
        db.add(entry)
        db.commit()
        db.refresh(entry)
        return entry

    @staticmethod
    def get_history(
        db: Session,
        product_id: int,
        limit: int = 100,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> list[dict[str, Any]]:
        """Return chronological price history for a given product with optional date filters."""
        query = (
            db.query(PriceHistory, Platform.name, Platform.slug)
            .join(Platform, PriceHistory.platform_id == Platform.id)
            .filter(PriceHistory.product_id == product_id)
        )
        if start_date:
            query = query.filter(PriceHistory.recorded_at >= start_date)
        if end_date:
            query = query.filter(PriceHistory.recorded_at <= end_date)

        rows = (
            query.order_by(PriceHistory.recorded_at.asc(), PriceHistory.id.asc())
            .limit(limit)
            .all()
        )
        return [
            {
                "id": record.id,
                "product_id": record.product_id,
                "platform": platform_name,
                "platform_slug": platform_slug,
                "price": record.price,
                "currency": record.currency,
                "recorded_at": record.recorded_at.isoformat(),
            }
            for record, platform_name, platform_slug in rows
        ]

    @classmethod
    def get_price_stats(cls, db: Session, product_id: int) -> dict[str, Any]:
        """Compute current, previous, lowest, highest, average, and change stats."""
        history = cls.get_history(db, product_id, limit=500)
        if not history:
            return {
                "product_id": product_id,
                "count": 0,
                "current_price": None,
                "previous_price": None,
                "lowest_price": None,
                "highest_price": None,
                "average_price": None,
                "price_change": None,
                "price_change_percentage": None,
                "history": [],
            }

        prices = [float(item["price"]) for item in history]
        current_price = prices[-1]
        previous_price = prices[-2] if len(prices) >= 2 else None
        price_change = (
            round(current_price - previous_price, 2) if previous_price is not None else 0.0
        )
        price_change_pct = (
            round((price_change / previous_price) * 100, 2)
            if previous_price and previous_price > 0
            else 0.0
        )

        return {
            "product_id": product_id,
            "count": len(history),
            "current_price": current_price,
            "previous_price": previous_price,
            "lowest_price": min(prices),
            "highest_price": max(prices),
            "average_price": round(sum(prices) / len(prices), 2),
            "price_change": price_change,
            "price_change_percentage": price_change_pct,
            "history": history,
        }
