import { expect, test } from "@playwright/test";
import { prepare, seed, settled } from "./seed";

// The card with the listing count sits beside the headline on wide screens and under it on narrow
// ones. It must never cover the words, in any language.
test("the home headline is never covered by the listing card", async ({
  browser,
  playwright,
  baseURL,
}) => {
  const request = await playwright.request.newContext({ baseURL });
  await seed(request, "Demo district");
  await request.dispose();

  for (const lang of ["en", "ru", "kk"]) {
    const context = await browser.newContext({ reducedMotion: "reduce" });
    const page = await context.newPage();
    await prepare(page, lang);
    await page.goto("/");
    await settled(page);
    for (const width of [
      390, 768, 820, 900, 960, 1060, 1100, 1120, 1280, 1440,
    ]) {
      await page.setViewportSize({ width, height: 900 });
      const covered = await page.evaluate(() => {
        const find = (selector: string): Element => {
          const element = document.querySelector(selector);
          if (!element) throw new Error(`missing ${selector}`);
          return element;
        };
        const card = find(".hero-card").getBoundingClientRect();
        return [".hero-word", ".hero-sub"].filter((selector) => {
          const range = document.createRange();
          range.selectNodeContents(find(selector));
          return [...range.getClientRects()].some(
            (text) =>
              text.right > card.left + 1 &&
              text.left < card.right - 1 &&
              // Line boxes are taller than the letters in them.
              text.bottom - text.height * 0.15 > card.top + 1 &&
              text.top + text.height * 0.15 < card.bottom - 1,
          );
        });
      });
      expect(covered, `${lang} at ${width}px`).toEqual([]);
    }
    await context.close();
  }
});

// The menu is either shown or behind its button. Playwright counts a transparent element as
// visible, so the opacity is checked too.
test("the header navigation can be seen at every width", async ({ page }) => {
  await prepare(page, "en");
  await page.goto("/");
  await settled(page);
  for (const width of [390, 768, 960, 961, 1000, 1100, 1101, 1280]) {
    await page.setViewportSize({ width, height: 800 });
    const toggle = page.locator(".menu-toggle");
    if (await toggle.isVisible()) continue;
    await expect(
      page.locator(".site-menu"),
      `menu at ${width}px`,
    ).toBeVisible();
    await expect(page.locator(".site-menu"), `menu at ${width}px`).toHaveCSS(
      "opacity",
      "1",
    );
  }
});

/** Words in headings that the browser had to cut in two because the line was too short. */
function splitWords(page: import("@playwright/test").Page): Promise<string[]> {
  return page.evaluate(() => {
    const split: string[] = [];
    for (const heading of document.querySelectorAll("main h1, main h2")) {
      const walker = document.createTreeWalker(heading, NodeFilter.SHOW_TEXT);
      for (let node; (node = walker.nextNode()); ) {
        for (const word of (node.textContent ?? "").matchAll(/\p{L}{3,}/gu)) {
          const range = document.createRange();
          range.setStart(node, word.index);
          range.setEnd(node, word.index + word[0].length);
          const lines = new Set([...range.getClientRects()].map((r) => Math.round(r.top)));
          if (lines.size > 1) split.push(word[0]);
        }
      }
    }
    return split;
  });
}

test("headings never break in the middle of a word", async ({
  browser,
  playwright,
  baseURL,
}) => {
  // The home page names its districts only when the listings cover at least two.
  const request = await playwright.request.newContext({ baseURL });
  const data = await seed(request, "Demo district");
  const second = await request.post("/api/v1/listings", {
    headers: { Authorization: `Bearer ${data.listerToken}` },
    data: {
      title: "Demo listing: studio in a second district",
      rooms: 0,
      area_m2: 26,
      rent_kzt: 150_000,
      utilities_kzt: 15_000,
      description: "Demo data for testing. This flat does not exist.",
      city: "Almaty",
      district: "Second demo district",
      address: "Demo street 2 (not a real address)",
      deposit_kzt: 150_000,
      commission_pct: 0,
    },
  });
  expect(second.status()).toBe(201);
  await request.dispose();

  for (const lang of ["en", "ru", "kk"]) {
    const context = await browser.newContext({ reducedMotion: "reduce" });
    const page = await context.newPage();
    await prepare(page, lang);
    for (const path of ["/", "/login", "/forgot-password", "/reset-password", "/register"]) {
      await page.goto(path);
      await settled(page);
      for (const width of [320, 390, 768, 1440]) {
        await page.setViewportSize({ width, height: 800 });
        expect(await splitWords(page), `${lang} ${path} at ${width}px`).toEqual([]);
      }
    }
    await context.close();
  }
});

test("a monthly total with unknown utilities fits a 320px screen", async ({
  page,
  playwright,
  baseURL,
}) => {
  const request = await playwright.request.newContext({ baseURL });
  const data = await seed(request, "Demo district");
  const created = await request.post("/api/v1/listings", {
    headers: { Authorization: `Bearer ${data.listerToken}` },
    data: {
      title: "Demo listing: 2-room flat, utilities not stated",
      rooms: 2,
      area_m2: 54,
      rent_kzt: 215_000,
      utilities_kzt: null,
      description: "Demo data for testing. This flat does not exist.",
      city: "Almaty",
      district: "Demo district",
      address: "Demo street 1 (not a real address)",
      deposit_kzt: 215_000,
      commission_pct: 50,
    },
  });
  expect(created.status()).toBe(201);
  const { id } = (await created.json()) as { id: number };
  await request.dispose();

  await page.setViewportSize({ width: 320, height: 700 });
  for (const lang of ["en", "ru", "kk"]) {
    await prepare(page, lang);
    await page.goto(`/listings/${id}`);
    await settled(page);
    const extra = await page.evaluate(
      () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
    );
    expect(extra, lang).toBeLessThanOrEqual(0);
    // The "+ utilities" note moves to the next line as a whole, never leaving the plus behind.
    const noteLines = await page.evaluate(() => {
      const node = [...document.querySelectorAll(".fact-total dd")]
        .flatMap((dd) => {
          const walker = document.createTreeWalker(dd, NodeFilter.SHOW_TEXT);
          const texts: Node[] = [];
          for (let text; (text = walker.nextNode()); ) texts.push(text);
          return texts;
        })
        .find((text) => text.textContent?.includes("+"));
      if (!node?.textContent) return 0;
      const range = document.createRange();
      range.setStart(node, node.textContent.indexOf("+"));
      range.setEnd(node, node.textContent.length);
      return new Set([...range.getClientRects()].map((r) => Math.round(r.top))).size;
    });
    expect(noteLines, lang).toBe(1);
  }
});
