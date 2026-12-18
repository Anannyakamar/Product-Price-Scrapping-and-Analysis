"""Product matching service to group identical products across platforms."""

from difflib import SequenceMatcher
import re
from typing import Optional

from sqlalchemy.orm import Session

from database.models import Product


class ProductMatcherService:
    """Normalizes product titles and matches scraped listings to canonical products."""

    @staticmethod
    def normalize_title(title: str) -> str:
        """Lowercase, strip punctuation, and collapse whitespace for matching."""
        cleaned = re.sub(r"[^a-z0-9\s]", " ", title.lower())
        return re.sub(r"\s+", " ", cleaned).strip()

    @classmethod
    def similarity_score(cls, title_a: str, title_b: str) -> float:
        """Return a similarity ratio in [0.0, 1.0] between two product titles."""
        norm_a = cls.normalize_title(title_a)
        norm_b = cls.normalize_title(title_b)
        return SequenceMatcher(None, norm_a, norm_b).ratio()

    @classmethod
    def find_or_create_product(
        cls,
        db: Session,
        title: str,
        brand: Optional[str] = None,
        category: Optional[str] = None,
        image_url: Optional[str] = None,
        threshold: float = 0.8,
    ) -> Product:
        """Find an existing matching product or create a new canonical Product record."""
        normalized = cls.normalize_title(title)

        exact = db.query(Product).filter(Product.normalized_name == normalized).first()
        if exact:
            return exact

        candidates = db.query(Product).all()
        best_match: Optional[Product] = None
        best_score = 0.0
        for candidate in candidates:
            score = cls.similarity_score(normalized, candidate.normalized_name)
            if score > best_score:
                best_score = score
                best_match = candidate

        if best_match and best_score >= threshold:
            return best_match

        product = Product(
            name=title,
            normalized_name=normalized,
            brand=brand,
            category=category,
            image_url=image_url,
        )
        db.add(product)
        db.commit()
        db.refresh(product)
        return product
