"""Analytics and price-drop alert API routes."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from database.connection import get_db
from database.models import Product
from schemas import AlertCreate
from services.advanced_analytics import AdvancedAnalyticsService
from services.analytics_service import AnalyticsService
from services.notification_service import NotificationService
from services.price_prediction import MIN_OBS, PricePredictionService

router = APIRouter(tags=["Analytics & Alerts"])


@router.get("/analytics/dashboard")
def get_dashboard_analytics(db: Session = Depends(get_db)) -> dict:
    """Return real-time dashboard statistics from database records."""
    return AnalyticsService.get_dashboard_stats(db)


@router.get("/analytics/platforms")
def get_platform_analytics(db: Session = Depends(get_db)) -> dict:
    """Return tracked product counts and average prices per platform."""
    return {"platforms": AnalyticsService.get_platform_stats(db)}


@router.post("/alerts/", status_code=status.HTTP_201_CREATED)
def create_price_alert(payload: AlertCreate, db: Session = Depends(get_db)) -> dict:
    """Create a target-price drop alert for a product."""
    try:
        alert = NotificationService.create_alert(
            db, product_id=payload.product_id, target_price=payload.target_price
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {
        "id": alert.id,
        "product_id": alert.product_id,
        "target_price": alert.target_price,
        "status": alert.status,
        "created_at": alert.created_at.isoformat(),
    }


@router.get("/alerts/")
def list_price_alerts(
    product_id: Optional[int] = Query(None, ge=1),
    db: Session = Depends(get_db),
) -> dict:
    """List all price-drop alerts."""
    alerts = NotificationService.list_alerts(db, product_id=product_id)
    return {"count": len(alerts), "alerts": alerts}


@router.get("/analytics/eda")
def get_eda_summary(db: Session = Depends(get_db)) -> dict:
    """Return Exploratory Data Analysis summary from database records."""
    return AdvancedAnalyticsService.get_eda_summary(db)


@router.get("/analytics/products/{product_id}/moving-averages")
def get_product_moving_averages(product_id: int, db: Session = Depends(get_db)) -> dict:
    """Return 7-day SMA, 30-day SMA, and EMA for a product."""
    return AdvancedAnalyticsService.get_moving_averages(db, product_id)


@router.get("/analytics/products/{product_id}/volatility")
def get_product_volatility(product_id: int, db: Session = Depends(get_db)) -> dict:
    """Return price volatility metrics for a product."""
    return AdvancedAnalyticsService.get_price_volatility(db, product_id)


@router.get("/analytics/products/{product_id}/anomalies")
def get_product_anomalies(
    product_id: int,
    z_threshold: float = Query(2.0, gt=0.5, le=5.0),
    db: Session = Depends(get_db),
) -> dict:
    """Return Z-score-based price anomalies for a product."""
    return AdvancedAnalyticsService.detect_anomalies(db, product_id, z_threshold=z_threshold)


@router.get("/analytics/products/{product_id}/prediction")
def get_product_prediction(
    product_id: int,
    horizon: int = Query(7, description="Forecast horizon: 7, 15, or 30"),
    model: str = Query("auto", description="Model: auto, moving_average, exponential_smoothing, or arima"),
    db: Session = Depends(get_db),
) -> dict:
    """Generate ML/statistical price prediction for a product."""
    try:
        return PricePredictionService.generate_prediction(
            db, product_id, horizon=horizon, model=model
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/analytics/products/{product_id}/prediction/evaluation")
def get_prediction_evaluation(product_id: int, db: Session = Depends(get_db)) -> dict:
    """Return chronological train/test evaluation metrics for a product."""
    if not db.query(Product).filter(Product.id == product_id).first():
        raise HTTPException(status_code=404, detail="Product not found")
    series = PricePredictionService.prepare_series(db, product_id)
    return PricePredictionService.evaluate_models(series["prices"])


@router.get("/analytics/products/{product_id}/prediction/models")
def get_available_prediction_models(product_id: int, db: Session = Depends(get_db)) -> dict:
    """List forecasting models and eligibility for a product."""
    if not db.query(Product).filter(Product.id == product_id).first():
        raise HTTPException(status_code=404, detail="Product not found")
    series = PricePredictionService.prepare_series(db, product_id)
    n = series["count"]
    return {
        "product_id": product_id,
        "observations": n,
        "models": [
            {"name": m, "min_observations": req, "eligible": n >= req}
            for m, req in MIN_OBS.items()
        ],
    }


@router.get("/analytics/products/{product_id}/prediction/summary")
def get_prediction_summary(product_id: int, db: Session = Depends(get_db)) -> dict:
    """Return default 7-day auto forecast summary."""
    try:
        return PricePredictionService.generate_prediction(db, product_id, horizon=7, model="auto")
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
