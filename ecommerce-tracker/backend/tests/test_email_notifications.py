"""Automated tests for EmailService, NotificationService, and /api/notifications/*."""

import smtplib
from unittest.mock import MagicMock, patch

from database.models import Product
from services.email_service import EmailService
from services.notification_service import NotificationService


def test_email_config_status_missing(client, monkeypatch):
    monkeypatch.delenv("SMTP_HOST", raising=False)
    monkeypatch.delenv("SMTP_PASSWORD", raising=False)
    res = client.get("/api/notifications/config-status")
    assert res.status_code == 200
    assert res.json()["configured"] is False


def test_send_test_email_invalid_and_mocked_success(client, monkeypatch):
    monkeypatch.setenv("SMTP_HOST", "smtp.example.com")
    monkeypatch.setenv("SMTP_PORT", "587")
    monkeypatch.setenv("SMTP_USERNAME", "user@example.com")
    monkeypatch.setenv("SMTP_PASSWORD", "supersecret")
    monkeypatch.setenv("SMTP_FROM_EMAIL", "user@example.com")

    assert client.post("/api/notifications/test", json={"recipient_email": "bad-email"}).status_code == 422

    mock_smtp = MagicMock()
    with patch("smtplib.SMTP", return_value=mock_smtp):
        res = client.post("/api/notifications/test", json={"recipient_email": "dest@example.com"})
    assert res.status_code == 200
    assert res.json()["status"] == "SENT"


def test_smtp_auth_failure_and_retry(client, test_db, monkeypatch):
    monkeypatch.setenv("SMTP_HOST", "smtp.example.com")
    monkeypatch.setenv("SMTP_USERNAME", "user@example.com")
    monkeypatch.setenv("SMTP_PASSWORD", "wrong")
    monkeypatch.setenv("SMTP_FROM_EMAIL", "user@example.com")

    with patch("smtplib.SMTP", side_effect=smtplib.SMTPAuthenticationError(535, b"Auth failed")):
        res = client.post("/api/notifications/test", json={"recipient_email": "dest@example.com"})
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "FAILED"
    assert "authentication" in data["error_message"].lower()

    # Retry with working SMTP
    with patch("smtplib.SMTP", return_value=MagicMock()):
        retry = client.post(f"/api/notifications/{data['id']}/retry")
    assert retry.status_code == 200
    assert retry.json()["status"] == "SENT"


def test_duplicate_notification_prevention_and_drop_calc(test_db, monkeypatch):
    monkeypatch.setenv("SMTP_HOST", "smtp.example.com")
    monkeypatch.setenv("SMTP_USERNAME", "user@example.com")
    monkeypatch.setenv("SMTP_PASSWORD", "secret")
    monkeypatch.setenv("SMTP_FROM_EMAIL", "user@example.com")

    assert NotificationService.evaluate_significant_drop(1000.0, 850.0, 10.0) == 15.0
    assert NotificationService.evaluate_significant_drop(0.0, 500.0, 10.0) is None

    db = test_db()
    p = Product(name="Phone", normalized_name="phone")
    db.add(p)
    db.commit()
    db.refresh(p)
    alert = NotificationService.create_alert(db, p.id, 1000.0)

    with patch("smtplib.SMTP", return_value=MagicMock()) as smtp_cls:
        r1 = NotificationService.send_and_record(
            db, "dest@example.com", "TARGET_PRICE", "Subj", "Body", product_id=p.id, alert_id=alert.id
        )
        r2 = NotificationService.send_and_record(
            db, "dest@example.com", "TARGET_PRICE", "Subj", "Body", product_id=p.id, alert_id=alert.id
        )
    assert r1.id == r2.id
    assert smtp_cls.call_count == 1
    db.close()
