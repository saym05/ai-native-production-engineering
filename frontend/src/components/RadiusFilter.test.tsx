import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { I18nProvider } from "../i18n/i18n";
import { project, RadiusFilter, readArea } from "./RadiusFilter";

afterEach(() => {
  vi.unstubAllGlobals();
  localStorage.clear();
});

it("accepts a complete selection and rejects broken links", () => {
  const query = new URLSearchParams("near_lat=43.238&near_lng=76.889&radius_km=0.5");
  expect(readArea(query)).toEqual({ near_lat:43.238, near_lng:76.889, radius_km:0.5 });
  for (const value of ["", "NaN", "-1", "51"]) {
    query.set("radius_km", value);
    expect(readArea(query)).toBeUndefined();
  }
  query.set("radius_km", "3");
  query.delete("near_lng");
  expect(readArea(query)).toBeUndefined();
  query.set("near_lng","181");
  expect(readArea(query)).toBeUndefined();
});

it("projects the equator and prime meridian to the world centre", () => {
  expect(project(0, 0, 12)).toEqual({ x:524288, y:524288, size:1048576 });
});

it("sets an area with keyboard controls, keeps it when collapsed and clears it", () => {
  localStorage.setItem("turaq.lang","en");
  vi.stubGlobal("ResizeObserver", class { observe() {} disconnect() {} });
  const { container } = render(<I18nProvider><form><RadiusFilter city="Astana" /></form></I18nProvider>);
  const form = container.querySelector("form");
  if (!form) throw new Error("Expected search form");
  const values = () => new FormData(form);
  expect(values().has("near_lat")).toBe(false);
  fireEvent.click(screen.getByText("Search on map"));
  fireEvent.click(screen.getByText("2 km"));
  expect(values().get("near_lat")).toBe("51.128000");
  expect(values().get("near_lng")).toBe("71.430000");
  fireEvent.keyDown(screen.getByRole("group"), {key:"ArrowRight"});
  expect(Number(values().get("near_lng"))).toBeGreaterThan(71.43);
  fireEvent.click(screen.getByText(/Hide map/));
  expect(values().get("radius_km")).toBe("2");
  fireEvent.click(screen.getByText("Clear area"));
  expect(values().has("near_lat")).toBe(false);
});
