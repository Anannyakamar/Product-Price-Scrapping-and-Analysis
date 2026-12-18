import { ExternalLink } from "lucide-react";

export default function ProductCard({ item }) {
  const discount =
    item.original_price && item.original_price > item.price
      ? Math.round(((item.original_price - item.price) / item.original_price) * 100)
      : null;

  return (
    <div className="card" style={{ display: "flex", flexDirection: "column", gap: "0.6rem" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <span className="badge badge-neutral">{item.platform}</span>
        {discount !== null && (
          <span className="badge badge-success">{discount}% OFF</span>
        )}
      </div>

      <h3 style={{ fontSize: "0.98rem", fontWeight: 600, lineHeight: 1.35 }}>
        {item.title}
      </h3>

      <div style={{ display: "flex", alignItems: "baseline", gap: "0.5rem", marginTop: "auto" }}>
        <span style={{ fontSize: "1.25rem", fontWeight: 700 }}>
          {item.currency || "INR"} {item.price}
        </span>
        {item.original_price && (
          <span style={{ fontSize: "0.84rem", color: "var(--text-muted)", textDecoration: "line-through" }}>
            {item.currency || "INR"} {item.original_price}
          </span>
        )}
      </div>

      <a
        href={item.product_url}
        target="_blank"
        rel="noreferrer"
        className="btn btn-secondary btn-sm"
        style={{ marginTop: "0.35rem" }}
      >
        View on {item.platform} <ExternalLink size={14} />
      </a>
    </div>
  );
}
