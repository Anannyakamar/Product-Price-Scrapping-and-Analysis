"""Local live web scraping verification script for all 6 platforms.

Run against a locally running FastAPI server:
    cd ecommerce-tracker\\backend
    .\\.venv\\Scripts\\python.exe verify_live_scraping.py
"""

import sys
import httpx

BASE_URL = "http://127.0.0.1:8000"
PLATFORMS = ["amazon", "flipkart", "myntra", "nykaa", "meesho", "ajio"]
TEST_QUERY = "running shoes"


def main() -> int:
    print(f"Running live scraping verification against {BASE_URL} (query='{TEST_QUERY}')\n")
    with httpx.Client(base_url=BASE_URL, timeout=25.0) as client:
        for slug in PLATFORMS:
            try:
                r = client.get(
                    "/api/products/search",
                    params={"q": TEST_QUERY, "platforms": slug},
                )
                if r.status_code != 200:
                    print(f"[{slug.upper()}] FAILED - HTTP {r.status_code}")
                    continue

                data = r.json()
                results = data.get("results", [])
                product_ids = data.get("product_ids", [])

                if not results:
                    print(f"[{slug.upper()}] BLOCKED / EMPTY - HTTP 200, 0 results extracted")
                    continue

                first = results[0]
                has_title = bool(first.get("title"))
                has_price = isinstance(first.get("price"), (int, float)) and first["price"] > 0
                has_url = bool(first.get("product_url"))
                saved_db = len(product_ids) > 0

                status = (
                    "LIVE SCRAPING SUCCESS"
                    if (has_title and has_price and has_url and saved_db)
                    else "PARTIAL SUCCESS"
                )
                print(
                    f"[{slug.upper()}] {status} | HTTP {r.status_code} | "
                    f"results={len(results)} | title={has_title} | price={first.get('price')} | "
                    f"url={has_url} | saved_db={saved_db}"
                )
            except httpx.TimeoutException:
                print(f"[{slug.upper()}] FAILED - Request timed out")
            except Exception as exc:
                print(f"[{slug.upper()}] FAILED - {exc}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
