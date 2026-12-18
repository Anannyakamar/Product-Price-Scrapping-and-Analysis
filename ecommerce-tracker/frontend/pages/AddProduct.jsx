import { useState } from "react";
import { PlusCircle, Search } from "lucide-react";
import ProductCard from "../components/ProductCard";
import { EmptyState, ErrorState } from "../components/StatusBanner";
import { createProduct, searchProducts } from "../services/api";

const ALL_PLATFORMS = ["amazon", "flipkart", "nykaa", "myntra", "meesho", "ajio"];

export default function AddProduct() {
  const [query, setQuery] = useState("");
  const [selectedPlatforms, setSelectedPlatforms] = useState([]);
  const [results, setResults] = useState([]);
  const [productIds, setProductIds] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  // Manual product creation state
  const [name, setName] = useState("");
  const [brand, setBrand] = useState("");
  const [category, setCategory] = useState("");
  const [creating, setCreating] = useState(false);
  const [createMsg, setCreateMsg] = useState("");

  function togglePlatform(slug) {
    setSelectedPlatforms((prev) =>
      prev.includes(slug) ? prev.filter((p) => p !== slug) : [...prev, slug]
    );
  }

  async function handleSearch(e) {
    e.preventDefault();
    if (query.trim().length < 2) {
      setError("Please enter at least 2 characters to search.");
      return;
    }
    setLoading(true);
    setError("");
    try {
      const data = await searchProducts(
        query.trim(),
        selectedPlatforms.join(",")
      );
      setResults(data.results || []);
      setProductIds(data.product_ids || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleCreateManual(e) {
    e.preventDefault();
    if (name.trim().length < 2) {
      setError("Product name must be at least 2 characters.");
      return;
    }
    setCreating(true);
    setError("");
    setCreateMsg("");
    try {
      const created = await createProduct({
        name: name.trim(),
        brand: brand.trim() || null,
        category: category.trim() || null,
      });
      setCreateMsg(`Created product #${created.id}: ${created.name}`);
      setName("");
      setBrand("");
      setCategory("");
    } catch (err) {
      setError(err.message);
    } finally {
      setCreating(false);
    }
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "1.25rem" }}>
      <div className="card">
        <h2 style={{ fontSize: "1.1rem", fontWeight: 700, marginBottom: "0.35rem" }}>
          Add Product Manually
        </h2>
        <form onSubmit={handleCreateManual} style={{ display: "flex", gap: "0.65rem", flexWrap: "wrap", marginTop: "0.75rem" }}>
          <input
            className="input"
            style={{ flex: 2, minWidth: "200px" }}
            type="text"
            placeholder="Product name (required)"
            value={name}
            onChange={(e) => setName(e.target.value)}
            required
          />
          <input
            className="input"
            style={{ flex: 1, minWidth: "140px" }}
            type="text"
            placeholder="Brand (optional)"
            value={brand}
            onChange={(e) => setBrand(e.target.value)}
          />
          <input
            className="input"
            style={{ flex: 1, minWidth: "140px" }}
            type="text"
            placeholder="Category (optional)"
            value={category}
            onChange={(e) => setCategory(e.target.value)}
          />
          <button className="btn" type="submit" disabled={creating}>
            <PlusCircle size={16} />
            {creating ? "Saving..." : "Add Product"}
          </button>
        </form>
        {createMsg && (
          <div style={{ marginTop: "0.75rem", color: "var(--success)", fontWeight: 600, fontSize: "0.9rem" }}>
            {createMsg}
          </div>
        )}
      </div>

      <div className="card">
        <h2 style={{ fontSize: "1.1rem", fontWeight: 700, marginBottom: "0.35rem" }}>
          Search &amp; Track Across Platforms
        </h2>
        <p style={{ fontSize: "0.86rem", color: "var(--text-muted)", marginBottom: "1rem" }}>
          Search across supported platforms. Matched products are automatically saved to your database.
        </p>

        <form onSubmit={handleSearch} style={{ display: "flex", flexDirection: "column", gap: "0.9rem" }}>
          <div style={{ display: "flex", gap: "0.65rem", flexWrap: "wrap" }}>
            <input
              className="input"
              style={{ flex: 1, minWidth: "220px" }}
              type="text"
              placeholder="e.g., Sony WH-1000XM5, Nike running shoes..."
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
            <button className="btn" type="submit" disabled={loading}>
              <Search size={16} />
              {loading ? "Searching..." : "Search & Track"}
            </button>
          </div>

          <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
            {ALL_PLATFORMS.map((slug) => {
              const active = selectedPlatforms.includes(slug);
              return (
                <button
                  key={slug}
                  type="button"
                  onClick={() => togglePlatform(slug)}
                  className={`btn btn-sm ${active ? "" : "btn-secondary"}`}
                  style={{ textTransform: "capitalize" }}
                >
                  {slug}
                </button>
              );
            })}
          </div>
        </form>
      </div>

      {error && <ErrorState message={error} />}

      {productIds.length > 0 && (
        <div className="card" style={{ background: "var(--success-soft)", borderColor: "var(--success)" }}>
          <strong>Saved to database!</strong> Tracked Product ID(s):{" "}
          {productIds.map((id) => `#${id}`).join(", ")}
        </div>
      )}

      {results.length > 0 ? (
        <div className="grid-cards">
          {results.map((item, idx) => (
            <ProductCard key={`${item.platform_slug}-${idx}`} item={item} />
          ))}
        </div>
      ) : (
        !loading && (
          <EmptyState
            title="Start a product search"
            description="Enter a product name above to fetch listings across Amazon, Flipkart, Nykaa, Myntra, Meesho, and Ajio."
          />
        )
      )}
    </div>
  );
}
