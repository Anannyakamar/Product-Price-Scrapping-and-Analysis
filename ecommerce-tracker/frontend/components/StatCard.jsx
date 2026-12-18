export default function StatCard({ title, value, subtitle, icon: Icon, tone = "primary" }) {
  const toneColors = {
    primary: { bg: "var(--primary-soft)", color: "var(--primary)" },
    success: { bg: "var(--success-soft)", color: "var(--success)" },
    danger: { bg: "var(--danger-soft)", color: "var(--danger)" },
    warning: { bg: "var(--warning-soft)", color: "var(--warning)" },
  };
  const palette = toneColors[tone] || toneColors.primary;

  return (
    <div className="card" style={{ display: "flex", alignItems: "flex-start", justifyContent: "space-between", gap: "0.75rem" }}>
      <div>
        <div style={{ fontSize: "0.82rem", color: "var(--text-muted)", fontWeight: 500 }}>
          {title}
        </div>
        <div style={{ fontSize: "1.6rem", fontWeight: 700, margin: "0.25rem 0" }}>
          {value}
        </div>
        {subtitle && (
          <div style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>{subtitle}</div>
        )}
      </div>
      {Icon && (
        <div
          style={{
            background: palette.bg,
            color: palette.color,
            padding: "0.6rem",
            borderRadius: "10px",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
          }}
        >
          <Icon size={20} />
        </div>
      )}
    </div>
  );
}
