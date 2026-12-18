# Docker & CI/CD Guide – Ecommerce Tracker

## Local Docker Compose
```powershell
cd D:\GitHub\Product-Price-Scrapping-and-Analysis\ecommerce-tracker
docker compose up --build -d
```
- Frontend: `http://localhost:3000`
- Backend API: `http://localhost:8000/api/health`
- Persistent SQLite volume: `sqlite_data` mounted at `/app/data`
- Shutdown: `docker compose down` (preserves `sqlite_data` volume)

## GitHub Actions CI
`.github/workflows/ci.yml` runs on push/PR to `main`/`master`:
- `backend-tests`: installs `requirements.txt` and runs `pytest -v`
- `frontend-tests`: runs `npm ci`, `npm test`, `npm run build`, and `npm audit --audit-level=high`
