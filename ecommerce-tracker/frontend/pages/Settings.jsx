import { useEffect, useState } from "react";
import { Save } from "lucide-react";

const STORAGE_KEY = "ecommerce_tracker_settings";

export default function Settings() {
  const [theme, setTheme] = useState("light");
  const [currency, setCurrency] = useState("INR");
  const [refreshInterval, setRefreshInterval] = useState("30");
  const [priceDropAlerts, setPriceDropAlerts] = useState(true);
  const [savedMsg, setSavedMsg] = useState("");

  useEffect(() => {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (raw) {
        const parsed = JSON.parse(raw);
        if (parsed.theme) setTheme(parsed.theme);
        if (parsed.currency) setCurrency(parsed.currency);
        if (parsed.refreshInterval) setRefreshInterval(parsed.refreshInterval);
        if (typeof parsed.priceDropAlerts === "boolean") {
          setPriceDropAlerts(parsed.priceDropAlerts);
        }
      }
    } catch {
      // Ignore malformed localStorage
    }
  }, []);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
  }, [theme]);

  function handleSave(e) {
    e.preventDefault();
    localStorage.setItem(
      STORAGE_KEY,
      JSON.stringify({ theme, currency, refreshInterval, priceDropAlerts })
    );
    setSavedMsg("Preferences saved locally.");
    setTimeout(() => setSavedMsg(""), 3000);
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "1.25rem", maxWidth: "680px" }}>
      <form className="card" onSubmit={handleSave} style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
        <h2 style={{ fontSize: "1.1rem", fontWeight: 700 }}>Application Preferences</h2>

        <div>
          <label style={{ display: "block", fontSize: "0.86rem", fontWeight: 600, marginBottom: "0.35rem" }}>
            Theme
          </label>
          <select className="select" value={theme} onChange={(e) => setTheme(e.target.value)}>
            <option value="light">Light</option>
            <option value="dark">Dark</option>
          </select>
        </div>

        <div>
          <label style={{ display: "block", fontSize: "0.86rem", fontWeight: 600, marginBottom: "0.35rem" }}>
            Display Currency
          </label>
          <select className="select" value={currency} onChange={(e) => setCurrency(e.target.value)}>
            <option value="INR">INR (₹)</option>
          </select>
        </div>

        <div>
          <label style={{ display: "block", fontSize: "0.86rem", fontWeight: 600, marginBottom: "0.35rem" }}>
            Auto-Refresh Interval (minutes)
          </label>
          <select
            className="select"
            value={refreshInterval}
            onChange={(e) => setRefreshInterval(e.target.value)}
          >
            <option value="15">Every 15 minutes</option>
            <option value="30">Every 30 minutes</option>
            <option value="60">Every 1 hour</option>
          </select>
        </div>

        <label style={{ display: "flex", alignItems: "center", gap: "0.55rem", fontSize: "0.9rem" }}>
          <input
            type="checkbox"
            checked={priceDropAlerts}
            onChange={(e) => setPriceDropAlerts(e.target.checked)}
          />
          Enable price-drop alert notifications
        </label>

        <div style={{ display: "flex", alignItems: "center", gap: "0.75rem" }}>
          <button type="submit" className="btn">
            <Save size={16} /> Save Preferences
          </button>
          {savedMsg && <span style={{ color: "var(--success)", fontSize: "0.88rem", fontWeight: 600 }}>{savedMsg}</span>}
        </div>
      </form>

      <div className="card">
        <h3 style={{ fontSize: "1rem", fontWeight: 700, marginBottom: "0.35rem" }}>
          About Ecommerce Tracker
        </h3>
        <p style={{ fontSize: "0.88rem", color: "var(--text-muted)" }}>
          PricePulse Ecommerce Tracker v1.0 — Built with React, Vite, FastAPI, and SQLAlchemy.
        </p>
      </div>
    </div>
  );
}
