"""Machine learning & statistical price prediction service."""

from datetime import datetime, timedelta, timezone
import math
from typing import Any, Optional

from sqlalchemy.orm import Session

from database.models import PriceHistory, Product

VALID_HORIZONS = {7, 15, 30}
VALID_MODELS = {"auto", "moving_average", "exponential_smoothing", "arima"}
MIN_OBS = {
    "moving_average": 3,
    "exponential_smoothing": 5,
    "arima": 15,
}


class PricePredictionService:
    """Forecasts future product prices using chronological validation and statistical models."""

    @staticmethod
    def prepare_series(db: Session, product_id: int) -> dict[str, Any]:
        """Retrieve, clean, and sort historical price observations."""
        rows = (
            db.query(PriceHistory)
            .filter(PriceHistory.product_id == product_id)
            .order_by(PriceHistory.recorded_at.asc(), PriceHistory.id.asc())
            .all()
        )
        cleaned: list[tuple[datetime, float]] = []
        for r in rows:
            if r.price is None or float(r.price) <= 0:
                continue
            ts = r.recorded_at
            if cleaned and cleaned[-1][0] == ts:
                cleaned[-1] = (ts, float(r.price))
            else:
                cleaned.append((ts, float(r.price)))

        frequency = "irregular"
        step_delta = timedelta(days=1)
        if len(cleaned) >= 2:
            deltas = [
                (cleaned[i][0] - cleaned[i - 1][0]).total_seconds()
                for i in range(1, len(cleaned))
            ]
            deltas.sort()
            median_sec = deltas[len(deltas) // 2]
            if 3000 <= median_sec <= 4200:
                frequency = "hourly"
                step_delta = timedelta(hours=1)
            elif 72000 <= median_sec <= 100800:
                frequency = "daily"
                step_delta = timedelta(days=1)

        return {
            "timestamps": [c[0] for c in cleaned],
            "prices": [c[1] for c in cleaned],
            "count": len(cleaned),
            "frequency": frequency,
            "step_delta": step_delta,
        }

    @staticmethod
    def _forecast_moving_average(prices: list[float], horizon: int) -> tuple[list[float], float]:
        window = min(7, len(prices))
        baseline = sum(prices[-window:]) / window
        fitted = [
            sum(prices[max(0, i - window + 1) : i + 1]) / min(i + 1, window)
            for i in range(len(prices))
        ]
        residuals = [prices[i] - fitted[i] for i in range(len(prices))]
        res_std = math.sqrt(sum(r * r for r in residuals) / max(1, len(residuals)))
        return [round(baseline, 2)] * horizon, res_std

    @staticmethod
    def _forecast_exponential_smoothing(
        prices: list[float], horizon: int, alpha: float = 0.35, beta: float = 0.15
    ) -> tuple[list[float], float]:
        level = prices[0]
        trend = (prices[1] - prices[0]) if len(prices) >= 2 else 0.0
        residuals = []
        for p in prices:
            pred = level + trend
            residuals.append(p - pred)
            new_level = alpha * p + (1 - alpha) * (level + trend)
            trend = beta * (new_level - level) + (1 - beta) * trend
            level = new_level

        res_std = math.sqrt(sum(r * r for r in residuals) / max(1, len(residuals)))
        preds = [round(max(0.01, level + (h + 1) * trend), 2) for h in range(horizon)]
        return preds, res_std

    @staticmethod
    def _forecast_arima(prices: list[float], horizon: int) -> tuple[list[float], float]:
        """Differenced AR(1) model fitted via OLS on first differences."""
        diffs = [prices[i] - prices[i - 1] for i in range(1, len(prices))]
        if len(diffs) < 3:
            return PricePredictionService._forecast_exponential_smoothing(prices, horizon)

        x = diffs[:-1]
        y = diffs[1:]
        mean_x = sum(x) / len(x)
        mean_y = sum(y) / len(y)
        denom = sum((xi - mean_x) ** 2 for xi in x)
        phi = (sum((xi - mean_x) * (yi - mean_y) for xi, yi in zip(x, y)) / denom) if denom > 0 else 0.0
        phi = max(-0.9, min(0.9, phi))
        c = mean_y - phi * mean_x

        residuals = [yi - (c + phi * xi) for xi, yi in zip(x, y)]
        res_std = math.sqrt(sum(r * r for r in residuals) / max(1, len(residuals)))

        last_price = prices[-1]
        last_diff = diffs[-1]
        preds = []
        for _ in range(horizon):
            next_diff = c + phi * last_diff
            last_price = max(0.01, last_price + next_diff)
            preds.append(round(last_price, 2))
            last_diff = next_diff
        return preds, res_std

    @classmethod
    def _run_model(cls, model_name: str, prices: list[float], horizon: int) -> tuple[list[float], float]:
        if model_name == "moving_average":
            return cls._forecast_moving_average(prices, horizon)
        if model_name == "exponential_smoothing":
            return cls._forecast_exponential_smoothing(prices, horizon)
        if model_name == "arima":
            return cls._forecast_arima(prices, horizon)
        raise ValueError(f"Unsupported model: {model_name}")

    @classmethod
    def evaluate_models(cls, prices: list[float]) -> dict[str, Any]:
        """Chronological 80/20 train/test evaluation with zero future leakage."""
        n = len(prices)
        if n < 5:
            return {"insufficient_data": True, "observations": n, "models": {}}

        split = max(3, int(n * 0.8))
        if split >= n:
            split = n - 1
        train = prices[:split]
        test = prices[split:]
        h = len(test)

        results: dict[str, Any] = {}
        for m in ("moving_average", "exponential_smoothing", "arima"):
            if len(train) < MIN_OBS[m]:
                continue
            preds, _ = cls._run_model(m, train, h)
            errors = [abs(t - p) for t, p in zip(test, preds)]
            sq_errors = [(t - p) ** 2 for t, p in zip(test, preds)]
            pct_errors = [abs(t - p) / t * 100.0 for t, p in zip(test, preds) if t > 0]
            results[m] = {
                "mae": round(sum(errors) / h, 2),
                "rmse": round(math.sqrt(sum(sq_errors) / h), 2),
                "mape": round(sum(pct_errors) / len(pct_errors), 2) if pct_errors else None,
            }

        return {
            "insufficient_data": False,
            "observations": n,
            "train_size": len(train),
            "test_size": len(test),
            "models": results,
        }

    @classmethod
    def generate_prediction(
        cls,
        db: Session,
        product_id: int,
        horizon: int = 7,
        model: str = "auto",
    ) -> dict[str, Any]:
        """Generate price forecast, evaluation, reliability, and buy/wait estimate."""
        if horizon not in VALID_HORIZONS:
            raise ValueError("Horizon must be 7, 15, or 30")
        if model not in VALID_MODELS:
            raise ValueError("Invalid model selection")

        product = db.query(Product).filter(Product.id == product_id).first()
        if not product:
            raise LookupError(f"Product {product_id} not found")

        series = cls.prepare_series(db, product_id)
        prices = series["prices"]
        n = series["count"]

        if n < MIN_OBS["moving_average"]:
            return {
                "product_id": product_id,
                "product_name": product.name,
                "insufficient_data": True,
                "observations": n,
                "min_required": MIN_OBS["moving_average"],
                "reliability": "INSUFFICIENT_DATA",
                "recommendation": {
                    "action": "INSUFFICIENT_DATA",
                    "reason": f"Need at least {MIN_OBS['moving_average']} valid historical observations (found {n}).",
                    "is_estimate": True,
                },
                "forecast": [],
            }

        evaluation = cls.evaluate_models(prices)
        selected_model = model
        if model == "auto":
            eval_models = evaluation.get("models", {})
            if eval_models:
                selected_model = min(eval_models, key=lambda k: eval_models[k]["rmse"])
            else:
                selected_model = "moving_average"
        elif n < MIN_OBS[model]:
            selected_model = "moving_average"

        preds, res_std = cls._run_model(selected_model, prices, horizon)
        last_ts = series["timestamps"][-1]
        step_delta = series["step_delta"]

        forecast_points = []
        for idx, val in enumerate(preds):
            margin = round(1.96 * res_std * math.sqrt(idx + 1), 2)
            forecast_points.append(
                {
                    "step": idx + 1,
                    "timestamp": (last_ts + step_delta * (idx + 1)).isoformat(),
                    "predicted_price": val,
                    "lower_bound": round(max(0.01, val - margin), 2),
                    "upper_bound": round(val + margin, 2),
                }
            )

        current_price = prices[-1]
        expected_final = preds[-1]
        abs_change = round(expected_final - current_price, 2)
        pct_change = round((abs_change / current_price) * 100.0, 2) if current_price > 0 else 0.0
        trend = "upward" if pct_change > 1.0 else "downward" if pct_change < -1.0 else "stable"

        reliability = "HIGH" if n >= 20 else "MODERATE" if n >= 8 else "LOW"
        if reliability == "LOW":
            action = "PRICE_LIKELY_STABLE"
            reason = "Limited historical observations; treat directional forecast as a rough estimate."
        elif pct_change <= -3.0:
            action = "CONSIDER_WAITING"
            reason = f"Forecast suggests a {abs(pct_change)}% decrease over the next {horizon} steps."
        elif pct_change >= 3.0:
            action = "CONSIDER_BUYING_SOON"
            reason = f"Forecast suggests a {pct_change}% increase over the next {horizon} steps."
        else:
            action = "PRICE_LIKELY_STABLE"
            reason = f"Expected price change ({pct_change}%) is within a stable range."

        return {
            "product_id": product_id,
            "product_name": product.name,
            "insufficient_data": False,
            "selected_model": selected_model,
            "horizon": horizon,
            "observations": n,
            "frequency": series["frequency"],
            "current_price": current_price,
            "expected_final_price": expected_final,
            "expected_change": abs_change,
            "expected_change_pct": pct_change,
            "trend": trend,
            "reliability": reliability,
            "evaluation": evaluation,
            "recommendation": {
                "action": action,
                "reason": reason,
                "is_estimate": True,
            },
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "forecast": forecast_points,
        }
