import { fireEvent, render, screen } from "@testing-library/react";
import { act } from "react";
import { expect, test } from "vitest";
import { areaKey, setLocations, type City } from "../locations";
import { PlaceFields } from "./PlaceFields";

const CITIES: City[] = [
  {
    key: "Almaty",
    ru: "Алматы",
    kk: "Алматы",
    area_kind: "district",
    areas: [{ key: "Medeu", ru: "Медеуский", kk: "Медеу" }],
  },
  {
    key: "Pavlodar",
    ru: "Павлодар",
    kk: "Павлодар",
    area_kind: "area",
    areas: [{ key: "Dachny", ru: "Дачный", kk: "Дачный" }],
  },
];

test("a district that does not exist in the new city is cleared, and the label follows the city", () => {
  act(() => {
    setLocations(CITIES);
  });
  render(<PlaceFields anyCity city="Almaty" district="Medeu" />);
  expect(screen.getByLabelText("District")).toHaveValue("Medeu");

  fireEvent.change(screen.getByLabelText("City"), { target: { value: "Pavlodar" } });

  expect(screen.getByLabelText("Neighbourhood")).toHaveValue("");
});

test("a district typed in any language is sent as its key, other text as typed", () => {
  expect(areaKey(CITIES, "Almaty", " медеуский ")).toBe("Medeu");
  expect(areaKey(CITIES, "Almaty", "Demo district")).toBe("Demo district");
  expect(areaKey(CITIES, "", "Медеу")).toBe("Медеу");
});
