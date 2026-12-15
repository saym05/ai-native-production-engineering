import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";
import { I18nProvider } from "../i18n/i18n";
import { Disclosure } from "../components/Disclosure";
import { cityCredits } from "../photos";
import { CreditsPage } from "./CreditsPage";

describe("photo credits", () => {
  it("names every author the licences require, with a link to the source", () => {
    render(
      <I18nProvider>
        <MemoryRouter>
          <CreditsPage />
        </MemoryRouter>
      </I18nProvider>,
    );
    const all = cityCredits();
    expect(all).toHaveLength(7);
    for (const { credit } of all) {
      expect(screen.getByText(credit.author)).toBeTruthy();
    }
    const links = screen.getAllByRole("link");
    expect(links.map((l) => l.getAttribute("href"))).toEqual(
      all.map((c) => c.credit.page),
    );
  });
});

describe("demo notice", () => {
  const view = (show: boolean) => (
    <I18nProvider>
      <Disclosure show={show} />
    </I18nProvider>
  );
  it("is one short line, shown only while invented listings are on screen", () => {
    const { container, rerender } = render(view(false));
    expect(container.textContent).toBe("");
    rerender(view(true));
    expect(container.querySelectorAll("p")).toHaveLength(1);
    expect(container.textContent.length).toBeLessThan(80);
  });
});
