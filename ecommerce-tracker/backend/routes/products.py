"""Product CRUD, search, history, and price-stats API routes."""

from datetime import datetime
import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from database.connection import get_db
from database.models import Product
from schemas import ProductCreate, ProductUpdate
from services.price_history import PriceHistoryService
from services.product_matcher import ProductMatcherService
from services.scraper_service import ScraperService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/products", tags=["Products"])


def _serialize_product(p: Product) -> dict:
    return {
        "id": p.id,
        "name": p.name,
        "brand": p.brand,
        "category": p.category,
        "description": p.description,
        "image_url": p.image_url,
        "created_at": p.created_at.isoformat(),
        "updated_at": p.updated_at.isoformat() if p.updated_at else None,
    }


@router.post("/", status_code=status.HTTP_201_CREATED)
def create_product(payload: ProductCreate, db: Session = Depends(get_db)) -> dict:
    """Create a new tracked product (or return existing matched product)."""
    normalized = ProductMatcherService.normalize_title(payload.name)
    existing = db.query(Product).filter(Product.normalized_name == normalized).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Product '{payload.name}' already exists with ID {existing.id}.",
        )

    product = Product(
        name=payload.name.strip(),
        normalized_name=normalized,
        brand=payload.brand.strip() if payload.brand else None,
        category=payload.category.strip() if payload.category else None,
        description=payload.description,
        image_url=str(payload.image_url) if payload.image_url else None,
    )
    db.add(product)
    db.commit()
    db.refresh(product)
    return _serialize_product(product)


@router.get("/")
def list_products(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    q: Optional[str] = Query(None, description="Filter by product name or brand"),
    category: Optional[str] = Query(None, description="Filter by category"),
    sort: str = Query("newest", pattern="^(newest|oldest|name)$"),
    db: Session = Depends(get_db),
) -> dict:
    """List tracked products with pagination, filtering, and sorting."""
    query = db.query(Product)
    if q:
        pattern = f"%{q.strip()}%"
        query = query.filter(Product.name.ilike(pattern) | Product.brand.ilike(pattern))
    if category:
        query = query.filter(Product.category.ilike(f"%{category.strip()}%"))

    total = query.count()
    if sort == "name":
        query = query.order_by(Product.name.asc())
    elif sort == "oldest":
        query = query.order_by(Product.id.asc())
    else:
        query = query.order_by(Product.id.desc())

    products = query.offset(skip).limit(limit).all()
    return {
        "total": total,
        "count": len(products),
        "skip": skip,
        "limit": limit,
        "items": [_serialize_product(p) for p in products],
    }


@router.get("/search")
async def search_products(
    q: str = Query(..., min_length=2, description="Product search query"),
    platforms: Optional[str] = Query(
        None, description="Comma-separated platform slugs (e.g., amazon,flipkart)"
    ),
    db: Session = Depends(get_db),
) -> dict:
    """Search across e-commerce platforms, persist matched results, and return them."""
    platform_list = [p.strip() for p in platforms.split(",")] if platforms else None
    try:
        scraped = await ScraperService.search_all_platforms(q, platforms=platform_list)
        product_ids = ScraperService.save_scraped_products(db, scraped)
        return {
            "query": q,
            "total_results": len(scraped),
            "product_ids": product_ids,
            "results": [
                {
                    "platform": item.platform_name,
                    "platform_slug": item.platform_slug,
                    "title": item.title,
                    "price": item.price,
                    "original_price": item.original_price,
                    "currency": item.currency,
                    "product_url": item.product_url,
                    "image_url": item.image_url,
                    "in_stock": item.in_stock,
                    "rating": item.rating,
                }
                for item in scraped
            ],
        }
    except Exception as exc:
        logger.exception("Error searching products for query '%s': %s", q, exc)
        raise HTTPException(status_code=500, detail="Failed to search products") from exc


@router.get("/{product_id}")
def get_product(product_id: int, db: Session = Depends(get_db)) -> dict:
    """Retrieve a single product by ID."""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return _serialize_product(product)


@router.put("/{product_id}")
def update_product(
    product_id: int, payload: ProductUpdate, db: Session = Depends(get_db)
) -> dict:
    """Update an existing tracked product."""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    if payload.name is not None:
        product.name = payload.name.strip()
        product.normalized_name = ProductMatcherService.normalize_title(payload.name)
    if payload.brand is not None:
        product.brand = payload.brand.strip() or None
    if payload.category is not None:
        product.category = payload.category.strip() or None
    if payload.description is not None:
        product.description = payload.description
    if payload.image_url is not None:
        product.image_url = str(payload.image_url)

    db.commit()
    db.refresh(product)
    return _serialize_product(product)


@router.delete("/{product_id}", status_code=status.HTTP_200_OK)
def delete_product(product_id: int, db: Session = Depends(get_db)) -> dict:
    """Delete a tracked product and its associated prices/history."""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    db.delete(product)
    db.commit()
    return {"deleted": True, "product_id": product_id}


@router.get("/{product_id}/history")
def get_product_history(
    product_id: int,
    limit: int = Query(100, ge=1, le=500),
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    db: Session = Depends(get_db),
) -> dict:
    """Retrieve historical price snapshots for a product with optional date filtering."""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    history = PriceHistoryService.get_history(
        db, product_id, limit=limit, start_date=start_date, end_date=end_date
    )
    return {"product_id": product_id, "count": len(history), "history": history}


@router.get("/{product_id}/price-stats")
def get_product_price_stats(product_id: int, db: Session = Depends(get_db)) -> dict:
    """Retrieve aggregated price statistics for a product."""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return PriceHistoryService.get_price_stats(db, product_id)
