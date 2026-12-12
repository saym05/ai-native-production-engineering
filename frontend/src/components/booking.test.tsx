import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import type { Deposit, PriceInsight, Reviews } from "../api/client";
import { DepositView } from "./Deposit";
import { PriceInsightView } from "./PriceInsight";
import { ReviewsView } from "./Reviews";

const deposit: Deposit = {
  sandbox: true,
  notice: "Sandbox: no money moves.",
  booking_id: 3,
  amount_kzt: 150000,
  state: "held",
  resolution: null,
  allowed_actions: ["release", "dispute"],
  events: [],
};

const reviews: Reviews = {
  booking_id: 3,
  mine: null,
  theirs: null,
  can_review: true,
  window_ends_at: "2030-01-15T10:00:00Z",
};

describe("DepositView", () => {
  it("says it is a sandbox before and after a deposit exists, and offers only allowed actions", async () => {
    const onAction = vi.fn();
    const { rerender } = render(
      <DepositView deposit={null} canStart onStart={vi.fn()} onAction={onAction} />,
    );
    expect(screen.getByText(/no money moves/i)).toBeInTheDocument();
    rerender(<DepositView deposit={deposit} canStart onStart={vi.fn()} onAction={onAction} />);
    expect(screen.getByText(/no money moves/i)).toBeInTheDocument();
    expect(screen.getAllByRole("button")).toHaveLength(2);
    await userEvent.click(screen.getByRole("button", { name: /open a dispute/i }));
    expect(onAction).toHaveBeenCalledWith("dispute");
  });
});

describe("ReviewsView", () => {
  it("explains that the other review is hidden and sends rating and text", async () => {
    const onSubmit = vi.fn();
    render(<ReviewsView reviews={reviews} onSubmit={onSubmit} />);
    expect(screen.getByText(/shown when both/i)).toBeInTheDocument();
    await userEvent.selectOptions(screen.getByLabelText("Rating"), "4");
    await userEvent.type(screen.getByLabelText(/your comment/i), "Fine");
    await userEvent.click(screen.getByRole("button", { name: /send review/i }));
    expect(onSubmit).toHaveBeenCalledWith(4, "Fine");
  });

  it("shows no form once the viewing was reviewed", () => {
    const mine = {
      author_side: "renter" as const,
      rating: 5,
      text: "Good",
      created_at: "2030-01-01T10:00:00Z",
    };
    render(<ReviewsView reviews={{ ...reviews, mine, can_review: false }} onSubmit={vi.fn()} />);
    expect(screen.queryByRole("button")).not.toBeInTheDocument();
    expect(screen.getByText("Good")).toBeInTheDocument();
  });
});

describe("PriceInsightView", () => {
  const none: PriceInsight = {
    status: "not_enough_data",
    scope: null,
    sample_size: 2,
    min_sample: 5,
    median_total_kzt: null,
    percentile: null,
    suggested_rent_min_kzt: null,
    suggested_rent_max_kzt: null,
  };

  it("says there is not enough data instead of a number", () => {
    render(<PriceInsightView insight={none} />);
    expect(screen.getByText(/not enough data/i)).toHaveTextContent("2");
  });

  it("shows the median and the sample size", () => {
    render(
      <PriceInsightView
        insight={{
          ...none,
          status: "ok",
          scope: "city",
          sample_size: 9,
          median_total_kzt: 220000,
          percentile: 40,
          suggested_rent_min_kzt: 190000,
          suggested_rent_max_kzt: 210000,
        }}
      />,
    );
    expect(screen.getByText(/9 active listings/)).toBeInTheDocument();
    expect(screen.getByText(/220\s000\sKZT/)).toBeInTheDocument();
    expect(screen.getByText(/40% of them are cheaper/)).toBeInTheDocument();
  });
});
