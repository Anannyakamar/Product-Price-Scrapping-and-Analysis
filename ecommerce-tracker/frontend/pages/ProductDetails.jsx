import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import PriceChart from "../components/PriceChart";
import PriceTable from "../components/PriceTable";
import StatCard from "../components/StatCard";
import { ErrorState, LoadingState } from "../components/StatusBanner";
import { compareProductPrices, getPriceHistory, getProduct } from "../services/api";

export default function ProductDetails() {
  const { id } = useParams();
  const [product, setProduct] = useState(null);
  const [comparison, setComparison] = useState(null);
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      setError("");
      try {
        const [prodData, compData, histData] = await Promise.all([
          getProduct(id),
          compareProductPrices(id),
          getPriceHistory(id),
        ]);
        if (!active) return;
        setProduct(prodData);
        setComparison(compData);
        setHistory(histData?.history || []);
      } catch (err) {
        if (active) setError(err.message);
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, [id]);

  if (loading) return <LoadingState message="Loading product details..." />;
  if (error) return <ErrorState message={error} />;
  if (!product) return null;

  const prices = history.map((h) => Number(h.price));
  const lowest = prices.length ? Math.min(...prices) : comparison?.best_deal?.price ?? null;
  const highest = prices.length ? Math.max(...prices) : null;
  const avg = prices.length
    ? (prices.reduce((a, b) => a + b, 0) / prices.length).toFixed(2)
    : null;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "1.25rem" }}>
      <div>
        <Link to="/products" className="btn btn-secondary btn-sm">
          <ArrowLeft size={14} /> Back to My Products
        </Link>
      </div>

      <div className="card">
        <h2 style={{ fontSize: "1.35rem", fontWeight: 700, marginBottom: "0.35rem" }}>
          {product.name}
        </h2>
        <p style={{ color: "var(--text-muted)", fontSize: "0.9rem" }}>
          Brand: {product.brand || "—"} • Category: {product.category || "—"} • Added:{" "}
          {new Date(product.created_at).toLocaleString()}
        </p>
        {product.description && (
          <p style={{ marginTop: "0.75rem", fontSize: "0.92rem" }}>{product.description}</p>
        )}
      </div>

      <div className="grid-stats">
        <StatCard
          title="Current Best Price"
          value={comparison?.best_deal ? `INR ${comparison.best_deal.price}` : "—"}
          subtitle={comparison?.best_deal?.platform || "No active offer"}
          tone="success"
        />
        <StatCard
          title="Lowest Recorded"
          value={lowest !== null ? `INR ${lowest}` : "—"}
          tone="primary"
        />
        <StatCard
          title="Highest Recorded"
          value={highest !== null ? `INR ${highest}` : "—"}
          tone="danger"
        />
        <StatCard
          title="Average Price"
          value={avg !== null ? `INR ${avg}` : "—"}
          tone="warning"
        />
      </div>

      <div className="card">
        <h3 style={{ fontSize: "1.05rem", fontWeight: 700, marginBottom: "0.75rem" }}>
          Platform Offers
        </h3>
        <PriceTable
          offers={comparison?.offers || []}
          bestPrice={comparison?.best_deal?.price ?? null}
        />
      </div>

      <div className="card">
        <h3 style={{ fontSize: "1.05rem", fontWeight: 700, marginBottom: "0.75rem" }}>
          Price History Chart
        </h3>
        <PriceChart data={history} />
      </div>
    </div>
  );
}
