import { useState } from "react";
import { EmptyState } from "./StatusBanner";

export default function PriceChart({ data = [], height = 240 }) {
  const [hoveredIdx, setHoveredIdx] = useState(null);

  if (!data || data.length === 0) {
    return (
      <EmptyState
        title="No price history data"
        description="Search or track a product to start recording historical price snapshots."
      />
    );
  }

  const width = 720;
  const padX = 48;
  const padY = 24;
  const prices = data.map((d) => Number(d.price));
  const minPrice = Math.min(...prices);
  const maxPrice = Math.max(...prices);
  const range = maxPrice - minPrice || 1;

  const points = data.map((d, idx) => {
    const x =
      data.length === 1
        ? width / 2
        : padX + (idx / (data.length - 1)) * (width - padX * 2);
    const y =
      height - padY - ((Number(d.price) - minPrice) / range) * (height - padY * 2);
    return { x, y, ...d };
  });

  const polyline = points.map((p) => `${p.x},${p.y}`).join(" ");

  return (
    <div style={{ width: "100%", overflowX: "auto" }}>
      <svg
        viewBox={`0 0 ${width} ${height}`}
        style={{ width: "100%", height: "auto", minWidth: "360px", display: "block" }}
        role="img"
        aria-label="Price history line chart"
      >
        <line x1={padX} y1={padY} x2={padX} y2={height - padY} stroke="var(--border)" />
        <line
          x1={padX}
          y1={height - padY}
          x2={width - padX}
          y2={height - padY}
          stroke="var(--border)"
        />
        <text x={8} y={padY + 4} fontSize="11" fill="var(--text-muted)">
          ₹{maxPrice.toFixed(0)}
        </text>
        <text x={8} y={height - padY} fontSize="11" fill="var(--text-muted)">
          ₹{minPrice.toFixed(0)}
        </text>

        {points.length > 1 && (
          <polyline
            fill="none"
            stroke="var(--primary)"
            strokeWidth="2.5"
            points={polyline}
          />
        )}

        {points.map((p, idx) => (
          <g
            key={p.id || idx}
            onMouseEnter={() => setHoveredIdx(idx)}
            onMouseLeave={() => setHoveredIdx(null)}
            style={{ cursor: "pointer" }}
          >
            <circle
              cx={p.x}
              cy={p.y}
              r={hoveredIdx === idx ? 6 : 4}
              fill="var(--primary)"
              stroke="var(--surface)"
              strokeWidth="2"
            />
          </g>
        ))}
      </svg>

      {hoveredIdx !== null && points[hoveredIdx] && (
        <div
          style={{
            marginTop: "0.5rem",
            fontSize: "0.84rem",
            color: "var(--text-muted)",
            display: "flex",
            gap: "1rem",
            flexWrap: "wrap",
          }}
        >
          <strong>{points[hoveredIdx].platform || "Platform"}</strong>
          <span>
            {points[hoveredIdx].currency || "INR"} {points[hoveredIdx].price}
          </span>
          <span>
            {points[hoveredIdx].recorded_at
              ? new Date(points[hoveredIdx].recorded_at).toLocaleString()
              : ""}
          </span>
        </div>
      )}
    </div>
  );
}
