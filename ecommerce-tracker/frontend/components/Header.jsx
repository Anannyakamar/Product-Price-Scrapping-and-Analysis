import { useEffect, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { Activity, Menu } from "lucide-react";
import { checkHealth } from "../services/api";

const ROUTE_TITLES = {
  "/": "Dashboard",
  "/products": "My Products",
  "/add-product": "Add Product",
  "/compare": "Compare Prices",
  "/history": "Price History",
  "/analytics": "Analytics",
  "/platforms": "Platforms",
  "/settings": "Settings",
};

export default function Header({ onOpenSidebar }) {
  const location = useLocation();
  const [apiStatus, setApiStatus] = useState("checking");

  useEffect(() => {
    let active = true;
    checkHealth()
      .then(() => {
        if (active) setApiStatus("online");
      })
      .catch(() => {
        if (active) setApiStatus("offline");
      });
    return () => {
      active = false;
    };
  }, [location.pathname]);

  const pageTitle =
    ROUTE_TITLES[location.pathname] ||
    (location.pathname.startsWith("/products/") ? "Product Details" : "Workspace");

  return (
    <header className="topbar">
      <div style={{ display: "flex", alignItems: "center", gap: "0.75rem" }}>
        <button
          type="button"
          className="mobile-menu-btn"
          onClick={onOpenSidebar}
          aria-label="Open navigation"
        >
          <Menu size={20} />
        </button>
        <div>
          <div style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>
            <Link to="/" style={{ color: "var(--text-muted)", textDecoration: "none" }}>
              Home
            </Link>{" "}
            / {pageTitle}
          </div>
          <h1 style={{ fontSize: "1.1rem", fontWeight: 700 }}>{pageTitle}</h1>
        </div>
      </div>

      <div style={{ display: "flex", alignItems: "center", gap: "0.75rem" }}>
        <span
          className={`badge ${
            apiStatus === "online"
              ? "badge-success"
              : apiStatus === "offline"
              ? "badge-danger"
              : "badge-neutral"
          }`}
          title="FastAPI Backend Status"
        >
          <Activity size={13} />
          {apiStatus === "online"
            ? "API Connected"
            : apiStatus === "offline"
            ? "API Offline"
            : "Checking API..."}
        </span>
      </div>
    </header>
  );
}
