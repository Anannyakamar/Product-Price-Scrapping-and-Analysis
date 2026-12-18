import { Link } from "react-router-dom";

const PLATFORMS = ["Amazon", "Flipkart", "Nykaa", "Myntra", "Meesho", "Ajio"];

export default function Home() {
  return (
    <div style={{ display: "grid", gap: "1.5rem" }}>
      <section className="card">
        <h1 style={{ fontSize: "1.75rem", marginBottom: "0.75rem" }}>
          E-Commerce Price Comparison & Tracking System
        </h1>
        <p style={{ color: "#475569", marginBottom: "1.25rem", lineHeight: 1.6 }}>
          Search products across India&apos;s top e-commerce platforms, compare live prices side by
          side, and monitor historical price trends.
        </p>
        <div style={{ display: "flex", gap: "0.75rem", flexWrap: "wrap" }}>
          <Link to="/search" className="btn" style={{ textDecoration: "none" }}>
            Search Products
          </Link>
          <Link
            to="/compare"
            className="btn"
            style={{ background: "#0f172a", textDecoration: "none" }}
          >
            Compare Prices
          </Link>
        </div>
      </section>

      <section className="card">
        <h2 style={{ fontSize: "1.15rem", marginBottom: "0.75rem" }}>Supported Platforms</h2>
        <div className="grid">
          {PLATFORMS.map((name) => (
            <div key={name} className="card" style={{ background: "#f8fafc" }}>
              <strong>{name}</strong>
              <p style={{ fontSize: "0.85rem", color: "#64748b", marginTop: "0.25rem" }}>
                Live search &amp; price tracking enabled
              </p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
