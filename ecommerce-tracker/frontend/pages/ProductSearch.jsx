import { useState } from "react";
import ProductCard from "../components/ProductCard";
import { searchProducts } from "../services/api";

export default function ProductSearch() {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleSearch(e) {
    e.preventDefault();
    if (!query.trim()) return;
    setLoading(true);
    setError("");
    try {
      const data = await searchProducts(query.trim());
      setResults(data.results || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div style={{ display: "grid", gap: "1.25rem" }}>
      <div className="card">
        <h1 style={{ fontSize: "1.4rem", marginBottom: "1rem" }}>Search Products</h1>
        <form onSubmit={handleSearch} style={{ display: "flex", gap: "0.75rem" }}>
          <input
            className="input"
            type="text"
            placeholder="Search e.g. wireless headphones, running shoes..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
          <button className="btn" type="submit" disabled={loading}>
            {loading ? "Searching..." : "Search"}
          </button>
        </form>
        {error && <p style={{ color: "#dc2626", marginTop: "0.75rem" }}>{error}</p>}
      </div>

      <div className="grid">
        {results.map((item, idx) => (
          <ProductCard key={`${item.platform_slug}-${idx}`} item={item} />
        ))}
      </div>
    </div>
  );
}
