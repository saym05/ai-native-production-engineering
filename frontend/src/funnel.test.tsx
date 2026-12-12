import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { Listing } from "./api/client";
import { api } from "./api/client";
import { ShareButton } from "./components/ShareButton";
import { captureUtm, shareLink, track, trackLanding } from "./funnel";

const post = vi.spyOn(api, "POST");

function sent(): unknown[] {
  const calls: [string, { body: unknown }][] = post.mock.calls;
  return calls.map(([, init]) => init.body);
}

beforeEach(() => {
  post.mockReset();
  post.mockResolvedValue({ response: new Response(null, { status: 204 }) });
});

afterEach(() => {
  localStorage.clear();
  sessionStorage.clear();
  Reflect.deleteProperty(navigator, "doNotTrack");
  window.history.replaceState(null, "", "/");
});

const direct = { utm_source: "direct", utm_medium: "none", utm_campaign: "none" };

describe("UTM capture", () => {
  it("keeps allow-listed tags for the tab and cleans the address bar", () => {
    window.history.replaceState(
      null,
      "",
      "/listings/5?utm_source=share&utm_medium=someone%40example.com&city=Almaty",
    );
    captureUtm();
    expect(window.location.search).toBe("?city=Almaty");
    track("detail");
    expect(sent()).toEqual([
      { event: "detail", utm_source: "share", utm_medium: "other", utm_campaign: "none" },
    ]);
  });
});

describe("track", () => {
  it("sends each step once per tab session", () => {
    track("search");
    track("search");
    expect(sent()).toEqual([{ event: "search", ...direct }]);
  });

  it("sends and stores nothing when the browser asks not to be tracked", () => {
    Object.defineProperty(navigator, "doNotTrack", { value: "1", configurable: true });
    track("search");
    trackLanding();
    expect(sent()).toEqual([]);
    expect(localStorage.length + sessionStorage.length).toBe(0);
  });
});

describe("trackLanding", () => {
  const day = (n: number) => new Date(Date.UTC(2026, 11, n, 12));
  const events = () => sent().map((b) => (b as { event: string }).event);

  it("counts a first visit, then one return 7 to 13 days later", () => {
    trackLanding(day(1));
    expect(events()).toEqual(["visit", "first_visit"]);
    post.mockClear();
    sessionStorage.clear();
    trackLanding(day(4));
    expect(events()).toEqual(["visit"]);
    post.mockClear();
    sessionStorage.clear();
    trackLanding(day(9));
    expect(sent()).toContainEqual({ event: "return_d7", cohort: "2026-12-01", ...direct });
    post.mockClear();
    sessionStorage.clear();
    trackLanding(day(10));
    expect(events()).toEqual(["visit"]);
  });
});

const listing = {
  id: 7,
  title: "Demo listing: studio",
  cost: { monthly_total_kzt: 200_000, monthly_total_complete: false, move_in_kzt: 250_000 },
} as Listing;

describe("sharing", () => {
  it("tags the public link", () => {
    const url = new URL(shareLink(7, "copy"));
    expect(url.pathname).toBe("/listings/7");
    expect(Object.fromEntries(url.searchParams)).toEqual({
      utm_source: "share",
      utm_medium: "copy",
      utm_campaign: "listing_cost",
    });
  });

  it("copies the monthly total with the link and records the share", async () => {
    const user = userEvent.setup(); // installs a clipboard in jsdom
    render(<ShareButton listing={listing} />);
    await user.click(screen.getByRole("button", { name: "Share the monthly cost" }));
    const copied = (await navigator.clipboard.readText()).replace(/\s/g, " ");
    expect(copied).toContain("200 000 KZT + utilities per month");
    expect(copied).toContain("utm_source=share");
    expect(screen.getByRole("status")).toHaveTextContent("Copied");
    expect(sent()).toEqual([{ event: "share", ...direct }]);
  });
});
