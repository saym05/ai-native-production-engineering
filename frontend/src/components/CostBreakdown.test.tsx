import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { Cost } from "../api/client";
import { formatKzt } from "../format";
import { CostBreakdown } from "./CostBreakdown";

const complete: Cost = {
  rent_kzt: 250_000,
  utilities_included: false,
  utilities_kzt: 30_000,
  monthly_total_kzt: 280_000,
  monthly_total_complete: true,
  deposit_kzt: 250_000,
  commission_pct: 50,
  move_in_kzt: 655_000, // 280 000 + 250 000 + 125 000
};

/** Testing Library normalises whitespace (NBSP becomes a space), so compare normalised text. */
function amount(kzt: number): (content: string) => boolean {
  const expected = formatKzt(kzt).replace(/\s/g, " ");
  return (content) => content === expected;
}

function row(term: string): HTMLElement {
  const dt = screen.getByText((_, el) => el?.tagName === "DT" && el.textContent.startsWith(term));
  const parent = dt.parentElement;
  if (parent === null) throw new Error(`no row for ${term}`);
  return parent;
}

describe("CostBreakdown", () => {
  it("shows the monthly total as the primary number and every cost component", () => {
    render(<CostBreakdown cost={complete} />);
    expect(screen.getByTestId("monthly-total")).toHaveTextContent(/^280\s000\sKZT$/);
    expect(within(row("Rent")).getByText(amount(250_000))).toBeInTheDocument();
    expect(within(row("Utilities")).getByText(amount(30_000))).toBeInTheDocument();
    expect(within(row("Deposit")).getByText(amount(250_000))).toBeInTheDocument();
    // Commission amount is derived from the server's move-in figure, not recomputed client side.
    expect(within(row("Commission (50% of rent)")).getByText(amount(125_000))).toBeVisible();
    expect(screen.getByTestId("move-in")).toHaveTextContent(/^655\s000\sKZT$/);
  });

  it("does not flag a listing whose monthly total is complete", () => {
    render(<CostBreakdown cost={complete} />);
    expect(screen.queryByRole("note")).not.toBeInTheDocument();
    expect(screen.queryByText(/utilities unknown/i)).not.toBeInTheDocument();
  });

  it("flags unknown utilities visibly when monthly_total_complete is false", () => {
    const incomplete: Cost = {
      ...complete,
      utilities_kzt: null,
      monthly_total_kzt: 250_000,
      monthly_total_complete: false,
      move_in_kzt: 625_000,
    };
    render(<CostBreakdown cost={incomplete} />);
    expect(screen.getByRole("note")).toHaveTextContent(/utilities unknown/i);
    expect(screen.getByTestId("monthly-total")).toHaveTextContent(/250\s000\sKZT \+ utilities/);
    expect(within(row("Utilities")).getByText("Unknown")).toBeInTheDocument();
  });

  it("says utilities are included when they are part of the rent", () => {
    const included: Cost = {
      ...complete,
      utilities_included: true,
      utilities_kzt: null,
      monthly_total_kzt: 250_000,
      move_in_kzt: 625_000,
    };
    render(<CostBreakdown cost={included} />);
    expect(within(row("Utilities")).getByText("Included in rent")).toBeInTheDocument();
    expect(screen.queryByRole("note")).not.toBeInTheDocument();
  });
});
