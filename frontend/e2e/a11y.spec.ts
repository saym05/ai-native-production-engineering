import { mkdirSync, writeFileSync } from "node:fs";
import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";
import { prepare, seed, settled, type Seed } from "./seed";

const WCAG = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"];
const LANGS = ["ru", "kk", "en"];
const VIEWPORTS = { desktop: { width: 1280, height: 800 }, mobile: { width: 375, height: 812 } };

type Who = "anonymous" | "renter" | "lister";
type Scan = {
  name: string;
  path: (s: Seed) => string;
  as: Who;
  before?: (page: Page) => Promise<unknown>;
};

const SCANS: Scan[] = [
  { name: "search-results", path: (s) => `/?district=${s.district}`, as: "anonymous" },
  { name: "search-empty", path: () => "/?district=nowhere-at-all", as: "anonymous" },
  {
    name: "search-error",
    path: () => "/",
    as: "anonymous",
    before: (page) =>
      page.route("**/api/v1/listings**", (route) =>
        route.fulfill({ status: 500, json: { detail: "Internal server error" } }),
      ),
  },
  { name: "detail-anonymous", path: (s) => `/listings/${s.listingId}`, as: "anonymous" },
  { name: "detail-renter", path: (s) => `/listings/${s.listingId}`, as: "renter" },
  { name: "detail-missing", path: () => "/listings/999999999", as: "anonymous" },
  { name: "login", path: () => "/login", as: "anonymous" },
  { name: "register", path: () => "/register", as: "anonymous" },
  { name: "forgot-password", path: () => "/forgot-password", as: "anonymous" },
  {
    name: "reset-password",
    path: () => `/reset-password#token=${"x".repeat(43)}`,
    as: "anonymous",
  },
  { name: "bookings", path: () => "/bookings", as: "renter" },
  { name: "bookings-lister", path: () => "/bookings", as: "lister" },
  { name: "viewing-renter", path: (s) => `/bookings/${s.completedBookingId}`, as: "renter" },
  { name: "viewing-lister", path: (s) => `/bookings/${s.completedBookingId}`, as: "lister" },
  { name: "alerts", path: () => "/alerts", as: "renter" },
  { name: "lister-new", path: () => "/lister/new", as: "lister" },
  { name: "lister-manage", path: (s) => `/lister/listings/${s.listingId}`, as: "lister" },
];

let data: Seed;

test.beforeAll(async ({ playwright, baseURL }) => {
  const request = await playwright.request.newContext({ baseURL });
  data = await seed(request, `a11y-${Date.now().toString(36)}`);
  await request.dispose();
});

test("no serious or critical axe violations on the main pages", async ({ browser }) => {
  test.setTimeout(420_000);
  const results: object[] = [];
  const blocking: string[] = [];

  for (const [viewport, size] of Object.entries(VIEWPORTS)) {
    for (const lang of LANGS) {
      for (const scan of SCANS) {
        const context = await browser.newContext({ viewport: size });
        const page = await context.newPage();
        const token = { anonymous: undefined, renter: data.renterToken, lister: data.listerToken };
        await prepare(page, lang, token[scan.as]);
        await scan.before?.(page);
        await page.goto(scan.path(data));
        await settled(page);
        if (scan.name === "lister-manage") {
          // Open the edit form so it is scanned too.
          await page.locator(".actions button").first().click();
          await expect(page.locator('input[name="title"]')).toBeVisible();
        }
        await expect(page.locator("html")).toHaveAttribute("lang", lang);
        // A browser without locale data for a date prints placeholders such as "M12".
        await expect(page.locator("main")).not.toContainText(/\bM(0\d|1[0-2])\b/);

        const axe = await new AxeBuilder({ page }).withTags(WCAG).analyze();
        const violations = axe.violations.map((v) => ({
          id: v.id,
          impact: v.impact,
          nodes: v.nodes.map((n) => n.target.join(" ")),
        }));
        const overflow = await page.evaluate(
          () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
        );
        expect.soft(overflow, `${scan.name}/${viewport}/${lang} scrolls sideways`).toBe(0);
        for (const v of violations) {
          if (v.impact === "serious" || v.impact === "critical") {
            blocking.push(`${scan.name}/${viewport}/${lang}: ${v.id} ${v.nodes.join(", ")}`);
          }
        }
        results.push({
          page: scan.name,
          viewport,
          lang,
          rulesPassed: axe.passes.length,
          incomplete: axe.incomplete.map((v) => v.id),
          violations,
        });
        await context.close();
      }
    }
  }

  mkdirSync("e2e/artifacts", { recursive: true });
  writeFileSync(
    "e2e/artifacts/axe-results.json",
    `${JSON.stringify({ tags: WCAG, scans: results.length, blocking, results }, null, 2)}\n`,
  );
  expect(blocking).toEqual([]);
});

test("search and navigation work with the keyboard only", async ({ page }) => {
  await prepare(page, "en");
  await page.goto("/");
  await settled(page);

  await page.keyboard.press("Tab");
  await expect(page.getByRole("link", { name: "Skip to content" })).toBeFocused();
  await page.keyboard.press("Enter");

  await page.getByLabel("District").focus();
  await page.keyboard.type(data.district);
  await page.keyboard.press("Enter");
  // The home page can show the same count, so wait until the results page has replaced it.
  await expect(page.getByRole("heading", { level: 1, name: "Find a long‑term rental" })).toBeVisible();
  await expect(page.getByText("3 listings found")).toBeVisible();

  const first = page.getByRole("article").first().getByRole("link");
  await first.focus();
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL(/\/listings\/\d+$/);
  // Focus moves to the new content, so a screen reader starts reading there.
  await expect(page.locator("main")).toBeFocused();

  const kazakh = page.getByRole("button", { name: "Қазақша" });
  await kazakh.focus();
  await page.keyboard.press("Space");
  await expect(page.locator("html")).toHaveAttribute("lang", "kk");
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("lang", "en"); // prepare() resets it
});

test("the chosen language survives a reload", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Русский" }).click();
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("lang", "ru");
  await expect(page.getByRole("button", { name: "Найти" })).toBeVisible();
});

/** Elements that stick out of the viewport, so a failure names its cause. */
function sticking(page: Page): Promise<string[]> {
  return page.evaluate(() => {
    const width = document.documentElement.clientWidth;
    return [...document.querySelectorAll("body *")]
      .filter((el) => el.getBoundingClientRect().right > width + 0.5)
      .slice(0, 8)
      .map((el) => `${el.tagName}.${el.className} "${el.textContent.trim().slice(0, 30)}"`);
  });
}

/** Money amounts that ended up on more than one line, for example "630 00" / "0 KZT". */
function brokenAmounts(page: Page): Promise<string[]> {
  return page.evaluate(() =>
    [...document.querySelectorAll(".breakdown dd")]
      .filter((el) => el.textContent.includes("KZT"))
      .filter((el) => {
        const range = document.createRange();
        range.selectNodeContents(el);
        return range.getClientRects().length > 1;
      })
      .map((el) => el.textContent),
  );
}

test("a narrow 320px screen never scrolls sideways", async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 700 });
  for (const lang of LANGS) {
    await prepare(page, lang, data.renterToken);
    const paths = ["/", `/listings/${data.listingId}`, "/bookings", "/alerts", "/register"];
    for (const path of [...paths, `/bookings/${data.completedBookingId}`]) {
      await page.goto(path);
      await settled(page);
      // System fonts differ per platform, so also check with a wide one.
      for (const font of ["", "Verdana, 'DejaVu Sans', sans-serif"]) {
        if (font) await page.addStyleTag({ content: `* { font-family: ${font} !important; }` });
        const overflow = await page.evaluate(
          () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
        );
        const cause = overflow > 0 ? (await sticking(page)).join("; ") : "";
        expect.soft(overflow, `${path} (${lang}) ${font} ${cause}`).toBe(0);
        expect.soft(await brokenAmounts(page), `${path} (${lang}) ${font}`).toEqual([]);
      }
    }
  }
});
