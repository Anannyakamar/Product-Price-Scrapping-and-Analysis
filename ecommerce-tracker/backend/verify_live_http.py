"""Live HTTP verification script for the Ecommerce Tracker FastAPI backend.

Run against a live local server:
    cd ecommerce-tracker\\backend
    .\\.venv\\Scripts\\python.exe verify_live_http.py
"""

import sys
import uuid
import httpx

BASE_URL = "http://127.0.0.1:8000"


def check(name: str, passed: bool, detail: str = "") -> bool:
    status = "PASS" if passed else "FAIL"
    print(f"[{status}] {name}" + (f" - {detail}" if detail else ""))
    return passed


def main() -> int:
    all_ok = True
    created_id = None
    unique_name = f"LiveVerify Product {uuid.uuid4().hex[:8]}"

    with httpx.Client(base_url=BASE_URL, timeout=10.0) as client:
        # 1. Health & Docs
        for path in ("/health", "/api/health"):
            r = client.get(path)
            ok = r.status_code == 200 and r.json().get("status") == "healthy"
            all_ok &= check(f"GET {path}", ok, f"HTTP {r.status_code}")

        for doc_path in ("/docs", "/redoc", "/openapi.json"):
            r = client.get(doc_path)
            all_ok &= check(f"GET {doc_path}", r.status_code == 200, f"HTTP {r.status_code}")

        # 2. Validation & 404
        r = client.post("/api/products/", json={"name": "A"})
        all_ok &= check("POST /api/products/ (422 validation)", r.status_code == 422, f"HTTP {r.status_code}")

        r = client.get("/api/products/999999")
        all_ok &= check("GET /api/products/999999 (404)", r.status_code == 404, f"HTTP {r.status_code}")

        # 3. Create
        r = client.post("/api/products/", json={"name": unique_name, "brand": "TestBrand", "category": "TestCat"})
        ok = r.status_code == 201 and r.json().get("name") == unique_name
        all_ok &= check("POST /api/products/ (create)", ok, f"HTTP {r.status_code}")
        if ok:
            created_id = r.json()["id"]

        if created_id:
            # 4. Read, Update, Read
            r = client.get("/api/products/?limit=10")
            all_ok &= check("GET /api/products/", r.status_code == 200, f"HTTP {r.status_code}")

            r = client.get(f"/api/products/{created_id}")
            all_ok &= check(f"GET /api/products/{created_id}", r.status_code == 200, f"HTTP {r.status_code}")

            r = client.put(f"/api/products/{created_id}", json={"brand": "UpdatedBrand"})
            all_ok &= check(
                f"PUT /api/products/{created_id}",
                r.status_code == 200 and r.json().get("brand") == "UpdatedBrand",
                f"HTTP {r.status_code}",
            )

            # 5. History, Stats, Comparison, Alerts
            for path in (
                f"/api/products/{created_id}/history",
                f"/api/products/{created_id}/price-stats",
                f"/api/comparison/{created_id}",
                f"/api/comparison/{created_id}/history",
            ):
                r = client.get(path)
                all_ok &= check(f"GET {path}", r.status_code == 200, f"HTTP {r.status_code}")

            r = client.post("/api/alerts/", json={"product_id": created_id, "target_price": 999.0})
            all_ok &= check("POST /api/alerts/", r.status_code == 201, f"HTTP {r.status_code}")

            r = client.get(f"/api/alerts/?product_id={created_id}")
            all_ok &= check("GET /api/alerts/", r.status_code == 200, f"HTTP {r.status_code}")

            # 6. Delete & Verify 404
            r = client.delete(f"/api/products/{created_id}")
            all_ok &= check(f"DELETE /api/products/{created_id}", r.status_code == 200, f"HTTP {r.status_code}")

            r = client.get(f"/api/products/{created_id}")
            all_ok &= check(f"GET /api/products/{created_id} after delete (404)", r.status_code == 404, f"HTTP {r.status_code}")

        # 7. Analytics
        for path in ("/api/analytics/dashboard", "/api/analytics/platforms"):
            r = client.get(path)
            all_ok &= check(f"GET {path}", r.status_code == 200, f"HTTP {r.status_code}")

    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
