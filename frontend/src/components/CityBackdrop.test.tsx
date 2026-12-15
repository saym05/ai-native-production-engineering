import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { I18nProvider } from "../i18n/i18n";
import { CityBackdrop } from "./CityBackdrop";

function view(city: string) {
  return (
    <I18nProvider>
      <CityBackdrop city={city} />
    </I18nProvider>
  );
}

describe("CityBackdrop", () => {
  it("puts nothing on top of the photograph; the credit lives on the credits page", () => {
    const { container, rerender } = render(view("Astana"));
    expect(screen.queryByRole("link")).toBeNull();
    expect(container.querySelector(".photo-credit")).toBeNull();
    rerender(view(""));
    expect(screen.queryByRole("link")).toBeNull();
  });

  it("fades the new city in over the old one once it has loaded", () => {
    const { container, rerender } = render(view("Almaty"));
    rerender(view("Astana"));
    rerender(view("Almaty"));
    const images = container.querySelectorAll("img");
    expect(images).toHaveLength(3);
    const newest = images[2];
    expect(newest?.className).toContain("city-in");
    if (newest) fireEvent.load(newest);
    expect(newest?.dataset.loaded).toBe("1");
  });
});
