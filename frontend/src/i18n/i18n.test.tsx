import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it } from "vitest";
import { LanguageSwitcher } from "../components/LanguageSwitcher";
import { apiError } from "./errors";
import { detectLang, I18nProvider, LANG_STORAGE_KEY, plural, translator, useI18n } from "./i18n";
import { en, kk, ru } from "./messages";

afterEach(() => {
  localStorage.clear();
});

describe("dictionaries", () => {
  it("have no empty strings and keep the same placeholders in every language", () => {
    const placeholders = (s: string) => (s.match(/\{\w+\}/g) ?? []).sort().join();
    for (const [key, english] of Object.entries(en)) {
      for (const dictionary of [ru, kk]) {
        const value = dictionary[key as keyof typeof en];
        expect(value.trim(), key).not.toBe("");
        expect(placeholders(value), key).toBe(placeholders(english));
      }
    }
  });
});

describe("plural", () => {
  it("follows Russian plural rules", () => {
    expect([1, 2, 5, 21].map((n) => plural("ru", "rooms", n))).toEqual([
      "1 комната",
      "2 комнаты",
      "5 комнат",
      "21 комната",
    ]);
    expect(plural("en", "found", 1)).toBe("1 listing found");
    expect(plural("kk", "found", 3)).toBe("3 хабарландыру табылды");
  });
});

describe("detectLang", () => {
  it("prefers the stored choice, then the browser, then Russian", () => {
    expect(detectLang("kk", ["en-US"])).toBe("kk");
    expect(detectLang(null, ["de-DE", "en-US"])).toBe("en");
    expect(detectLang("xx", ["de-DE"])).toBe("ru");
  });
});

describe("apiError", () => {
  it("translates known server details and validation fields, and hides unknown ones", () => {
    const t = translator("ru");
    expect(apiError(t, { detail: "Email already registered" })).toBe(ru["error.emailTaken"]);
    const invalid = { detail: [{ loc: ["body", "rent_kzt"], msg: "x" }] };
    expect(apiError(t, invalid, "error.generic", { rent_kzt: "form.rent" })).toContain(
      ru["form.rent"],
    );
    expect(apiError(t, { detail: "stack trace here" })).toBe(ru["error.generic"]);
  });
});

function Probe() {
  return <p>{useI18n().t("search.title")}</p>;
}

describe("language switcher", () => {
  it("switches the text, sets <html lang> and persists the choice", async () => {
    localStorage.setItem(LANG_STORAGE_KEY, "en");
    const view = render(
      <I18nProvider>
        <LanguageSwitcher />
        <Probe />
      </I18nProvider>,
    );
    await userEvent.click(screen.getByRole("button", { name: "Қазақша" }));
    expect(screen.getByText(kk["search.title"])).toBeInTheDocument();
    expect(document.documentElement.lang).toBe("kk");
    expect(screen.getByRole("button", { name: "Қазақша" })).toHaveAttribute("aria-pressed", "true");

    view.unmount();
    render(
      <I18nProvider>
        <Probe />
      </I18nProvider>,
    );
    expect(screen.getByText(kk["search.title"])).toBeInTheDocument();
  });
});
