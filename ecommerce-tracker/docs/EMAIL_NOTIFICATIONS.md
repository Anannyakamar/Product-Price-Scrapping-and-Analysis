# Email Notification System Documentation

## Configuration
Set the following environment variables in `.env` (never commit real passwords):
- `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD` (use a Gmail App Password for Gmail SMTP)
- `SMTP_FROM_EMAIL`, `SMTP_FROM_NAME`, `SMTP_USE_TLS`, `PRICE_DROP_THRESHOLD_PCT`

## API Endpoints
- `GET /api/notifications/config-status`
- `POST /api/notifications/test`
- `GET /api/notifications/`
- `GET /api/notifications/stats`
- `GET /api/notifications/{notification_id}`
- `POST /api/notifications/{notification_id}/retry`
