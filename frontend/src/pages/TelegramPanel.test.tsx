import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { api } from "../api/client";
import { I18nProvider } from "../i18n/i18n";
import { TelegramPanel } from "./AlertsPage";

afterEach(() => {
  vi.restoreAllMocks();
  localStorage.clear();
});

function show(linked = false) {
  localStorage.setItem("turaq.lang", "en");
  render(<I18nProvider><TelegramPanel linked={linked} /></I18nProvider>);
}

it("opens the alerts bot and waits for server confirmation on return", async () => {
  const replace = vi.fn();
  vi.spyOn(window, "open").mockReturnValue({ location: { replace } } as unknown as Window);
  vi.spyOn(api, "POST").mockResolvedValue({ data: { code: "_test-code", instructions: "" }, response: new Response() });
  let linked = false;
  vi.spyOn(api, "GET").mockImplementation(() => Promise.resolve({
    data: { id: 1, email: "a@example.org", display_name: "A", role: "renter" as const, telegram_linked: linked },
    response: new Response(),
  }));
  show();
  fireEvent.click(screen.getByRole("button", { name: "Connect Telegram" }));
  await waitFor(() => { expect(replace).toHaveBeenCalledWith("https://t.me/turaqalertbot?start=_test-code"); });
  expect(screen.queryByText(/Telegram is connected/)).toBeNull();
  linked = true;
  fireEvent.focus(window);
  expect(await screen.findByText(/Telegram is connected/)).toBeDefined();
  expect(screen.queryByRole("link")).toBeNull();
});

it("offers a direct fallback link when a popup is blocked", async () => {
  vi.spyOn(window, "open").mockReturnValue(null);
  vi.spyOn(api, "POST").mockResolvedValue({ data: { code: "fresh", instructions: "" }, response: new Response() });
  vi.spyOn(api, "GET").mockRejectedValue(new Error("offline"));
  show();
  fireEvent.click(screen.getByRole("button", { name: "Connect Telegram" }));
  expect((await screen.findByRole("link")).getAttribute("href")).toBe("https://t.me/turaqalertbot?start=fresh");
});

it("does not generate a code for a connected account", () => {
  const create = vi.spyOn(api, "POST");
  show(true);
  expect(screen.queryByRole("button")).toBeNull();
  expect(create).not.toHaveBeenCalled();
});
