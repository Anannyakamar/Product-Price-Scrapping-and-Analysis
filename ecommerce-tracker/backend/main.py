"""FastAPI application entry point for E-Commerce Price Comparison & Tracking System."""

from contextlib import asynccontextmanager
import logging
import os

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from database.connection import init_db
from routes import analytics_router, comparison_router, notifications_router, products_router
from services.scheduler_service import TrackerScheduler

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

scheduler = TrackerScheduler()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize database tables and background price scheduler on startup."""
    logger.info("Initializing database...")
    init_db()
    if os.getenv("ENABLE_SCHEDULER", "false").lower() == "true":
        scheduler.start()
    yield
    await scheduler.stop()
    logger.info("Shutting down application...")


app = FastAPI(
    title=os.getenv("APP_NAME", "E-Commerce Price Comparison & Tracking System"),
    version="1.0.0",
    description="REST API for multi-platform product scraping, price comparison, and history tracking.",
    lifespan=lifespan,
)

# Configure CORS
raw_origins = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
allowed_origins = [origin.strip() for origin in raw_origins.split(",") if origin.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
    """Catch-all exception handler to return clean JSON error responses."""
    logger.exception("Unhandled exception: %s", exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred."},
    )


app.include_router(products_router, prefix="/api")
app.include_router(comparison_router, prefix="/api")
app.include_router(analytics_router, prefix="/api")
app.include_router(notifications_router, prefix="/api")


@app.get("/health", tags=["Health"])
@app.get("/api/health", tags=["Health"])
def health_check() -> dict[str, str]:
    """Health check endpoint."""
    return {
        "status": "healthy",
        "message": "Ecommerce Tracker API is running",
    }
