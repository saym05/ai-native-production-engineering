import { test } from "@playwright/test";
import { prepare, seed, settled, type Seed } from "./seed";

// Not part of CI: regenerates docs/evidence/ui/ from the running app.
//   CAPTURE_UI=1 VITE_DEMO_DATA=1 npx playwright test screenshots
// Point the API at an empty database first, so only demo data is on screen.
test.skip(!process.env.CAPTURE_UI, "set CAPTURE_UI=1 to capture screenshots");

const OUT = "../docs/evidence/ui";
const SIZES = {
  desktop: { width: 1280, height: 800 },
  tablet: { width: 768, height: 1024 },
  mobile: { width: 375, height: 812 },
};
type Who = "anonymous" | "renter" | "lister";

test("capture the main screens", async ({ browser, playwright, baseURL }) => {
  test.setTimeout(300_000);
  const request = await playwright.request.newContext({ baseURL });
  const data: Seed = await seed(request, "Demo district");
  await request.dispose();

  async function shoot(
    name: string,
    path: string,
    lang: string,
    size: keyof typeof SIZES,
    who: Who = "anonymous",
  ) {
    const context = await browser.newContext({ viewport: SIZES[size], reducedMotion: "reduce" });
    const page = await context.newPage();
    const token = { anonymous: undefined, renter: data.renterToken, lister: data.listerToken };
    await prepare(page, lang, token[who]);
    await page.goto(path);
    await settled(page);
    // A full-page capture can run before a large photograph is decoded and show it blank.
    await page.evaluate(async () => {
      for (const image of document.images) {
        image.loading = "eager";
        image.decoding = "sync";
        await image.decode().catch(() => {});
      }
    });
    await page.screenshot({ path: `${OUT}/${name}-${size}-${lang}.png`, fullPage: true });
    await context.close();
  }

  for (const size of ["desktop", "tablet", "mobile"] as const) {
    for (const lang of ["ru", "kk", "en"]) await shoot("search", "/", lang, size);
  }
  for (const size of ["desktop", "mobile"] as const) {
    await shoot("search-empty", "/?max_total=1000", "ru", size);
    await shoot("detail", `/listings/${data.listingId}`, "ru", size, "renter");
    await shoot("bookings", "/bookings", "ru", size, "renter");
    await shoot("alerts", "/alerts", "kk", size, "renter");
    await shoot("lister-new", "/lister/new", "kk", size, "lister");
    await shoot("lister-manage", `/lister/listings/${data.listingId}`, "en", size, "lister");
    await shoot("register", "/register", "en", size);
  }
});
