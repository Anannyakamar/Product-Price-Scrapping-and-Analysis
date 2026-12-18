import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  GitCompare,
  Package,
  PlusCircle,
  Store,
  TrendingDown,
  TrendingUp,
} from "lucide-react";
import PriceChart from "../components/PriceChart";
import StatCard from "../components/StatCard";
import { EmptyState, ErrorState, LoadingState } from "../components/StatusBanner";
import { compareProductPrices, getPriceHistory, listProducts } from "../services/api";

const SUPPORTED_PLATFORMS_COUNT = 6;

export default function Dashboard() {
  const [products, setProducts] = useState([]);
  const [firstComparison, setFirstComparison] = useState(null);
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function loadDashboard() {
    setLoading(true);
    setError("");
    try {
      const data = await listProducts(0, 50);
      const items = data?.items || [];
      setProducts(items);

      if (items.length > 0) {
        const [comp, hist] = await Promise.allSettled([
          compareProductPrices(items[0].id),
          getPriceHistory(items[0].id),
        ]);
        if (comp.status === "fulfilled") setFirstComparison(comp.value);
        if (hist.status === "fulfilled") setHistory(hist.value?.history || []);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadDashboard();
  }, []);

  if (loading) return <LoadingState message="Loading dashboard metrics..." />;

  const lowestOffer = firstComparison?.best_deal;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "1.25rem" }}>
      {error && <ErrorState message={error} onRetry={loadDashboard} />}

      {/* KPI Cards */}
      <div className="grid-stats">
        <StatCard
          title="Total Tracked Products"
          value={products.length}
          subtitle={products.length === 0 ? "No products tracked yet" : "Stored in database"}
          icon={Package}
          tone="primary"
        />
        <StatCard
          title="Supported Platforms"
          value={SUPPORTED_PLATFORMS_COUNT}
          subtitle="Amazon, Flipkart, Nykaa, Myntra, Meesho, Ajio"
          icon={Store}
          tone="primary"
        />
        <StatCard
          title="Price Drops"
          value="—"
          subtitle="Requires scheduled tracking (Phase 5)"
          icon={TrendingDown}
          tone="success"
        />
        <StatCard
          title="Price Increases"
          value="—"
          subtitle="Requires scheduled tracking (Phase 5)"
          icon={TrendingUp}
          tone="danger"
        />
      </div>

      {/* Quick Actions */}
      <div className="card" style={{ display: "flex", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: "0.75rem" }}>
        <div>
          <h2 style={{ fontSize: "1rem", fontWeight: 700 }}>Quick Actions</h2>
          <p style={{ fontSize: "0.85rem", color: "var(--text-muted)" }}>
            Search across platforms or compare existing tracked products.
          </p>
        </div>
        <div style={{ display: "flex", gap: "0.65rem", flexWrap: "wrap" }}>
          <Link to="/add-product" className="btn">
            <PlusCircle size={16} /> Search &amp; Track Product
          </Link>
          <Link to="/compare" className="btn btn-secondary">
            <GitCompare size={16} /> Compare Prices
          </Link>
        </div>
      </div>

      {/* Comparison Summary & Price History Chart */}
      <div className="grid-2">
        <div className="card">
          <h2 style={{ fontSize: "1.05rem", fontWeight: 700, marginBottom: "0.75rem" }}>
            Lowest Available Price Summary
          </h2>
          {lowestOffer ? (
            <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
              <div style={{ fontWeight: 600 }}>{firstComparison.product?.name}</div>
              <div style={{ fontSize: "1.4rem", fontWeight: 700, color: "var(--success)" }}>
                {lowestOffer.currency} {lowestOffer.price}
              </div>
              <div style={{ fontSize: "0.85rem", color: "var(--text-muted)" }}>
                Best deal on <strong>{lowestOffer.platform}</strong> (Max savings:{" "}
                {lowestOffer.currency} {firstComparison.max_savings})
              </div>
              <Link to={`/products/${firstComparison.product?.id}`} className="btn btn-secondary btn-sm" style={{ alignSelf: "flex-start", marginTop: "0.35rem" }}>
                View Product Details
              </Link>
            </div>
          ) : (
            <EmptyState
              title="No comparison data yet"
              description="Use Search & Track Product to save a product and compare its prices."
            />
          )}
        </div>

        <div className="card">
          <h2 style={{ fontSize: "1.05rem", fontWeight: 700, marginBottom: "0.75rem" }}>
            Price History Trend
          </h2>
          <PriceChart data={history} height={200} />
        </div>
      </div>

      {/* Recent Tracked Products */}
      <div className="card">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.75rem" }}>
          <h2 style={{ fontSize: "1.05rem", fontWeight: 700 }}>Recent Tracked Products</h2>
          <Link to="/products" style={{ fontSize: "0.86rem", color: "var(--primary)", textDecoration: "none", fontWeight: 600 }}>
            View All
          </Link>
        </div>
        {products.length === 0 ? (
          <EmptyState
            title="No tracked products"
            description="Your tracked products will appear here once you search and save them."
          />
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Product Name</th>
                  <th>Brand</th>
                  <th>Created</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {products.slice(0, 5).map((p) => (
                  <tr key={p.id}>
                    <td>#{p.id}</td>
                    <td style={{ fontWeight: 600 }}>{p.name}</td>
                    <td>{p.brand || "—"}</td>
                    <td>{new Date(p.created_at).toLocaleDateString()}</td>
                    <td>
                      <Link to={`/products/${p.id}`} className="btn btn-secondary btn-sm">
                        Details
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
