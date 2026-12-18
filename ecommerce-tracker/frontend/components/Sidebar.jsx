import { NavLink } from "react-router-dom";
import {
  BarChart3,
  GitCompare,
  History,
  LayoutDashboard,
  Package,
  PlusCircle,
  Settings,
  Store,
  TrendingDown,
  X,
} from "lucide-react";

const NAV_ITEMS = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard },
  { to: "/products", label: "My Products", icon: Package },
  { to: "/add-product", label: "Add Product", icon: PlusCircle },
  { to: "/compare", label: "Compare Prices", icon: GitCompare },
  { to: "/history", label: "Price History", icon: History },
  { to: "/analytics", label: "Analytics", icon: BarChart3 },
  { to: "/platforms", label: "Platforms", icon: Store },
  { to: "/settings", label: "Settings", icon: Settings },
];

export default function Sidebar({ isOpen, onClose }) {
  return (
    <>
      <div
        className={`sidebar-overlay ${isOpen ? "open" : ""}`}
        onClick={onClose}
        aria-hidden="true"
      />
      <aside className={`sidebar ${isOpen ? "open" : ""}`}>
        <div className="sidebar-brand">
          <TrendingDown size={22} color="#38bdf8" />
          <span style={{ flex: 1 }}>PricePulse</span>
          <button
            type="button"
            className="mobile-menu-btn"
            onClick={onClose}
            aria-label="Close navigation"
            style={{ color: "#cbd5e1", borderColor: "rgba(255,255,255,0.15)" }}
          >
            <X size={18} />
          </button>
        </div>

        <nav className="sidebar-nav" aria-label="Main navigation">
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === "/"}
              className={({ isActive }) =>
                `sidebar-link ${isActive ? "active" : ""}`
              }
              onClick={onClose}
            >
              <Icon size={18} />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <div
          style={{
            fontSize: "0.75rem",
            color: "#64748b",
            padding: "0.75rem 0.5rem 0",
            borderTop: "1px solid rgba(255,255,255,0.08)",
          }}
        >
          Ecommerce Tracker v1.0
        </div>
      </aside>
    </>
  );
}
