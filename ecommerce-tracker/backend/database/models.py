"""SQLAlchemy ORM models for Products, Platforms, Product Prices, and Price History."""

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from database.connection import Base


def utc_now() -> datetime:
    """Return the current UTC timestamp."""
    return datetime.now(timezone.utc)


class Platform(Base):
    """Supported e-commerce platform (e.g., Amazon, Flipkart, Nykaa)."""

    __tablename__ = "platforms"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False, index=True)
    slug = Column(String(50), unique=True, nullable=False, index=True)
    base_url = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    prices = relationship("ProductPrice", back_populates="platform", cascade="all, delete-orphan")
    price_history = relationship(
        "PriceHistory", back_populates="platform", cascade="all, delete-orphan"
    )


class Product(Base):
    """Canonical product entity matched across multiple platforms."""

    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    normalized_name = Column(String(255), nullable=False, index=True)
    brand = Column(String(120), nullable=True, index=True)
    category = Column(String(120), nullable=True, index=True)
    description = Column(Text, nullable=True)
    image_url = Column(String(500), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    prices = relationship("ProductPrice", back_populates="product", cascade="all, delete-orphan")
    price_history = relationship(
        "PriceHistory", back_populates="product", cascade="all, delete-orphan"
    )


class ProductPrice(Base):
    """Current latest price listing for a product on a specific platform."""

    __tablename__ = "product_prices"
    __table_args__ = (
        UniqueConstraint("product_id", "platform_id", name="uq_product_platform_price"),
    )

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(
        Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True
    )
    platform_id = Column(
        Integer, ForeignKey("platforms.id", ondelete="CASCADE"), nullable=False, index=True
    )
    price = Column(Float, nullable=False)
    original_price = Column(Float, nullable=True)
    currency = Column(String(10), default="INR", nullable=False)
    product_url = Column(String(500), nullable=False)
    in_stock = Column(Boolean, default=True, nullable=False)
    rating = Column(Float, nullable=True)
    last_scraped_at = Column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    product = relationship("Product", back_populates="prices")
    platform = relationship("Platform", back_populates="prices")


class PriceHistory(Base):
    """Historical price snapshot for tracking price trends over time."""

    __tablename__ = "price_history"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(
        Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True
    )
    platform_id = Column(
        Integer, ForeignKey("platforms.id", ondelete="CASCADE"), nullable=False, index=True
    )
    price = Column(Float, nullable=False)
    currency = Column(String(10), default="INR", nullable=False)
    recorded_at = Column(DateTime(timezone=True), default=utc_now, nullable=False, index=True)

    product = relationship("Product", back_populates="price_history")
    platform = relationship("Platform", back_populates="price_history")


class PriceAlert(Base):
    """Target price alert and notification log for a tracked product."""

    __tablename__ = "price_alerts"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(
        Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True
    )
    target_price = Column(Float, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    triggered_at = Column(DateTime(timezone=True), nullable=True)
    triggered_price = Column(Float, nullable=True)
    status = Column(String(40), default="active", nullable=False)  # active | triggered | disabled
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    product = relationship("Product")


class NotificationHistory(Base):
    """Audit log of email notifications sent or attempted."""

    __tablename__ = "notification_history"

    id = Column(Integer, primary_key=True, index=True)
    alert_id = Column(
        Integer, ForeignKey("price_alerts.id", ondelete="SET NULL"), nullable=True, index=True
    )
    product_id = Column(
        Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=True, index=True
    )
    recipient_email = Column(String(255), nullable=False, index=True)
    notification_type = Column(String(60), nullable=False, index=True)
    subject = Column(String(255), nullable=False)
    status = Column(String(30), default="PENDING", nullable=False, index=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    sent_at = Column(DateTime(timezone=True), nullable=True)

    product = relationship("Product")
    alert = relationship("PriceAlert")
