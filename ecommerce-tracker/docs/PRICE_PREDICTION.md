# Price Prediction & Forecasting Documentation

## Architecture
The forecasting engine lives in `backend/services/price_prediction.py` (`PricePredictionService`) and exposes REST endpoints under `/api/analytics/products/{product_id}/prediction*`.

## Available Models
1. **`moving_average`** (Min 3 observations): Trailing 7-point average baseline.
2. **`exponential_smoothing`** (Min 5 observations): Holt's linear trend / exponential smoothing (`alpha=0.35`, `beta=0.15`).
3. **`arima`** (Min 15 observations): Differenced AR(1) model fitted via OLS on first differences.
4. **`auto`**: Evaluates eligible models on a chronological 80/20 train/test split and selects the model with the lowest validation RMSE.

## Evaluation & Reliability
- **Chronological Split**: Strictly earlier 80% training, later 20% testing (zero future leakage).
- **Metrics**: `MAE`, `RMSE`, `MAPE`.
- **Uncertainty Intervals**: Residual-based 95% intervals (`± 1.96 * residual_std * sqrt(step)`). These are statistical estimates, not guaranteed price bounds.
- **Reliability**: `INSUFFICIENT_DATA` (`< 3`), `LOW` (`3–7`), `MODERATE` (`8–19`), `HIGH` (`>= 20`).

## API Endpoints
- `GET /api/analytics/products/{product_id}/prediction?horizon=7&model=auto`
- `GET /api/analytics/products/{product_id}/prediction/evaluation`
- `GET /api/analytics/products/{product_id}/prediction/models`
- `GET /api/analytics/products/{product_id}/prediction/summary`
