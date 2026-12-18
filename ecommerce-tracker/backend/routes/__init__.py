"""API route modules."""

from routes.analytics import router as analytics_router
from routes.comparison import router as comparison_router
from routes.notifications import router as notifications_router
from routes.products import router as products_router

__all__ = ["products_router", "comparison_router", "analytics_router", "notifications_router"]
