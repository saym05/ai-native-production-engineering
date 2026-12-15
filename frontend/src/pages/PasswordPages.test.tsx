import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { api } from "../api/client";
import { I18nProvider } from "../i18n/i18n";
import { ForgotPasswordPage, ResetPasswordPage } from "./PasswordPages";

const logout = vi.fn();
vi.mock("../auth", () => ({ useAuth: () => ({ logout }) }));

function show(page: React.ReactNode) {
  render(
    <I18nProvider>
      <MemoryRouter>{page}</MemoryRouter>
    </I18nProvider>,
  );
}

function type(label: RegExp, value: string) {
  fireEvent.change(screen.getByLabelText(label), { target: { value } });
}

function answer(status: number, error?: unknown) {
  return vi
    .spyOn(api, "POST")
    .mockResolvedValue({ error, response: new Response(null, { status }) });
}

describe("password recovery pages", () => {
  beforeEach(() => {
    localStorage.setItem("turaq.lang", "en");
    window.history.replaceState(null, "", "/reset-password#token=abc123");
  });
  afterEach(() => {
    vi.restoreAllMocks();
    localStorage.clear();
  });

  it("says the same after any address is submitted", async () => {
    const post = answer(202);
    show(<ForgotPasswordPage />);
    type(/email/i, "a@example.com");
    fireEvent.submit(screen.getByLabelText(/email/i));
    expect((await screen.findByRole("status")).textContent).toContain("If an account exists");
    expect(post).toHaveBeenCalledOnce();
  });

  it("takes the token out of the address bar and refuses two different passwords", () => {
    const post = answer(204);
    show(<ResetPasswordPage />);
    expect(window.location.hash).toBe("");
    type(/^new password/i, "first-password");
    type(/repeat/i, "other-password");
    fireEvent.submit(screen.getByLabelText(/repeat/i));
    expect(screen.getByRole("alert").textContent).toContain("do not match");
    expect(post).not.toHaveBeenCalled();
  });

  it("sends the token with the new password", async () => {
    const post = answer(204);
    show(<ResetPasswordPage />);
    type(/^new password/i, "first-password");
    type(/repeat/i, "first-password");
    fireEvent.submit(screen.getByLabelText(/repeat/i));
    expect((await screen.findByRole("status")).textContent).toContain("Password changed");
    expect(post).toHaveBeenCalledWith("/api/v1/auth/password-reset/confirm", {
      body: { token: "abc123", password: "first-password" },
    });
    expect(logout).toHaveBeenCalled();
  });

  it("explains a used or expired link", async () => {
    answer(400, { detail: "This link is invalid or has expired" });
    show(<ResetPasswordPage />);
    type(/^new password/i, "first-password");
    type(/repeat/i, "first-password");
    fireEvent.submit(screen.getByLabelText(/repeat/i));
    expect((await screen.findByRole("alert")).textContent).toContain("invalid or has expired");
  });
});
