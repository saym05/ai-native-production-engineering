// Licensed photos (see assets/photos/CREDITS.md). Listings have no photos in the data
// model, so these illustrate the site and are always labelled as such, never as the flat.

const files = import.meta.glob<string>("./assets/photos/*.webp", {
  eager: true,
  query: "?url",
  import: "default",
});

export type Room = "building" | "living" | "kitchen" | "bedroom" | "studio";
export type Photo = { name: string; room: Room; src: string; srcSet: string };

function url(file: string): string {
  return files[`./assets/photos/${file}.webp`] ?? "";
}

function photo(name: string, room: Room): Photo {
  return {
    name,
    room,
    src: url(name),
    srcSet: `${url(`${name}-720`)} 720w, ${url(name)} 1400w`,
  };
}

function wide(name: string) {
  return {
    src: url(name),
    srcSet: `${url(`${name}-720`)} 720w, ${url(`${name}-1100`)} 1100w, ${url(`${name}-1400`)} 1400w, ${url(name)} 2000w`,
  };
}

export const CITY = wide("hero-city");
export const AERIAL = wide("hero-aerial");

const BUILDINGS = [1, 2, 3, 4, 5, 6, 7, 8].map((n) => photo(`facade-${n}`, "building"));

function pick<T>(list: readonly T[], n: number): T {
  const item = list[n % list.length];
  if (item === undefined) throw new Error("empty photo set");
  return item;
}

export type Credit = { author: string; license: string; page: string };
export type CityPhoto = {
  name: string;
  src: string;
  srcSet: string;
  /** Height of the subject, so a short banner keeps it in view. */
  focus?: string;
  credit?: Credit;
};
const CITY_FOCUS: Record<string, string> = {
  almaty: "45%",
  astana: "40%",
  shymkent: "25%",
  karaganda: "35%",
  aktobe: "25%",
  pavlodar: "45%",
  kaskelen: "55%",
};

// City photographs from Wikimedia Commons; their licences require the author to be shown.
const CITY_CREDITS: Record<string, Credit> = {
  almaty: { author: "Michael Grau", license: "CC BY-SA 3.0", page: "https://commons.wikimedia.org/wiki/File:TV-Turm_Almaty_-_3.jpg" },
  astana: { author: "Matti Blume", license: "CC BY-SA 4.0", page: "https://commons.wikimedia.org/wiki/File:Night_at_Esil_District,_Astana_(P1190721).jpg" },
  shymkent: { author: "TheGreatSteppe", license: "CC BY-SA 4.0", page: "https://commons.wikimedia.org/wiki/File:Russian-Drama-Theater-Shymkent-Kazakhstan.jpg" },
  karaganda: { author: "Nikolai Bulykin", license: "CC BY-SA 4.0", page: "https://commons.wikimedia.org/wiki/File:%D0%9A%D0%B0%D1%80%D0%B0%D0%B3%D0%B0%D0%BD%D0%B4%D0%B0,_%D0%BF%D1%80%D0%BE%D1%81%D0%BF%D0%B5%D0%BA%D1%82_%D0%91%D1%83%D1%85%D0%B0%D1%80-%D0%96%D1%8B%D1%80%D0%B0%D1%83_%D1%81%D0%B2%D0%B5%D1%80%D1%85%D1%83.jpg" },
  aktobe: { author: "Esetok", license: "CC BY-SA 4.0", page: "https://commons.wikimedia.org/wiki/File:Aktobe_Central_mosque_(exterior).jpg" },
  pavlodar: { author: "Djenalinov", license: "CC BY-SA 4.0", page: "https://commons.wikimedia.org/wiki/File:%D0%A0%D0%B5%D1%81%D0%BF%D1%83%D0%B1%D0%BB%D0%B8%D0%BA%D0%B0_%D0%9A%D0%B0%D0%B7%D0%B0%D1%85%D1%81%D1%82%D0%B0%D0%BD,_%D0%B3._%D0%9F%D0%B0%D0%B2%D0%BB%D0%BE%D0%B4%D0%B0%D1%80._%D0%92%D0%B8%D0%B4_%D0%BD%D0%B0_%D1%86%D0%B5%D0%BD%D1%82%D1%80%D0%B0%D0%BB%D1%8C%D0%BD%D1%8B%D0%B9_%D1%81%D0%BE%D0%B1%D0%BE%D1%80,_%D0%9A%D0%B0%D0%B7%D0%A2%D1%80%D0%B0%D0%BD%D1%81%D0%9E%D0%B9%D0%BB,_%D0%9A%D0%94%D0%A6_%D0%B8%D0%BC._%D0%95%D1%81%D1%82%D0%B0%D1%8F.JPG" },
  kaskelen: { author: "Almatrkh", license: "CC BY 4.0", page: "https://commons.wikimedia.org/wiki/File:Kaskelen_pointer.jpg" },
};

/** The authors the licences require to be named, one per city photograph. */
export function cityCredits(): { city: string; credit: Credit }[] {
  return Object.entries(CITY_CREDITS).map(([city, credit]) => ({ city, credit }));
}

/** The photograph behind a city's name; without a known city, a general residential building. */
export function cityPhoto(city: string): CityPhoto {
  const key = city.toLowerCase();
  const credit = CITY_CREDITS[key];
  if (credit === undefined) {
    const any = photo("facade-4", "building");
    return { name: any.name, src: any.src, srcSet: any.srcSet };
  }
  return {
    name: `city-${key}`,
    ...wide(`city-${key}`),
    focus: `50% ${CITY_FOCUS[key] ?? "50%"}`,
    credit,
  };
}

/** Fetch every city photograph ahead of a change of city. */
export function preloadCities(): void {
  for (const key of Object.keys(CITY_CREDITS)) {
    const next = cityPhoto(key);
    const image = new Image();
    image.sizes = "100vw";
    image.srcset = next.srcSet;
  }
}

/** Numbers of the files in each set, from the plainest interiors to the most expensive looking. */
const SETS = {
  living: [[3, 4, 5, 6], [1, 2, 7, 8, 9, 10], [11, 12, 13, 14, 15]],
  bedroom: [[3, 4, 5, 6], [1, 7, 8, 9], [2, 10, 11, 12]],
  kitchen: [[3, 4, 5, 6], [1, 7, 8, 9, 10], [2, 11, 12, 13]],
  studio: [[1, 2, 3, 4, 5], [3, 4, 5], [3, 4, 5]],
} as const;

function tierOf(monthlyTotal: number): 0 | 1 | 2 {
  if (monthlyTotal < 180_000) return 0;
  return monthlyTotal < 380_000 ? 1 : 2;
}

const ROOMS = ["living", "bedroom", "kitchen"] as const;

/**
 * The same listing always gets the same pictures, chosen to suit its size and price: the cover,
 * two more rooms, then a building.
 */
export function photosFor(listing: {
  id: number;
  rooms: number;
  cost: { monthly_total_kzt: number };
}): Photo[] {
  const { id } = listing;
  const tier = tierOf(listing.cost.monthly_total_kzt);
  const room = (kind: keyof typeof SETS, n: number) =>
    photo(`${kind}-${String(pick(SETS[kind][tier], n))}`, kind);
  const turn = Math.floor(id / 3);
  // A studio is one room: its cover may also be a living room or bedroom of the same price tier,
  // so a list of studios does not repeat three pictures.
  const single = (["studio", "living", "bedroom"] as const).flatMap((kind) =>
    SETS[kind][tier].map((n) => ({ kind, n })),
  );
  const { kind: cover, n } =
    listing.rooms === 0
      ? pick(single, id)
      : { kind: pick(ROOMS, id), n: pick(SETS[pick(ROOMS, id)][tier], turn) };
  const rest = ROOMS.filter((kind) => kind !== cover).slice(0, 2);
  return [
    photo(`${cover}-${String(n)}`, cover),
    ...rest.map((kind, i) => room(kind, id + i)),
    pick(BUILDINGS, id),
  ];
}

/** One building picture per position, for tiles that stand side by side. */
export function buildingPhoto(position: number): Photo {
  return pick(BUILDINGS, position);
}
