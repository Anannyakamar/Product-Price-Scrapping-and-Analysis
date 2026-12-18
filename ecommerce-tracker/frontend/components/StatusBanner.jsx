import { AlertCircle, Inbox, Loader2 } from "lucide-react";

export function LoadingState({ message = "Loading data..." }) {
  return (
    <div className="card" style={{ display: "flex", alignItems: "center", gap: "0.75rem", color: "var(--text-muted)" }}>
      <Loader2 size={20} style={{ animation: "spin 1s linear infinite" }} />
      <span>{message}</span>
    </div>
  );
}

export function ErrorState({ message, onRetry }) {
  return (
    <div
      className="card"
      style={{
        borderColor: "var(--danger)",
        background: "var(--danger-soft)",
        color: "var(--danger)",
        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
        gap: "1rem",
        flexWrap: "wrap",
      }}
    >
      <div style={{ display: "flex", alignItems: "center", gap: "0.6rem" }}>
        <AlertCircle size={20} />
        <span style={{ fontWeight: 500 }}>{message}</span>
      </div>
      {onRetry && (
        <button type="button" className="btn btn-sm btn-danger" onClick={onRetry}>
          Retry
        </button>
      )}
    </div>
  );
}

export function EmptyState({ title = "No data available", description }) {
  return (
    <div className="card" style={{ textAlign: "center", padding: "2.25rem 1.25rem", color: "var(--text-muted)" }}>
      <Inbox size={32} style={{ margin: "0 auto 0.6rem", opacity: 0.6 }} />
      <h3 style={{ fontSize: "1rem", color: "var(--text)", marginBottom: "0.35rem" }}>{title}</h3>
      {description && <p style={{ fontSize: "0.88rem", maxWidth: "460px", margin: "0 auto" }}>{description}</p>}
    </div>
  );
}
