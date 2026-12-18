import { useMemo, useState } from "react";
import { History } from "lucide-react";
import PriceChart from "../components/PriceChart";
import StatCard from "../components/StatCard";
import { EmptyState, ErrorState } from "../components/StatusBanner";
import { getPriceHistory } from "../services/api";

export default function PriceHistory() {
  const [productId, setProductId] = useState("1");
  const [range, setRange] = useState("all");
  const [history, setHistory] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleFetch(e) {
    e.preventDefault();
    if (!productId || Number(productId) < 1) {
      setError("Please enter a valid Product ID.");
      return;
    }
    setLoading(true);
    setError("");
    try {
      const data = await getPriceHistory(productId);
      setHistory(data.history || []);
    } catch (err) {
      setError(err.message);
      setHistory([]);
    } finally {
      setLoading(false);
    }
  }

  const filteredHistory = useMemo(() => {
    if (range === "all") return history;
    const now = Date.now();
    const days = range === "daily" ? 1 : range === "weekly" ? 7 : 30;
    const cutoff = now - days * 24 * 60 * 60 * 1000;
    return history.filter((item) => new Date(item.recorded_at).getTime() >= cutoff);
  }, [history, range]);

  const prices = filteredHistory.map((h) => Number(h.price));
  const lowest = prices.length ? Math.min(...prices) : null;
  const highest = prices.length ? Math.max(...prices) : null;
  const avg = prices.length
    ? (prices.reduce((a, b) => a + b, 0) / prices.length).toFixed(2)
    : null;
  const changePct =
    prices.length >= 2 && prices[0] > 0
      ? (((prices[prices.length - 1] - prices[0]) / prices[0]) * 100).toFixed(1)
      : null;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "1.25rem" }}>
      <div className="card">
        <h2 style={{ fontSize: "1.1rem", fontWeight: 700, marginBottom: "0.75rem" }}>
          Price History &amp; Trend Analysis
        </h2>
        <form onSubmit={handleFetch} style={{ display: "flex", gap: "0.65rem", flexWrap: "wrap" }}>
          <input
            className="input"
            style={{ flex: 1, minWidth: "200px" }}
            type="number"
            min="1"
            value={productId}
            onChange={(e) => setProductId(e.target.value)}
            placeholder="Enter Product ID"
          />
          <select
            className="select"
            style={{ width: "auto" }}
            value={range}
            onChange={(e) => setRange(e.target.value)}
            aria-label="Time range filter"
          >
            <option value="all">All Time</option>
            <option value="daily">Last 24 Hours</option>
            <option value="weekly">Last 7 Days</option>
            <option value="monthly">Last 30 Days</option>
          </select>
          <button className="btn" type="submit" disabled={loading}>
            <History size={16} />
            {loading ? "Loading..." : "Load History"}
          </button>
        </form>
      </div>

      {error && <ErrorState message={error} />}

      {filteredHistory.length > 0 ? (
        <>
          <div className="grid-stats">
            <StatCard title="Lowest Price" value={`INR ${lowest}`} tone="success" />
            <StatCard title="Highest Price" value={`INR ${highest}`} tone="danger" />
            <StatCard title="Average Price" value={`INR ${avg}`} tone="primary" />
            <StatCard
              title="Price Change"
              value={changePct !== null ? `${changePct}%` : "—"}
              tone={changePct !== null && Number(changePct) <= 0 ? "success" : "warning"}
            />
          </div>

          <div className="card">
            <h3 style={{ fontSize: "1.05rem", fontWeight: 700, marginBottom: "0.75rem" }}>
              Historical Price Chart
            </h3>
            <PriceChart data={filteredHistory} />
          </div>

          <div className="card">
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Platform</th>
                    <th>Price</th>
                    <th>Recorded At</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredHistory.map((entry) => (
                    <tr key={entry.id}>
                      <td style={{ fontWeight: 600 }}>{entry.platform}</td>
                      <td>
                        {entry.currency} {entry.price}
                      </td>
                      <td>{new Date(entry.recorded_at).toLocaleString()}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      ) : (
        !error && (
          <EmptyState
            title="No price history loaded"
            description="Enter a Product ID and click Load History to view historical price snapshots."
          />
        )
      )}
    </div>
  );
}
