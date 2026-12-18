"""Notification service for target-price alerts and price-drop detection."""

import logging
from typing import Any

from sqlalchemy.orm import Session

from database.models import NotificationHistory, PriceAlert, Product, utc_now
from services.email_service import EmailService

logger = logging.getLogger(__name__)


class NotificationService:
    """Manages price-drop alerts and prevents duplicate notifications."""

    @staticmethod
    def create_alert(db: Session, product_id: int, target_price: float) -> PriceAlert:
        """Create a new target price alert for a product."""
        product = db.query(Product).filter(Product.id == product_id).first()
        if not product:
            raise ValueError(f"Product {product_id} not found")

        alert = PriceAlert(
            product_id=product_id,
            target_price=target_price,
            is_active=True,
            status="active",
        )
        db.add(alert)
        db.commit()
        db.refresh(alert)
        return alert

    @staticmethod
    def evaluate_alerts(db: Session, product_id: int, current_price: float) -> list[dict[str, Any]]:
        """Trigger active alerts where current_price <= target_price, preventing duplicates."""
        active_alerts = (
            db.query(PriceAlert)
            .filter(
                PriceAlert.product_id == product_id,
                PriceAlert.is_active.is_(True),
                PriceAlert.status == "active",
                PriceAlert.target_price >= current_price,
            )
            .all()
        )
        triggered: list[dict[str, Any]] = []
        for alert in active_alerts:
            alert.is_active = False
            alert.status = "triggered"
            alert.triggered_at = utc_now()
            alert.triggered_price = current_price
            logger.info(
                "Price alert #%d triggered for product #%d at %.2f (target %.2f)",
                alert.id,
                product_id,
                current_price,
                alert.target_price,
            )
            triggered.append(
                {
                    "alert_id": alert.id,
                    "product_id": product_id,
                    "target_price": alert.target_price,
                    "triggered_price": current_price,
                }
            )
        if triggered:
            db.commit()
        return triggered

    @staticmethod
    def list_alerts(db: Session, product_id: int | None = None) -> list[dict[str, Any]]:
        """List all price alerts, optionally filtered by product_id."""
        query = db.query(PriceAlert)
        if product_id is not None:
            query = query.filter(PriceAlert.product_id == product_id)
        alerts = query.order_by(PriceAlert.created_at.desc()).all()
        return [
            {
                "id": a.id,
                "product_id": a.product_id,
                "target_price": a.target_price,
                "is_active": a.is_active,
                "status": a.status,
                "triggered_price": a.triggered_price,
                "triggered_at": a.triggered_at.isoformat() if a.triggered_at else None,
                "created_at": a.created_at.isoformat(),
            }
            for a in alerts
        ]

    @staticmethod
    def evaluate_significant_drop(
        previous_price: float, current_price: float, threshold_pct: float = 10.0
    ) -> float | None:
        """Return percentage drop if significant, else None."""
        if previous_price <= 0 or current_price <= 0 or current_price >= previous_price:
            return None
        drop_pct = ((previous_price - current_price) / previous_price) * 100.0
        return round(drop_pct, 2) if drop_pct >= threshold_pct else None

    @staticmethod
    def send_and_record(
        db: Session,
        recipient_email: str,
        notification_type: str,
        subject: str,
        text_body: str,
        html_body: str | None = None,
        product_id: int | None = None,
        alert_id: int | None = None,
    ) -> NotificationHistory:
        """Send an email and record the result in notification_history with idempotency."""
        if alert_id is not None:
            already_sent = (
                db.query(NotificationHistory)
                .filter(
                    NotificationHistory.alert_id == alert_id,
                    NotificationHistory.status == "SENT",
                )
                .first()
            )
            if already_sent:
                return already_sent

        record = NotificationHistory(
            alert_id=alert_id,
            product_id=product_id,
            recipient_email=recipient_email,
            notification_type=notification_type,
            subject=subject,
            status="PENDING",
        )
        db.add(record)
        db.commit()
        db.refresh(record)

        result = EmailService.send_email(recipient_email, subject, text_body, html_body)
        if result["success"]:
            record.status = "SENT"
            record.sent_at = utc_now()
            record.error_message = None
        else:
            record.status = "FAILED"
            record.error_message = result["error"]
        db.commit()
        db.refresh(record)
        return record

    @staticmethod
    def retry_notification(db: Session, notification_id: int) -> NotificationHistory:
        """Retry a FAILED notification."""
        record = (
            db.query(NotificationHistory)
            .filter(NotificationHistory.id == notification_id)
            .first()
        )
        if not record:
            raise LookupError(f"Notification {notification_id} not found")
        if record.status == "SENT":
            return record

        result = EmailService.send_email(
            record.recipient_email,
            record.subject,
            f"Retry notification: {record.subject}",
        )
        if result["success"]:
            record.status = "SENT"
            record.sent_at = utc_now()
            record.error_message = None
        else:
            record.status = "FAILED"
            record.error_message = result["error"]
        db.commit()
        db.refresh(record)
        return record

    @staticmethod
    def list_notifications(
        db: Session,
        product_id: int | None = None,
        status_filter: str | None = None,
        notification_type: str | None = None,
    ) -> list[dict[str, Any]]:
        """List notification history records with optional filters."""
        q = db.query(NotificationHistory)
        if product_id is not None:
            q = q.filter(NotificationHistory.product_id == product_id)
        if status_filter:
            q = q.filter(NotificationHistory.status == status_filter.upper())
        if notification_type:
            q = q.filter(NotificationHistory.notification_type == notification_type)
        rows = q.order_by(NotificationHistory.created_at.desc()).limit(100).all()
        return [
            {
                "id": r.id,
                "alert_id": r.alert_id,
                "product_id": r.product_id,
                "recipient_email": r.recipient_email,
                "notification_type": r.notification_type,
                "subject": r.subject,
                "status": r.status,
                "error_message": r.error_message,
                "created_at": r.created_at.isoformat(),
                "sent_at": r.sent_at.isoformat() if r.sent_at else None,
            }
            for r in rows
        ]

    @staticmethod
    def get_notification_stats(db: Session) -> dict[str, int]:
        """Return total, sent, failed, and pending notification counts."""
        total = db.query(NotificationHistory).count()
        sent = db.query(NotificationHistory).filter(NotificationHistory.status == "SENT").count()
        failed = db.query(NotificationHistory).filter(NotificationHistory.status == "FAILED").count()
        pending = db.query(NotificationHistory).filter(NotificationHistory.status == "PENDING").count()
        return {"total": total, "sent": sent, "failed": failed, "pending": pending}
