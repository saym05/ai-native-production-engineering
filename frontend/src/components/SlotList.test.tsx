import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import type { Slot } from "../api/client";
import { SLOT_TAKEN_MESSAGE } from "../pages/ListingPage";
import { SlotList } from "./SlotList";

const free: Slot = {
  id: 1,
  listing_id: 9,
  starts_at: "2030-01-10T10:00:00Z",
  ends_at: "2030-01-10T10:30:00Z",
  booked: false,
};
const taken: Slot = { ...free, id: 2, starts_at: "2030-01-10T11:00:00Z", booked: true };

describe("SlotList", () => {
  it("offers Book only for free slots and calls onBook with the slot id", async () => {
    const onBook = vi.fn();
    render(<SlotList slots={[free, taken]} onBook={onBook} />);
    const buttons = screen.getAllByRole("button", { name: /book viewing/i });
    expect(buttons).toHaveLength(1);
    expect(screen.getByText("Booked")).toBeInTheDocument();
    await userEvent.click(buttons[0] as HTMLElement);
    expect(onBook).toHaveBeenCalledWith(1);
  });

  it("shows the slot-taken message returned after a 409", () => {
    render(
      <SlotList
        slots={[{ ...free, booked: true }]}
        onBook={vi.fn()}
        messages={{ 1: { kind: "error", text: SLOT_TAKEN_MESSAGE } }}
      />,
    );
    expect(screen.getByRole("status")).toHaveTextContent("This slot was just taken");
  });

  it("renders no Book buttons for a read-only view and an empty state", () => {
    const { rerender } = render(<SlotList slots={[free]} />);
    expect(screen.queryByRole("button")).not.toBeInTheDocument();
    rerender(<SlotList slots={[]} />);
    expect(screen.getByText(/no upcoming viewing slots/i)).toBeInTheDocument();
  });
});
