"""Pydantic request and response schemas for API validation."""

from typing import Optional
from pydantic import BaseModel, Field, HttpUrl


class ProductCreate(BaseModel):
    """Request schema for creating a new product."""

    name: str = Field(..., min_length=2, max_length=255)
    brand: Optional[str] = Field(None, max_length=120)
    category: Optional[str] = Field(None, max_length=120)
    description: Optional[str] = None
    image_url: Optional[HttpUrl] = None


class ProductUpdate(BaseModel):
    """Request schema for updating an existing product."""

    name: Optional[str] = Field(None, min_length=2, max_length=255)
    brand: Optional[str] = Field(None, max_length=120)
    category: Optional[str] = Field(None, max_length=120)
    description: Optional[str] = None
    image_url: Optional[HttpUrl] = None


class ProductOut(BaseModel):
    """Response schema for a product."""

    id: int
    name: str
    brand: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = None
    image_url: Optional[str] = None
    created_at: str


class AlertCreate(BaseModel):
    """Request schema for creating a price-drop alert."""

    product_id: int = Field(..., ge=1)
    target_price: float = Field(..., gt=0)
