// Cities and their districts come from the API (GET /api/v1/locations), loaded once at start.
import { useSyncExternalStore } from "react";
import { api } from "./api/client";
import type { components } from "./api/schema";
import type { Lang } from "./i18n/i18n";

export type City = components["schemas"]["CityOut"];

let cities: City[] = [];
const listeners = new Set<() => void>();

export function setLocations(next: City[]): void {
  cities = next;
  listeners.forEach((listener) => {
    listener();
  });
}

/** Until the list arrives, pages show the stored names; a failed load leaves them that way. */
export function loadLocations(): void {
  void api
    .GET("/api/v1/locations")
    .then(({ data }) => {
      if (data !== undefined) setLocations(data);
    })
    .catch(() => undefined);
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

export function useLocations(): City[] {
  return useSyncExternalStore(subscribe, () => cities);
}

type Named = { key: string; ru: string; kk: string };

export function nameIn(place: Named, lang: Lang): string {
  return lang === "en" ? place.key : place[lang];
}

export function findCity(all: City[], key: string): City | undefined {
  return all.find((c) => c.key.toLowerCase() === key.toLowerCase());
}

export function cityName(all: City[], city: string, lang: Lang): string {
  const found = findCity(all, city);
  return found ? nameIn(found, lang) : city;
}

/** Listers can type any district, so an unknown one is shown as written. */
export function districtName(all: City[], city: string, district: string, lang: Lang): string {
  const found = findCity(all, city)?.areas.find(
    (a) => a.key.toLowerCase() === district.toLowerCase(),
  );
  return found ? nameIn(found, lang) : district;
}

/** What someone typed, in any language, back to the stored key; unknown text stays as typed. */
export function areaKey(all: City[], city: string, typed: string): string {
  const wanted = typed.trim().toLowerCase();
  const found = findCity(all, city)?.areas.find((a) =>
    [a.key, a.ru, a.kk].some((name) => name.toLowerCase() === wanted),
  );
  return found ? found.key : typed.trim();
}
