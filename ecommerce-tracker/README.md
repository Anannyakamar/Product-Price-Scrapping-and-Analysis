# E-Commerce Price Comparison and Tracking System (`ecommerce-tracker`)

A full-stack **E-Commerce Price Comparison and Tracking System** built with **FastAPI**, **SQLAlchemy**, and **React + Vite**. It supports multi-platform product scraping, product matching, side-by-side price comparison, and historical price tracking across **Amazon**, **Flipkart**, **Nykaa**, **Myntra**, **Meesho**, and **Ajio**.

---

## Project Structure

```text
ecommerce-tracker/
├── backend/
│   ├── main.py
│   ├── requirements.txt
│   ├── database/
│   │   ├── __init__.py
│   │   ├── connection.py
│   │   └── models.py
│   ├── platforms/
│   │   ├── __init__.py
│   │   ├── base.py
│   │   ├── amazon.py
│   │   ├── flipkart.py
│   │   ├── nykaa.py
│   │   ├── myntra.py
│   │   ├── meesho.py
│   │   └── ajio.py
│   ├── services/
│   │   ├── __init__.py
│   │   ├── scraper_service.py
│   │   ├── product_matcher.py
│   │   ├── price_comparison.py
│   │   └── price_history.py
│   └── routes/
│       ├── __init__.py
│       ├── products.py
│       └── comparison.py
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   ├── src/
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── index.css
│   ├── components/
│   │   ├── Navbar.jsx
│   │   ├── ProductCard.jsx
│   │   └── PriceTable.jsx
│   ├── pages/
│   │   ├── Home.jsx
│   │   ├── ProductSearch.jsx
│   │   ├── ProductComparison.jsx
│   │   └── PriceHistory.jsx
│   └── services/
│       └── api.js
├── .env.example
├── .gitignore
└── README.md
```

---

## Installation & Setup

### 1. Environment Variables

Copy `.env.example` to `.env` in `ecommerce-tracker/` (or `backend/`):

```bash
cp .env.example .env
```

### 2. Backend Setup (FastAPI)

```bash
cd ecommerce-tracker/backend
python -m venv .venv

# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

Run the backend server:

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

- API Docs (Swagger UI): http://localhost:8000/docs
- Health Check: http://localhost:8000/health

### 3. Frontend Setup (React + Vite)

```bash
cd ecommerce-tracker/frontend
npm install
npm run dev
```

The frontend will be available at http://localhost:5173.

---

## Key Features

- **Multi-Platform Scraper Architecture**: Common `BaseScraper` abstract class with dedicated modules for Amazon, Flipkart, Nykaa, Myntra, Meesho, and Ajio.
- **Product Matching**: Normalizes titles and computes similarity scores to group identical products across platforms.
- **Price Comparison**: Ranks offers by lowest price, calculates savings, and highlights the best deal.
- **Price History Tracking**: Stores timestamped price snapshots in SQLAlchemy for trend analysis.
- **Modern React UI**: Responsive dashboard with Home, Product Search, Product Comparison, and Price History pages.
