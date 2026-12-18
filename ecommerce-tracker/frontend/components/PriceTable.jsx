import { ExternalLink } from "lucide-react";
import { EmptyState } from "./StatusBanner";

export default function PriceTable({ offers = [], bestPrice = null }) {
  if (!offers || offers.length === 0) {
    return (
      <EmptyState
        title="No platform offers available"
        description="No live or stored platform prices were found for this product."
      />
    );
  }

  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Platform</th>
            <th>Current Price</th>
            <th>Original Price</th>
            <th>Savings</th>
            <th>Availability</th>
            <th>Link</th>
          </tr>
        </thead>
        <tbody>
          {offers.map((offer) => {
            const isBest = bestPrice !== null && offer.price === bestPrice;
            const savings =
              offer.original_price && offer.original_price > offer.price
                ? Math.round(((offer.original_price - offer.price) / offer.original_price) * 100)
                : null;

            return (
              <tr
                key={offer.platform_slug}
                style={isBest ? { background: "var(--success-soft)" } : undefined}
              >
                <td style={{ fontWeight: 600 }}>
                  {offer.platform}{" "}
                  {isBest && <span className="badge badge-success">Lowest</span>}
                </td>
                <td style={{ fontWeight: 700 }}>
                  {offer.price != null ? `${offer.currency} ${offer.price}` : "Unavailable"}
                </td>
                <td>
                  {offer.original_price
                    ? `${offer.currency} ${offer.original_price}`
                    : "—"}
                </td>
                <td>{savings !== null ? `${savings}%` : "—"}</td>
                <td>
                  <span className={`badge ${offer.in_stock ? "badge-success" : "badge-danger"}`}>
                    {offer.in_stock ? "In Stock" : "Out of Stock"}
                  </span>
                </td>
                <td>
                  <a
                    href={offer.product_url}
                    target="_blank"
                    rel="noreferrer"
                    style={{ display: "inline-flex", alignItems: "center", gap: "0.3rem", color: "var(--primary)", fontWeight: 600, textDecoration: "none" }}
                  >
                    Visit <ExternalLink size={13} />
                  </a>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
