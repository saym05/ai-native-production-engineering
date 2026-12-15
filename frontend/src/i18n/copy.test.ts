import { describe, expect, it } from "vitest";
import { en, kk, ru, type Key } from "./messages";

// Words that are the same in every language.
const SAME_IS_FINE = new Set<Key>(["auth.email"]);

describe("translations", () => {
  const keys = Object.keys(en) as Key[];

  it.each([
    ["ru", ru],
    ["kk", kk],
  ])("%s has every message, none empty or left in English", (_lang, table) => {
    expect(Object.keys(table).sort()).toEqual([...keys].sort());
    expect(keys.filter((key) => table[key].trim() === "")).toEqual([]);
    expect(
      keys.filter(
        (key) => !SAME_IS_FINE.has(key) && table[key] === en[key] && /[a-z]{3}/i.test(en[key]),
      ),
    ).toEqual([]);
  });
});
