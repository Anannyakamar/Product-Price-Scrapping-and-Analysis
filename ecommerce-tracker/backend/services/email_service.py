"""Secure SMTP email service with HTML escaping and structured error handling."""

from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import html
import logging
import os
import re
import smtplib
from typing import Any

logger = logging.getLogger(__name__)

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class EmailService:
    """Sends plain-text and HTML emails using environment-configured SMTP."""

    @staticmethod
    def get_config() -> dict[str, Any]:
        """Load SMTP configuration from environment variables."""
        return {
            "host": os.getenv("SMTP_HOST", "").strip(),
            "port": int(os.getenv("SMTP_PORT", "587")),
            "username": os.getenv("SMTP_USERNAME", "").strip(),
            "password": os.getenv("SMTP_PASSWORD", "").strip(),
            "from_email": os.getenv("SMTP_FROM_EMAIL", "").strip(),
            "from_name": os.getenv("SMTP_FROM_NAME", "Ecommerce Price Tracker").strip(),
            "use_tls": os.getenv("SMTP_USE_TLS", "true").lower() == "true",
            "timeout": float(os.getenv("SMTP_TIMEOUT", "10")),
        }

    @classmethod
    def is_configured(cls) -> bool:
        """Return True if required SMTP settings are present and non-placeholder."""
        cfg = cls.get_config()
        if not (cfg["host"] and cfg["username"] and cfg["password"] and cfg["from_email"]):
            return False
        if cfg["password"] in {"your-app-password", "changeme"}:
            return False
        return True

    @staticmethod
    def validate_email(email: str) -> bool:
        """Validate recipient email format."""
        return bool(email and EMAIL_REGEX.match(email.strip()))

    @classmethod
    def send_email(
        cls,
        recipient: str,
        subject: str,
        text_body: str,
        html_body: str | None = None,
    ) -> dict[str, Any]:
        """Send an email via SMTP and return a structured result without exposing secrets."""
        if not cls.validate_email(recipient):
            return {"success": False, "error": f"Invalid recipient email: {recipient}"}

        if not cls.is_configured():
            return {"success": False, "error": "SMTP is not configured"}

        cfg = cls.get_config()
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = f"{cfg['from_name']} <{cfg['from_email']}>"
        msg["To"] = recipient.strip()
        msg.attach(MIMEText(text_body, "plain", "utf-8"))
        if html_body:
            msg.attach(MIMEText(html_body, "html", "utf-8"))

        try:
            with smtplib.SMTP(cfg["host"], cfg["port"], timeout=cfg["timeout"]) as server:
                if cfg["use_tls"]:
                    server.starttls()
                server.login(cfg["username"], cfg["password"])
                server.sendmail(cfg["from_email"], [recipient.strip()], msg.as_string())
            logger.info("Email accepted by SMTP server for %s", recipient.strip())
            return {"success": True, "error": None}
        except smtplib.SMTPAuthenticationError:
            logger.error("SMTP authentication failed for host %s", cfg["host"])
            return {"success": False, "error": "SMTP authentication failed"}
        except TimeoutError:
            logger.error("SMTP connection timed out for host %s", cfg["host"])
            return {"success": False, "error": "SMTP connection timed out"}
        except smtplib.SMTPException as exc:
            logger.error("SMTP error sending to %s: %s", recipient.strip(), exc)
            return {"success": False, "error": f"SMTP error: {exc}"}
        except OSError as exc:
            logger.error("Network error connecting to SMTP %s: %s", cfg["host"], exc)
            return {"success": False, "error": f"Network error: {exc}"}

    @staticmethod
    def render_target_price_html(
        product_name: str,
        platform: str,
        current_price: float,
        target_price: float,
        product_url: str,
    ) -> str:
        """Render safe, HTML-escaped target price alert email."""
        return (
            "<html><body style='font-family:sans-serif;color:#0f172a;'>"
            "<h2>Target Price Reached!</h2>"
            f"<p><strong>{html.escape(product_name)}</strong> on "
            f"<strong>{html.escape(platform)}</strong> is now "
            f"<strong>INR {current_price:.2f}</strong> (Target: INR {target_price:.2f}).</p>"
            f"<p><a href='{html.escape(product_url)}'>View Product</a></p>"
            "</body></html>"
        )
