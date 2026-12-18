import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import App from "./App";
import { EmptyState, ErrorState, LoadingState } from "../components/StatusBanner";

describe("Ecommerce Tracker Frontend", () => {
  it("renders App navigation and handles API fetch", async () => {
    globalThis.fetch = vi.fn(() =>
      Promise.resolve({
        ok: true,
        headers: { get: () => "application/json" },
        json: () => Promise.resolve({ status: "healthy", items: [] }),
      })
    );

    render(
      <MemoryRouter>
        <App />
      </MemoryRouter>
    );

    expect(screen.getByText("PricePulse")).toBeTruthy();
    expect(screen.getByText("My Products")).toBeTruthy();
    expect(screen.getByText("Compare Prices")).toBeTruthy();
    expect(screen.getByText("Analytics")).toBeTruthy();
  });

  it("renders LoadingState, ErrorState, and EmptyState", () => {
    render(
      <div>
        <LoadingState message="Loading test..." />
        <ErrorState message="Network failure" />
        <EmptyState title="Nothing here" description="Try again" />
      </div>
    );
    expect(screen.getByText("Loading test...")).toBeTruthy();
    expect(screen.getByText("Network failure")).toBeTruthy();
    expect(screen.getByText("Nothing here")).toBeTruthy();
  });
});
