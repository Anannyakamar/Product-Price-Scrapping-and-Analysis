"""Email notification history, test-email, retry, and config-status API routes."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from database.connection import get_db
from database.models import NotificationHistory
from services.email_service import EmailService
from services.notification_service import NotificationService

router = APIRouter(prefix="/notifications", tags=["Notifications"])


class TestEmailRequest(BaseModel):
    recipient_email: str


@router.get("/config-status")
def get_email_config_status() -> dict:
    """Return whether SMTP is configured without exposing credentials."""
    cfg = EmailService.get_config()
    return {
        "configured": EmailService.is_configured(),
        "host": cfg["host"] or None,
        "port": cfg["port"],
        "use_tls": cfg["use_tls"],
    }


@router.post("/test")
def send_test_email(payload: TestEmailRequest, db: Session = Depends(get_db)) -> dict:
    """Send a test email to verify SMTP configuration."""
    if not EmailService.validate_email(payload.recipient_email):
        raise HTTPException(status_code=422, detail="Invalid recipient email address")
    if not EmailService.is_configured():
        raise HTTPException(status_code=400, detail="SMTP is not configured on the server")

    record = NotificationService.send_and_record(
        db=db,
        recipient_email=payload.recipient_email,
        notification_type="TEST_EMAIL",
        subject="Ecommerce Tracker – Test Email",
        text_body="Your SMTP email notification configuration is working.",
    )
    return {
        "id": record.id,
        "status": record.status,
        "error_message": record.error_message,
    }


@router.get("/stats")
def get_notification_stats(db: Session = Depends(get_db)) -> dict:
    """Return notification delivery counts."""
    return NotificationService.get_notification_stats(db)


@router.get("/")
def list_notifications(
    product_id: Optional[int] = Query(None, ge=1),
    status_filter: Optional[str] = Query(None, alias="status"),
    notification_type: Optional[str] = Query(None),
    db: Session = Depends(get_db),
) -> dict:
    """List notification history records."""
    items = NotificationService.list_notifications(
        db,
        product_id=product_id,
        status_filter=status_filter,
        notification_type=notification_type,
    )
    return {"count": len(items), "items": items}


@router.get("/{notification_id}")
def get_notification(notification_id: int, db: Session = Depends(get_db)) -> dict:
    """Retrieve a single notification record."""
    r = (
        db.query(NotificationHistory)
        .filter(NotificationHistory.id == notification_id)
        .first()
    )
    if not r:
        raise HTTPException(status_code=404, detail="Notification not found")
    return {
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


@router.post("/{notification_id}/retry", status_code=status.HTTP_200_OK)
def retry_notification(notification_id: int, db: Session = Depends(get_db)) -> dict:
    """Retry a failed notification."""
    try:
        record = NotificationService.retry_notification(db, notification_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {
        "id": record.id,
        "status": record.status,
        "error_message": record.error_message,
    }
