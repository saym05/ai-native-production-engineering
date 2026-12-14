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
