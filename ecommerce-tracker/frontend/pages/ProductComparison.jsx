import { useState } from "react";
import { GitCompare } from "lucide-react";
import PriceTable from "../components/PriceTable";
import { EmptyState, ErrorState } from "../components/StatusBanner";
import { compareProductPrices } from "../services/api";

export default function ProductComparison() {
  const [productId, setProductId] = useState("1");
  const [comparison, setComparison] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleCompare(e) {
    e.preventDefault();
    if (!productId || Number(productId) < 1) {
      setError("Please enter a valid Product ID.");
      return;
    }
    setLoading(true);
    setError("");
    try {
      const data = await compareProductPrices(productId);
      setComparison(data);
    } catch (err) {
      setError(err.message);
      setComparison(null);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "1.25rem" }}>
      <div className="card">
        <h2 style={{ fontSize: "1.1rem", fontWeight: 700, marginBottom: "0.75rem" }}>
          Compare Product Prices Across Platforms
        </h2>
        <form onSubmit={handleCompare} style={{ display: "flex", gap: "0.65rem", flexWrap: "wrap" }}>
          <input
            className="input"
            style={{ flex: 1, minWidth: "200px" }}
            type="number"
            min="1"
            value={productId}
            onChange={(e) => setProductId(e.target.value)}
            placeholder="Enter Product ID (e.g. 1)"
          />
          <button className="btn" type="submit" disabled={loading}>
            <GitCompare size={16} />
            {loading ? "Comparing..." : "Compare"}
          </button>
        </form>
      </div>

      {error && <ErrorState message={error} />}

      {comparison ? (
        <div className="card" style={{ display: "flex", flexDirection: "column", gap: "0.9rem" }}>
          <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "0.5rem" }}>
            <h3 style={{ fontSize: "1.15rem", fontWeight: 700 }}>
              {comparison.product?.name}
            </h3>
            {comparison.best_deal && (
              <span className="badge badge-success">
                Best Deal: {comparison.best_deal.platform} ({comparison.best_deal.currency}{" "}
                {comparison.best_deal.price}) • Max Savings: {comparison.best_deal.currency}{" "}
                {comparison.max_savings}
              </span>
            )}
          </div>
          <PriceTable
            offers={comparison.offers}
            bestPrice={comparison.best_deal?.price ?? null}
          />
        </div>
      ) : (
        !error && (
          <EmptyState
            title="Select a product to compare"
            description="Enter a tracked Product ID above to compare prices across Amazon, Flipkart, Nykaa, Myntra, Meesho, and Ajio."
          />
        )
      )}
    </div>
  );
}
