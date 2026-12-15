import { act, fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { api } from "../api/client";
import { I18nProvider } from "../i18n/i18n";
import { CatalogAdvisor } from "./CatalogAdvisor";

let user: object | null = { id: 1 };
vi.mock("../auth", () => ({ useAuth: () => ({ user }) }));

const item = {
  id: 7,
  title: "Flat by the park",
  cost: { monthly_total_kzt: 210000, monthly_total_complete: false, move_in_kzt: 400000 },
};

function show(found: unknown, enabled = true) {
  vi.spyOn(api, "GET").mockResolvedValue({ data: { enabled } });
  const post = vi.spyOn(api, "POST").mockResolvedValue({ data: found, response: new Response() });
  render(
    <I18nProvider>
      <MemoryRouter>
        <CatalogAdvisor filters={{ city: "Astana", rooms: 1 }} />
      </MemoryRouter>
    </I18nProvider>,
  );
  return post;
}

async function ask() {
  const box = await screen.findByLabelText("Your question");
  fireEvent.change(box, { target: { value: "Which is cheapest?" } });
  fireEvent.submit(box);
}

describe("CatalogAdvisor", () => {
  beforeEach(() => {
    user = { id: 1 };
    localStorage.setItem("turaq.lang", "en");
  });
  afterEach(() => {
    vi.restoreAllMocks();
    localStorage.clear();
  });

  it("sends the search filters and links the listings the answer rests on", async () => {
    const post = show({ answer: "The park flat.", listings: [item], total: 3, demo: true });
    await ask();
    const link = await screen.findByRole("link", { name: "Flat by the park" });
    expect(link.getAttribute("href")).toBe("/listings/7");
    expect(screen.getByText(/1 of 3/).textContent).toContain("demonstration");
    expect(post.mock.calls[0]?.[1]).toMatchObject({ body: { city: "Astana", rooms: 1 } });
  });

  it("says when nothing matches", async () => {
    show({ answer: null, listings: [], total: 0, demo: false });
    await ask();
    expect(await screen.findByText(/Nothing in the catalogue matches/)).toBeTruthy();
  });

  it("leaves no panel behind when the advisor is switched off", async () => {
    show({}, false);
    // Let the status answer arrive and be rendered.
    await act(() => new Promise((resolve) => setTimeout(resolve, 0)));
    expect(screen.queryByRole("heading")).toBeNull();
  });

  it("asks an anonymous visitor to log in", async () => {
    user = null;
    show({});
    expect(await screen.findByRole("link", { name: "Log in" })).toBeTruthy();
  });
});
