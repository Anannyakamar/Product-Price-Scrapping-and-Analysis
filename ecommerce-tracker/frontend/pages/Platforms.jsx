import { useEffect, useState } from "react";
import { CheckCircle2, Store, XCircle } from "lucide-react";
import { checkHealth } from "../services/api";

const PLATFORMS = [
  { name: "Amazon", slug: "amazon", url: "https://www.amazon.in", color: "#f59e0b" },
  { name: "Flipkart", slug: "flipkart", url: "https://www.flipkart.com", color: "#2563eb" },
  { name: "Myntra", slug: "myntra", url: "https://www.myntra.com", color: "#ec4899" },
  { name: "Nykaa", slug: "nykaa", url: "https://www.nykaa.com", color: "#db2777" },
  { name: "Meesho", slug: "meesho", url: "https://www.meesho.com", color: "#9333ea" },
  { name: "Ajio", slug: "ajio", url: "https://www.ajio.com", color: "#0f172a" },
];

export default function Platforms() {
  const [backendOnline, setBackendOnline] = useState(null);

  useEffect(() => {
    checkHealth()
      .then(() => setBackendOnline(true))
      .catch(() => setBackendOnline(false));
  }, []);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "1.25rem" }}>
      <div className="card">
        <h2 style={{ fontSize: "1.1rem", fontWeight: 700, marginBottom: "0.35rem" }}>
          Supported E-Commerce Platforms
        </h2>
        <p style={{ fontSize: "0.86rem", color: "var(--text-muted)" }}>
          Platform scraper modules configured in the backend. Live scraping status depends on backend connectivity.
        </p>
      </div>

      <div className="grid-cards">
        {PLATFORMS.map((p) => (
          <div key={p.slug} className="card" style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
              <div style={{ display: "flex", alignItems: "center", gap: "0.6rem" }}>
                <div
                  style={{
                    width: "36px",
                    height: "36px",
                    borderRadius: "8px",
                    background: p.color,
                    color: "#fff",
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                    fontWeight: 700,
                  }}
                >
                  <Store size={18} />
                </div>
                <div>
                  <div style={{ fontWeight: 700 }}>{p.name}</div>
                  <div style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>{p.url}</div>
                </div>
              </div>
              {backendOnline === true ? (
                <span className="badge badge-success">
                  <CheckCircle2 size={12} /> Registered
                </span>
              ) : backendOnline === false ? (
                <span className="badge badge-danger">
                  <XCircle size={12} /> API Offline
                </span>
              ) : (
                <span className="badge badge-neutral">Checking...</span>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
