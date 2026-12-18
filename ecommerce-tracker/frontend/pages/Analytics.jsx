import { useEffect, useState } from "react";
import { Activity, AlertTriangle, Package, Store, TrendingDown, TrendingUp } from "lucide-react";
import PriceChart from "../components/PriceChart";
import StatCard from "../components/StatCard";
import { EmptyState, ErrorState, LoadingState } from "../components/StatusBanner";
import {
  getDashboardAnalytics,
  getEdaSummary,
  getMovingAverages,
  getPlatformAnalytics,
  getPriceAnomalies,
  getPricePrediction,
  getPriceVolatility,
} from "../services/api";

export default function Analytics() {
  const [dashboard, setDashboard] = useState(null);
  const [platforms, setPlatforms] = useState([]);
  const [eda, setEda] = useState(null);
  const [productId, setProductId] = useState("1");
  const [movingAvg, setMovingAvg] = useState([]);
  const [volatility, setVolatility] = useState(null);
  const [anomalies, setAnomalies] = useState([]);
  const [horizon, setHorizon] = useState("7");
  const [model, setModel] = useState("auto");
  const [prediction, setPrediction] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function loadAnalytics() {
    setLoading(true);
    setError("");
    try {
      const [dashData, platData, edaData] = await Promise.all([
        getDashboardAnalytics(),
        getPlatformAnalytics(),
        getEdaSummary(),
      ]);
      setDashboard(dashData);
      setPlatforms(platData?.platforms || []);
      setEda(edaData);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function loadProductAnalysis(e) {
    if (e) e.preventDefault();
    if (!productId || Number(productId) < 1) return;
    try {
      const [ma, vol, anom, pred] = await Promise.all([
        getMovingAverages(productId),
        getPriceVolatility(productId),
        getPriceAnomalies(productId),
        getPricePrediction(productId, Number(horizon), model),
      ]);
      setMovingAvg(ma?.series || []);
      setVolatility(vol);
      setAnomalies(anom?.anomalies || []);
      setPrediction(pred);
    } catch (err) {
      setError(err.message);
    }
  }

  useEffect(() => {
    loadAnalytics();
  }, []);

  if (loading) return <LoadingState message="Loading analytics..." />;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "1.25rem" }}>
      {error && <ErrorState message={error} onRetry={loadAnalytics} />}

      <div className="grid-stats">
        <StatCard
          title="Total Tracked Products"
          value={dashboard?.total_products ?? 0}
          icon={Package}
          tone="primary"
        />
        <StatCard
          title="Active Platforms"
          value={dashboard?.total_platforms ?? 0}
          icon={Store}
          tone="primary"
        />
        <StatCard
          title="Price Drops"
          value={dashboard?.price_drops ?? 0}
          icon={TrendingDown}
          tone="success"
        />
        <StatCard
          title="Price Increases"
          value={dashboard?.price_increases ?? 0}
          icon={TrendingUp}
          tone="danger"
        />
        {/* EDA & Product-Level Advanced Analysis */}
      <div className="card">
        <h2 style={{ fontSize: "1.05rem", fontWeight: 700, marginBottom: "0.75rem" }}>
          Product Moving Averages, Volatility &amp; Anomalies
        </h2>
        <form onSubmit={loadProductAnalysis} style={{ display: "flex", gap: "0.65rem", flexWrap: "wrap", marginBottom: "1rem" }}>
          <input
            className="input"
            style={{ maxWidth: "160px" }}
            type="number"
            min="1"
            value={productId}
            onChange={(e) => setProductId(e.target.value)}
            placeholder="Product ID"
          />
          <select className="select" style={{ width: "auto" }} value={horizon} onChange={(e) => setHorizon(e.target.value)}>
            <option value="7">7 Days</option>
            <option value="15">15 Days</option>
            <option value="30">30 Days</option>
          </select>
          <select className="select" style={{ width: "auto" }} value={model} onChange={(e) => setModel(e.target.value)}>
            <option value="auto">Auto Model</option>
            <option value="moving_average">Moving Average</option>
            <option value="exponential_smoothing">Exponential Smoothing</option>
            <option value="arima">ARIMA</option>
          </select>
          <button type="submit" className="btn">
            <Activity size={16} /> Analyze &amp; Predict
          </button>
        </form>

        {volatility && !volatility.insufficient_data && (
          <div className="grid-stats" style={{ marginBottom: "1rem" }}>
            <StatCard title="Std. Deviation" value={`INR ${volatility.std_dev}`} tone="primary" />
            <StatCard title="Fluctuation" value={`${volatility.fluctuation_pct}%`} tone="warning" />
            <StatCard title="Anomalies Detected" value={anomalies.length} icon={AlertTriangle} tone={anomalies.length > 0 ? "danger" : "success"} />
          </div>
        )}

        <PriceChart data={movingAvg} height={200} />

        {eda?.distribution && (
          <div style={{ marginTop: "1rem", fontSize: "0.88rem", color: "var(--text-muted)" }}>
            <strong>Catalog Price Distribution:</strong> Min INR {eda.distribution.min} • Median INR {eda.distribution.median} • Mean INR {eda.distribution.mean} • Max INR {eda.distribution.max}
          </div>
        )}
      </div>

      {prediction && (
        <div className="card">
          <h2 style={{ fontSize: "1.05rem", fontWeight: 700, marginBottom: "0.75rem" }}>
            Price Prediction ({prediction.product_name})
          </h2>
          {prediction.insufficient_data ? (
            <EmptyState
              title="Insufficient Historical Data"
              description={prediction.recommendation?.reason}
            />
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
              <div className="grid-stats">
                <StatCard title="Current Price" value={`INR ${prediction.current_price}`} tone="primary" />
                <StatCard title={`Expected (${prediction.horizon}d)`} value={`INR ${prediction.expected_final_price}`} subtitle={`${prediction.expected_change_pct}% (${prediction.trend})`} tone="success" />
                <StatCard title="Model & Reliability" value={prediction.selected_model} subtitle={`Reliability: ${prediction.reliability}`} tone="warning" />
                <StatCard title="Recommendation" value={prediction.recommendation?.action} subtitle={prediction.recommendation?.reason} tone="primary" />
              </div>
              <PriceChart
                data={prediction.forecast.map((f) => ({
                  id: f.step,
                  platform: prediction.selected_model,
                  price: f.predicted_price,
                  currency: "INR",
                  recorded_at: f.timestamp,
                }))}
                height={180}
              />
              <p style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>
                Disclaimer: Price predictions and Buy/Wait recommendations are statistical estimates, not guaranteed future prices.
              </p>
            </div>
          )}
        </div>
      )}
    </div>

      <div className="card">
        <h2 style={{ fontSize: "1.05rem", fontWeight: 700, marginBottom: "0.75rem" }}>
          Platform-Wise Statistics
        </h2>
        {platforms.length === 0 ? (
          <EmptyState
            title="No platform statistics yet"
            description="Platform statistics will appear once products are tracked across platforms."
          />
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Platform</th>
                  <th>Tracked Products</th>
                  <th>Average Price</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {platforms.map((p) => (
                  <tr key={p.id}>
                    <td style={{ fontWeight: 600 }}>{p.name}</td>
                    <td>{p.tracked_products}</td>
                    <td>{p.average_price !== null ? `INR ${p.average_price}` : "—"}</td>
                    <td>
                      <span className={`badge ${p.is_active ? "badge-success" : "badge-neutral"}`}>
                        {p.is_active ? "Active" : "Inactive"}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            {/* EDA & Product-Level Advanced Analysis */}
      <div className="card">
        <h2 style={{ fontSize: "1.05rem", fontWeight: 700, marginBottom: "0.75rem" }}>
          Product Moving Averages, Volatility &amp; Anomalies
        </h2>
        <form onSubmit={loadProductAnalysis} style={{ display: "flex", gap: "0.65rem", flexWrap: "wrap", marginBottom: "1rem" }}>
          <input
            className="input"
            style={{ maxWidth: "160px" }}
            type="number"
            min="1"
            value={productId}
            onChange={(e) => setProductId(e.target.value)}
            placeholder="Product ID"
          />
          <select className="select" style={{ width: "auto" }} value={horizon} onChange={(e) => setHorizon(e.target.value)}>
            <option value="7">7 Days</option>
            <option value="15">15 Days</option>
            <option value="30">30 Days</option>
          </select>
          <select className="select" style={{ width: "auto" }} value={model} onChange={(e) => setModel(e.target.value)}>
            <option value="auto">Auto Model</option>
            <option value="moving_average">Moving Average</option>
            <option value="exponential_smoothing">Exponential Smoothing</option>
            <option value="arima">ARIMA</option>
          </select>
          <button type="submit" className="btn">
            <Activity size={16} /> Analyze &amp; Predict
          </button>
        </form>

        {volatility && !volatility.insufficient_data && (
          <div className="grid-stats" style={{ marginBottom: "1rem" }}>
            <StatCard title="Std. Deviation" value={`INR ${volatility.std_dev}`} tone="primary" />
            <StatCard title="Fluctuation" value={`${volatility.fluctuation_pct}%`} tone="warning" />
            <StatCard title="Anomalies Detected" value={anomalies.length} icon={AlertTriangle} tone={anomalies.length > 0 ? "danger" : "success"} />
          </div>
        )}

        <PriceChart data={movingAvg} height={200} />

        {eda?.distribution && (
          <div style={{ marginTop: "1rem", fontSize: "0.88rem", color: "var(--text-muted)" }}>
            <strong>Catalog Price Distribution:</strong> Min INR {eda.distribution.min} • Median INR {eda.distribution.median} • Mean INR {eda.distribution.mean} • Max INR {eda.distribution.max}
          </div>
        )}
      </div>

      {prediction && (
        <div className="card">
          <h2 style={{ fontSize: "1.05rem", fontWeight: 700, marginBottom: "0.75rem" }}>
            Price Prediction ({prediction.product_name})
          </h2>
          {prediction.insufficient_data ? (
            <EmptyState
              title="Insufficient Historical Data"
              description={prediction.recommendation?.reason}
            />
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
              <div className="grid-stats">
                <StatCard title="Current Price" value={`INR ${prediction.current_price}`} tone="primary" />
                <StatCard title={`Expected (${prediction.horizon}d)`} value={`INR ${prediction.expected_final_price}`} subtitle={`${prediction.expected_change_pct}% (${prediction.trend})`} tone="success" />
                <StatCard title="Model & Reliability" value={prediction.selected_model} subtitle={`Reliability: ${prediction.reliability}`} tone="warning" />
                <StatCard title="Recommendation" value={prediction.recommendation?.action} subtitle={prediction.recommendation?.reason} tone="primary" />
              </div>
              <PriceChart
                data={prediction.forecast.map((f) => ({
                  id: f.step,
                  platform: prediction.selected_model,
                  price: f.predicted_price,
                  currency: "INR",
                  recorded_at: f.timestamp,
                }))}
                height={180}
              />
              <p style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>
                Disclaimer: Price predictions and Buy/Wait recommendations are statistical estimates, not guaranteed future prices.
              </p>
            </div>
          )}
        </div>
      )}
    </div>
        )}
        {/* EDA & Product-Level Advanced Analysis */}
      <div className="card">
        <h2 style={{ fontSize: "1.05rem", fontWeight: 700, marginBottom: "0.75rem" }}>
          Product Moving Averages, Volatility &amp; Anomalies
        </h2>
        <form onSubmit={loadProductAnalysis} style={{ display: "flex", gap: "0.65rem", flexWrap: "wrap", marginBottom: "1rem" }}>
          <input
            className="input"
            style={{ maxWidth: "160px" }}
            type="number"
            min="1"
            value={productId}
            onChange={(e) => setProductId(e.target.value)}
            placeholder="Product ID"
          />
          <select className="select" style={{ width: "auto" }} value={horizon} onChange={(e) => setHorizon(e.target.value)}>
            <option value="7">7 Days</option>
            <option value="15">15 Days</option>
            <option value="30">30 Days</option>
          </select>
          <select className="select" style={{ width: "auto" }} value={model} onChange={(e) => setModel(e.target.value)}>
            <option value="auto">Auto Model</option>
            <option value="moving_average">Moving Average</option>
            <option value="exponential_smoothing">Exponential Smoothing</option>
            <option value="arima">ARIMA</option>
          </select>
          <button type="submit" className="btn">
            <Activity size={16} /> Analyze &amp; Predict
          </button>
        </form>

        {volatility && !volatility.insufficient_data && (
          <div className="grid-stats" style={{ marginBottom: "1rem" }}>
            <StatCard title="Std. Deviation" value={`INR ${volatility.std_dev}`} tone="primary" />
            <StatCard title="Fluctuation" value={`${volatility.fluctuation_pct}%`} tone="warning" />
            <StatCard title="Anomalies Detected" value={anomalies.length} icon={AlertTriangle} tone={anomalies.length > 0 ? "danger" : "success"} />
          </div>
        )}

        <PriceChart data={movingAvg} height={200} />

        {eda?.distribution && (
          <div style={{ marginTop: "1rem", fontSize: "0.88rem", color: "var(--text-muted)" }}>
            <strong>Catalog Price Distribution:</strong> Min INR {eda.distribution.min} • Median INR {eda.distribution.median} • Mean INR {eda.distribution.mean} • Max INR {eda.distribution.max}
          </div>
        )}
      </div>

      {prediction && (
        <div className="card">
          <h2 style={{ fontSize: "1.05rem", fontWeight: 700, marginBottom: "0.75rem" }}>
            Price Prediction ({prediction.product_name})
          </h2>
          {prediction.insufficient_data ? (
            <EmptyState
              title="Insufficient Historical Data"
              description={prediction.recommendation?.reason}
            />
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
              <div className="grid-stats">
                <StatCard title="Current Price" value={`INR ${prediction.current_price}`} tone="primary" />
                <StatCard title={`Expected (${prediction.horizon}d)`} value={`INR ${prediction.expected_final_price}`} subtitle={`${prediction.expected_change_pct}% (${prediction.trend})`} tone="success" />
                <StatCard title="Model & Reliability" value={prediction.selected_model} subtitle={`Reliability: ${prediction.reliability}`} tone="warning" />
                <StatCard title="Recommendation" value={prediction.recommendation?.action} subtitle={prediction.recommendation?.reason} tone="primary" />
              </div>
              <PriceChart
                data={prediction.forecast.map((f) => ({
                  id: f.step,
                  platform: prediction.selected_model,
                  price: f.predicted_price,
                  currency: "INR",
                  recorded_at: f.timestamp,
                }))}
                height={180}
              />
              <p style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>
                Disclaimer: Price predictions and Buy/Wait recommendations are statistical estimates, not guaranteed future prices.
              </p>
            </div>
          )}
        </div>
      )}
    </div>

      <div className="card">
        <h2 style={{ fontSize: "1.05rem", fontWeight: 700, marginBottom: "0.75rem" }}>
          Recent Price Updates
        </h2>
        {!dashboard?.recent_updates || dashboard.recent_updates.length === 0 ? (
          <EmptyState
            title="No recent price updates"
            description="Recent price snapshots will appear here after scraping or tracking runs."
          />
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Product</th>
                  <th>Platform</th>
                  <th>Price</th>
                  <th>Last Scraped</th>
                </tr>
              </thead>
              <tbody>
                {dashboard.recent_updates.map((u, idx) => (
                  <tr key={`${u.product_id}-${u.platform}-${idx}`}>
                    <td style={{ fontWeight: 600 }}>{u.product_name}</td>
                    <td>{u.platform}</td>
                    <td>
                      {u.currency} {u.price}
                    </td>
                    <td>{new Date(u.last_scraped_at).toLocaleString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            {/* EDA & Product-Level Advanced Analysis */}
      <div className="card">
        <h2 style={{ fontSize: "1.05rem", fontWeight: 700, marginBottom: "0.75rem" }}>
          Product Moving Averages, Volatility &amp; Anomalies
        </h2>
        <form onSubmit={loadProductAnalysis} style={{ display: "flex", gap: "0.65rem", flexWrap: "wrap", marginBottom: "1rem" }}>
          <input
            className="input"
            style={{ maxWidth: "160px" }}
            type="number"
            min="1"
            value={productId}
            onChange={(e) => setProductId(e.target.value)}
            placeholder="Product ID"
          />
          <select className="select" style={{ width: "auto" }} value={horizon} onChange={(e) => setHorizon(e.target.value)}>
            <option value="7">7 Days</option>
            <option value="15">15 Days</option>
            <option value="30">30 Days</option>
          </select>
          <select className="select" style={{ width: "auto" }} value={model} onChange={(e) => setModel(e.target.value)}>
            <option value="auto">Auto Model</option>
            <option value="moving_average">Moving Average</option>
            <option value="exponential_smoothing">Exponential Smoothing</option>
            <option value="arima">ARIMA</option>
          </select>
          <button type="submit" className="btn">
            <Activity size={16} /> Analyze &amp; Predict
          </button>
        </form>

        {volatility && !volatility.insufficient_data && (
          <div className="grid-stats" style={{ marginBottom: "1rem" }}>
            <StatCard title="Std. Deviation" value={`INR ${volatility.std_dev}`} tone="primary" />
            <StatCard title="Fluctuation" value={`${volatility.fluctuation_pct}%`} tone="warning" />
            <StatCard title="Anomalies Detected" value={anomalies.length} icon={AlertTriangle} tone={anomalies.length > 0 ? "danger" : "success"} />
          </div>
        )}

        <PriceChart data={movingAvg} height={200} />

        {eda?.distribution && (
          <div style={{ marginTop: "1rem", fontSize: "0.88rem", color: "var(--text-muted)" }}>
            <strong>Catalog Price Distribution:</strong> Min INR {eda.distribution.min} • Median INR {eda.distribution.median} • Mean INR {eda.distribution.mean} • Max INR {eda.distribution.max}
          </div>
        )}
      </div>

      {prediction && (
        <div className="card">
          <h2 style={{ fontSize: "1.05rem", fontWeight: 700, marginBottom: "0.75rem" }}>
            Price Prediction ({prediction.product_name})
          </h2>
          {prediction.insufficient_data ? (
            <EmptyState
              title="Insufficient Historical Data"
              description={prediction.recommendation?.reason}
            />
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
              <div className="grid-stats">
                <StatCard title="Current Price" value={`INR ${prediction.current_price}`} tone="primary" />
                <StatCard title={`Expected (${prediction.horizon}d)`} value={`INR ${prediction.expected_final_price}`} subtitle={`${prediction.expected_change_pct}% (${prediction.trend})`} tone="success" />
                <StatCard title="Model & Reliability" value={prediction.selected_model} subtitle={`Reliability: ${prediction.reliability}`} tone="warning" />
                <StatCard title="Recommendation" value={prediction.recommendation?.action} subtitle={prediction.recommendation?.reason} tone="primary" />
              </div>
              <PriceChart
                data={prediction.forecast.map((f) => ({
                  id: f.step,
                  platform: prediction.selected_model,
                  price: f.predicted_price,
                  currency: "INR",
                  recorded_at: f.timestamp,
                }))}
                height={180}
              />
              <p style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>
                Disclaimer: Price predictions and Buy/Wait recommendations are statistical estimates, not guaranteed future prices.
              </p>
            </div>
          )}
        </div>
      )}
    </div>
        )}
        {/* EDA & Product-Level Advanced Analysis */}
      <div className="card">
        <h2 style={{ fontSize: "1.05rem", fontWeight: 700, marginBottom: "0.75rem" }}>
          Product Moving Averages, Volatility &amp; Anomalies
        </h2>
        <form onSubmit={loadProductAnalysis} style={{ display: "flex", gap: "0.65rem", flexWrap: "wrap", marginBottom: "1rem" }}>
          <input
            className="input"
            style={{ maxWidth: "160px" }}
            type="number"
            min="1"
            value={productId}
            onChange={(e) => setProductId(e.target.value)}
            placeholder="Product ID"
          />
          <select className="select" style={{ width: "auto" }} value={horizon} onChange={(e) => setHorizon(e.target.value)}>
            <option value="7">7 Days</option>
            <option value="15">15 Days</option>
            <option value="30">30 Days</option>
          </select>
          <select className="select" style={{ width: "auto" }} value={model} onChange={(e) => setModel(e.target.value)}>
            <option value="auto">Auto Model</option>
            <option value="moving_average">Moving Average</option>
            <option value="exponential_smoothing">Exponential Smoothing</option>
            <option value="arima">ARIMA</option>
          </select>
          <button type="submit" className="btn">
            <Activity size={16} /> Analyze &amp; Predict
          </button>
        </form>

        {volatility && !volatility.insufficient_data && (
          <div className="grid-stats" style={{ marginBottom: "1rem" }}>
            <StatCard title="Std. Deviation" value={`INR ${volatility.std_dev}`} tone="primary" />
            <StatCard title="Fluctuation" value={`${volatility.fluctuation_pct}%`} tone="warning" />
            <StatCard title="Anomalies Detected" value={anomalies.length} icon={AlertTriangle} tone={anomalies.length > 0 ? "danger" : "success"} />
          </div>
        )}

        <PriceChart data={movingAvg} height={200} />

        {eda?.distribution && (
          <div style={{ marginTop: "1rem", fontSize: "0.88rem", color: "var(--text-muted)" }}>
            <strong>Catalog Price Distribution:</strong> Min INR {eda.distribution.min} • Median INR {eda.distribution.median} • Mean INR {eda.distribution.mean} • Max INR {eda.distribution.max}
          </div>
        )}
      </div>

      {prediction && (
        <div className="card">
          <h2 style={{ fontSize: "1.05rem", fontWeight: 700, marginBottom: "0.75rem" }}>
            Price Prediction ({prediction.product_name})
          </h2>
          {prediction.insufficient_data ? (
            <EmptyState
              title="Insufficient Historical Data"
              description={prediction.recommendation?.reason}
            />
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
              <div className="grid-stats">
                <StatCard title="Current Price" value={`INR ${prediction.current_price}`} tone="primary" />
                <StatCard title={`Expected (${prediction.horizon}d)`} value={`INR ${prediction.expected_final_price}`} subtitle={`${prediction.expected_change_pct}% (${prediction.trend})`} tone="success" />
                <StatCard title="Model & Reliability" value={prediction.selected_model} subtitle={`Reliability: ${prediction.reliability}`} tone="warning" />
                <StatCard title="Recommendation" value={prediction.recommendation?.action} subtitle={prediction.recommendation?.reason} tone="primary" />
              </div>
              <PriceChart
                data={prediction.forecast.map((f) => ({
                  id: f.step,
                  platform: prediction.selected_model,
                  price: f.predicted_price,
                  currency: "INR",
                  recorded_at: f.timestamp,
                }))}
                height={180}
              />
              <p style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>
                Disclaimer: Price predictions and Buy/Wait recommendations are statistical estimates, not guaranteed future prices.
              </p>
            </div>
          )}
        </div>
      )}
    </div>
      {/* EDA & Product-Level Advanced Analysis */}
      <div className="card">
        <h2 style={{ fontSize: "1.05rem", fontWeight: 700, marginBottom: "0.75rem" }}>
          Product Moving Averages, Volatility &amp; Anomalies
        </h2>
        <form onSubmit={loadProductAnalysis} style={{ display: "flex", gap: "0.65rem", flexWrap: "wrap", marginBottom: "1rem" }}>
          <input
            className="input"
            style={{ maxWidth: "160px" }}
            type="number"
            min="1"
            value={productId}
            onChange={(e) => setProductId(e.target.value)}
            placeholder="Product ID"
          />
          <select className="select" style={{ width: "auto" }} value={horizon} onChange={(e) => setHorizon(e.target.value)}>
            <option value="7">7 Days</option>
            <option value="15">15 Days</option>
            <option value="30">30 Days</option>
          </select>
          <select className="select" style={{ width: "auto" }} value={model} onChange={(e) => setModel(e.target.value)}>
            <option value="auto">Auto Model</option>
            <option value="moving_average">Moving Average</option>
            <option value="exponential_smoothing">Exponential Smoothing</option>
            <option value="arima">ARIMA</option>
          </select>
          <button type="submit" className="btn">
            <Activity size={16} /> Analyze &amp; Predict
          </button>
        </form>

        {volatility && !volatility.insufficient_data && (
          <div className="grid-stats" style={{ marginBottom: "1rem" }}>
            <StatCard title="Std. Deviation" value={`INR ${volatility.std_dev}`} tone="primary" />
            <StatCard title="Fluctuation" value={`${volatility.fluctuation_pct}%`} tone="warning" />
            <StatCard title="Anomalies Detected" value={anomalies.length} icon={AlertTriangle} tone={anomalies.length > 0 ? "danger" : "success"} />
          </div>
        )}

        <PriceChart data={movingAvg} height={200} />

        {eda?.distribution && (
          <div style={{ marginTop: "1rem", fontSize: "0.88rem", color: "var(--text-muted)" }}>
            <strong>Catalog Price Distribution:</strong> Min INR {eda.distribution.min} • Median INR {eda.distribution.median} • Mean INR {eda.distribution.mean} • Max INR {eda.distribution.max}
          </div>
        )}
      </div>

      {prediction && (
        <div className="card">
          <h2 style={{ fontSize: "1.05rem", fontWeight: 700, marginBottom: "0.75rem" }}>
            Price Prediction ({prediction.product_name})
          </h2>
          {prediction.insufficient_data ? (
            <EmptyState
              title="Insufficient Historical Data"
              description={prediction.recommendation?.reason}
            />
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
              <div className="grid-stats">
                <StatCard title="Current Price" value={`INR ${prediction.current_price}`} tone="primary" />
                <StatCard title={`Expected (${prediction.horizon}d)`} value={`INR ${prediction.expected_final_price}`} subtitle={`${prediction.expected_change_pct}% (${prediction.trend})`} tone="success" />
                <StatCard title="Model & Reliability" value={prediction.selected_model} subtitle={`Reliability: ${prediction.reliability}`} tone="warning" />
                <StatCard title="Recommendation" value={prediction.recommendation?.action} subtitle={prediction.recommendation?.reason} tone="primary" />
              </div>
              <PriceChart
                data={prediction.forecast.map((f) => ({
                  id: f.step,
                  platform: prediction.selected_model,
                  price: f.predicted_price,
                  currency: "INR",
                  recorded_at: f.timestamp,
                }))}
                height={180}
              />
              <p style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>
                Disclaimer: Price predictions and Buy/Wait recommendations are statistical estimates, not guaranteed future prices.
              </p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
