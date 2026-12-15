import { describe, expect, it } from "vitest";
import { photosFor } from "./photos";

const studio = (id: number, total: number) =>
  photosFor({ id, rooms: 0, cost: { monthly_total_kzt: total } });

describe("studio photographs", () => {
  it.each([120_000, 240_000, 500_000])(
    "gives a dozen studios at %i KZT different covers",
    (total) => {
      const covers = Array.from({ length: 12 }, (_, id) => studio(id, total)[0]?.src);
      expect(new Set(covers).size).toBe(12);
    },
  );

  it("never shows the same picture twice in one gallery", () => {
    for (let id = 0; id < 40; id += 1) {
      const gallery = studio(id, 120_000).map((photo) => photo.src);
      expect(new Set(gallery).size).toBe(gallery.length);
    }
  });
});
