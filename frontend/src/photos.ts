// Licensed stock photos (see assets/photos/CREDITS.md). Listings have no photos in the data
// model, so these illustrate the site and are always labelled as such, never as the flat.

const files = import.meta.glob<string>("./assets/photos/*.webp", {
  eager: true,
  query: "?url",
  import: "default",
});

export type Room = "building" | "living" | "kitchen" | "bedroom";
export type Photo = { name: string; room: Room; src: string; srcSet: string };

function url(file: string): string {
  return files[`./assets/photos/${file}.webp`] ?? "";
}

function photo(name: string, room: Room): Photo {
  return { name, room, src: url(name), srcSet: `${url(`${name}-720`)} 720w, ${url(name)} 1400w` };
}

function wide(name: string) {
  return {
    src: url(name),
    srcSet: `${url(`${name}-720`)} 720w, ${url(`${name}-1100`)} 1100w, ${url(`${name}-1400`)} 1400w, ${url(name)} 2000w`,
  };
}

export const CITY = wide("hero-city");
export const AERIAL = wide("hero-aerial");

const BUILDINGS = [1, 2, 3].map((n) => photo(`facade-${n}`, "building"));
const LIVING = [1, 2, 3].map((n) => photo(`living-${n}`, "living"));
const KITCHENS = [1, 2, 3].map((n) => photo(`kitchen-${n}`, "kitchen"));
const BEDROOMS = [1, 2, 3].map((n) => photo(`bedroom-${n}`, "bedroom"));

function pick(list: Photo[], n: number): Photo {
  const item = list[n % list.length];
  if (item === undefined) throw new Error("empty photo set");
  return item;
}

/** The home hero: the warmest interior in the licensed set. */
export const HERO = photo("kitchen-2", "kitchen");

const SETS = [LIVING, BEDROOMS, KITCHENS, BUILDINGS];

/**
 * The same listing always gets the same pictures. The shift by id / 4 keeps every fourth id (one
 * district in the demo data) from landing on the same room; the set adds the other three rooms.
 */
export function photosFor(id: number): Photo[] {
  const set = (id + Math.floor(id / 4)) % SETS.length;
  const variant = id % 3;
  const at = (i: number) => pick(SETS[i % SETS.length] ?? LIVING, variant);
  return [at(set), at(set + 1), at(set + 2), at(set + 3)];
}

/** One building picture per position, for tiles that stand side by side. */
export function buildingPhoto(position: number): Photo {
  return pick(BUILDINGS, position);
}
