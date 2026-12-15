import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";
import type { Listing } from "../api/client";
import { ListingCard } from "./ListingCard";

const listing: Listing = {
  id: 7,
  owner_id: 1,
  title: "Demo listing: 1-room near KBTU",
  description: "",
  city: "Almaty",
  district: "Almaly",
  address: "Tole bi 59",
  lat: null,
  lng: null,
  rooms: 1,
  area_m2: 38,
  available_from: null,
  status: "active",
  demo: false,
  distance_km: null,
  created_at: "2026-12-01T00:00:00Z",
  updated_at: "2026-12-01T00:00:00Z",
  cost: {
    rent_kzt: 200_000,
    utilities_included: false,
    utilities_kzt: null,
    monthly_total_kzt: 200_000,
    monthly_total_complete: false,
    deposit_kzt: 0,
    commission_pct: 0,
    move_in_kzt: 200_000,
  },
};

describe("ListingCard", () => {
  it("links to the detail page and leads with the flagged monthly total", () => {
    render(
      <MemoryRouter>
        <ListingCard listing={listing} />
      </MemoryRouter>,
    );
    const link = screen.getByRole("link", { name: listing.title });
    expect(link).toHaveAttribute("href", "/listings/7");
    expect(screen.getByText(/Almaty, Almaly · 1 room · 38 m²/)).toBeInTheDocument();
    expect(screen.getByTestId("monthly-total")).toHaveTextContent(/200\s000\sKZT \+ utilities/);
    expect(screen.getByRole("note")).toHaveTextContent(/utilities unknown/i);
  });
});
