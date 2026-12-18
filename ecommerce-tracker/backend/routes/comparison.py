"""Price comparison and price history API routes."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from database.connection import get_db
from services.price_comparison import PriceComparisonService
from services.price_history import PriceHistoryService

router = APIRouter(prefix="/comparison", tags=["Comparison & History"])


@router.get("/{product_id}")
def compare_prices(product_id: int, db: Session = Depends(get_db)) -> dict:
    """Compare current prices for a product across all tracked platforms."""
    result = PriceComparisonService.compare_product_prices(db, product_id)
    if not result:
        raise HTTPException(status_code=404, detail="Product not found")
    return result


@router.get("/{product_id}/history")
def get_price_history(
    product_id: int,
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> dict:
    """Retrieve historical price snapshots for a product."""
    history = PriceHistoryService.get_history(db, product_id, limit=limit)
    return {
        "product_id": product_id,
        "count": len(history),
        "history": history,
    }
