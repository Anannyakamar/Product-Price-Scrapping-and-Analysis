"""Advanced statistical data analysis: EDA, moving averages, volatility, and Z-score anomalies."""

import math
import statistics
from typing import Any

from sqlalchemy.orm import Session

from database.models import Platform, PriceHistory, Product, ProductPrice


class AdvancedAnalyticsService:
    """Computes EDA, moving averages, volatility, and Z-score anomalies from DB records."""

    @staticmethod
    def get_eda_summary(db: Session) -> dict[str, Any]:
        """Compute Exploratory Data Analysis summary from actual database records."""
        prices = [float(r[0]) for r in db.query(ProductPrice.price).all() if r[0] is not None]
        null_prices = db.query(ProductPrice).filter(ProductPrice.price.is_(None)).count()
        total_products = db.query(Product).count()
        total_history = db.query(PriceHistory).count()

        if not prices:
            return {
                "total_products": total_products,
                "total_price_records": 0,
                "total_history_records": total_history,
                "missing_price_records": null_prices,
                "distribution": None,
                "platform_distribution": [],
            }

        sorted_p = sorted(prices)
        n = len(sorted_p)
        median = statistics.median(sorted_p)
        mean = sum(sorted_p) / n

        plat_rows = (
            db.query(Platform.name, ProductPrice.price)
            .join(ProductPrice, Platform.id == ProductPrice.platform_id)
            .all()
        )
        by_plat: dict[str, list[float]] = {}
        for pname, pval in plat_rows:
            if pval is not None:
                by_plat.setdefault(pname, []).append(float(pval))

        platform_dist = [
            {
                "platform": pname,
                "count": len(vals),
                "min": min(vals),
                "max": max(vals),
                "mean": round(sum(vals) / len(vals), 2),
            }
            for pname, vals in by_plat.items()
        ]

        return {
            "total_products": total_products,
            "total_price_records": n,
            "total_history_records": total_history,
            "missing_price_records": null_prices,
            "distribution": {
                "min": sorted_p[0],
                "max": sorted_p[-1],
                "mean": round(mean, 2),
                "median": round(median, 2),
            },
            "platform_distribution": platform_dist,
        }

    @staticmethod
    def get_moving_averages(db: Session, product_id: int) -> dict[str, Any]:
        """Compute 7-point/day SMA, 30-point/day SMA, and EMA from PriceHistory."""
        rows = (
            db.query(PriceHistory)
            .filter(PriceHistory.product_id == product_id)
            .order_by(PriceHistory.recorded_at.asc(), PriceHistory.id.asc())
            .all()
        )
        if not rows:
            return {"product_id": product_id, "count": 0, "series": []}

        prices = [float(r.price) for r in rows]
        alpha = 2.0 / (7 + 1)
        ema = prices[0]
        series = []
        for idx, row in enumerate(rows):
            p = prices[idx]
            sma_7 = sum(prices[max(0, idx - 6) : idx + 1]) / min(idx + 1, 7)
            sma_30 = sum(prices[max(0, idx - 29) : idx + 1]) / min(idx + 1, 30)
            ema = p if idx == 0 else (alpha * p + (1 - alpha) * ema)
            series.append(
                {
                    "recorded_at": row.recorded_at.isoformat(),
                    "price": p,
                    "sma_7": round(sma_7, 2),
                    "sma_30": round(sma_30, 2),
                    "ema_7": round(ema, 2),
                }
            )
        return {"product_id": product_id, "count": len(series), "series": series}

    @staticmethod
    def get_price_volatility(db: Session, product_id: int) -> dict[str, Any]:
        """Compute standard deviation, variance, and fluctuation percentage."""
        rows = (
            db.query(PriceHistory.price)
            .filter(PriceHistory.product_id == product_id)
            .all()
        )
        prices = [float(r[0]) for r in rows if r[0] is not None]
        if len(prices) < 2:
            return {
                "product_id": product_id,
                "count": len(prices),
                "std_dev": None,
                "variance": None,
                "fluctuation_pct": None,
                "insufficient_data": True,
            }

        std_dev = statistics.stdev(prices)
        variance = statistics.variance(prices)
        min_p, max_p = min(prices), max(prices)
        fluctuation_pct = ((max_p - min_p) / min_p * 100.0) if min_p > 0 else 0.0
        return {
            "product_id": product_id,
            "count": len(prices),
            "std_dev": round(std_dev, 2),
            "variance": round(variance, 2),
            "fluctuation_pct": round(fluctuation_pct, 2),
            "insufficient_data": False,
        }

    @staticmethod
    def detect_anomalies(
        db: Session, product_id: int, z_threshold: float = 2.0
    ) -> dict[str, Any]:
        """Detect statistical price outliers using Z-score."""
        rows = (
            db.query(PriceHistory)
            .filter(PriceHistory.product_id == product_id)
            .order_by(PriceHistory.recorded_at.asc(), PriceHistory.id.asc())
            .all()
        )
        if len(rows) < 3:
            return {
                "product_id": product_id,
                "count": len(rows),
                "anomalies": [],
                "insufficient_data": True,
            }

        prices = [float(r.price) for r in rows]
        mean = sum(prices) / len(prices)
        std_dev = math.sqrt(sum((p - mean) ** 2 for p in prices) / len(prices))
        if std_dev == 0:
            return {
                "product_id": product_id,
                "count": len(rows),
                "anomalies": [],
                "insufficient_data": False,
            }

        anomalies = []
        for row in rows:
            p = float(row.price)
            z = (p - mean) / std_dev
            if abs(z) >= z_threshold:
                anomalies.append(
                    {
                        "history_id": row.id,
                        "price": p,
                        "z_score": round(z, 2),
                        "direction": "spike" if z > 0 else "drop",
                        "recorded_at": row.recorded_at.isoformat(),
                    }
                )
        return {
            "product_id": product_id,
            "count": len(rows),
            "anomalies": anomalies,
            "insufficient_data": False,
        }
