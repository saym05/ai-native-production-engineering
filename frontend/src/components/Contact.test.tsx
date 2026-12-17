import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import { api } from "../api/client";
import { en, kk, ru } from "../i18n/messages";
import { ContactEditor, ContactSection } from "./Contact";

function answer(method: "GET" | "PUT", data: unknown) {
  return vi
    .spyOn(api, method)
    .mockResolvedValue({ data, response: new Response() });
}

function show(signedIn = true) {
  render(
    <MemoryRouter>
      <ContactSection listingId={7} signedIn={signedIn} />
    </MemoryRouter>,
  );
}

afterEach(() => {
  vi.restoreAllMocks();
});

describe("ContactSection", () => {
  it("asks a signed-out visitor to log in and requests nothing", () => {
    const get = answer("GET", {});
    show(false);
    expect(screen.getByRole("link")).toHaveAttribute("href", "/login");
    expect(screen.queryByRole("button")).not.toBeInTheDocument();
    expect(get).not.toHaveBeenCalled();
  });

  it("fetches the number only after Show contact is pressed, then offers call and copy", async () => {
    const user = userEvent.setup();
    const write = vi.spyOn(navigator.clipboard, "writeText");
    const get = answer("GET", {
      available: true,
      demo: false,
      name: "Aigerim",
      phone: "+77011234567",
    });
    show();
    expect(get).not.toHaveBeenCalled();
    await user.click(screen.getByRole("button", { name: en["contact.show"] }));
    expect(await screen.findByText("Aigerim")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "+7 701 123 45 67" })).toHaveAttribute(
      "href",
      "tel:+77011234567",
    );
    await user.click(screen.getByRole("button", { name: en["contact.copy"] }));
    expect(write).toHaveBeenCalledWith("+77011234567");
    expect(await screen.findByText(en["contact.copied"])).toBeInTheDocument();
  });

  it("labels a demonstration placeholder and does not make it dialable", async () => {
    answer("GET", { available: true, demo: true, phone: "+7 000 000 00 00" });
    show();
    await userEvent.click(screen.getByRole("button", { name: en["contact.show"] }));
    expect(await screen.findByText(en["contact.demoNote"])).toBeInTheDocument();
    expect(screen.getByText("+7 000 000 00 00")).toBeInTheDocument();
    expect(document.querySelector('a[href^="tel:"]')).toBeNull();
  });

  it("shows no number when the lister published none", async () => {
    answer("GET", { available: false, demo: false });
    show();
    await userEvent.click(screen.getByRole("button", { name: en["contact.show"] }));
    expect(await screen.findByText(en["contact.none"])).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: en["contact.copy"] })).not.toBeInTheDocument();
  });

  it("says so when the request fails", async () => {
    vi.spyOn(api, "GET").mockRejectedValue(new TypeError("offline"));
    show();
    await userEvent.click(screen.getByRole("button", { name: en["contact.show"] }));
    expect(await screen.findByRole("alert")).toHaveTextContent(en["contact.failed"]);
  });

  it("has every contact string in English, Russian and Kazakh", () => {
    const keys = Object.keys(en).filter((k) => k.startsWith("contact.")) as (keyof typeof en)[];
    expect(keys.length).toBeGreaterThan(15);
    for (const key of keys) {
      expect(ru[key]).not.toBe(en[key]);
      expect(kk[key]).not.toBe(en[key]);
    }
  });
});

describe("ContactEditor", () => {
  it("does not publish anything until the lister confirms they may", async () => {
    answer("GET", { available: false, demo: false });
    const put = answer("PUT", { available: true, demo: false, name: "Dana", phone: "+77011234567" });
    render(<ContactEditor listingId={7} />);
    await userEvent.type(await screen.findByLabelText(en["contact.form.name"]), "Dana");
    await userEvent.type(screen.getByLabelText(en["contact.form.phone"]), "+77011234567");
    await userEvent.click(screen.getByRole("button", { name: en["contact.form.save"] }));
    expect(put).not.toHaveBeenCalled();
    await userEvent.click(screen.getByRole("checkbox"));
    await userEvent.click(screen.getByRole("button", { name: en["contact.form.save"] }));
    expect(put).toHaveBeenCalledOnce();
    expect(await screen.findByText(en["contact.form.saved"])).toBeInTheDocument();
  });
});
