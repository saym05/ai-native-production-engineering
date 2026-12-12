import { expect, test } from "@playwright/test";
import { prepare, seed, settled, type Seed } from "./seed";

// After the viewing: two-sided reviews and the sandbox deposit, through the real UI and API.

let data: Seed;

test.beforeAll(async ({ playwright, baseURL }) => {
  const request = await playwright.request.newContext({ baseURL });
  data = await seed(request, `lifecycle-${Date.now().toString(36)}`);
  await request.dispose();
});

test("both sides review and settle the sandbox deposit", async ({ browser }) => {
  const open = async (token: string) => {
    const page = await (await browser.newContext()).newPage();
    await prepare(page, "en", token);
    await page.goto("/bookings");
    await settled(page);
    await page.getByRole("link", { name: "Reviews and sandbox deposit" }).click();
    await expect(page.getByRole("heading", { name: "Reviews" })).toBeVisible();
    await expect(page.getByText("Sandbox: no money moves.", { exact: false })).toBeVisible();
    return page;
  };

  // The renter's review is already in; the lister must not see it before writing their own.
  const lister = await open(data.listerToken);
  await expect(lister.getByText("Demo review: the flat matched the listing.")).toHaveCount(0);
  await lister.getByLabel("Rating").selectOption("5");
  await lister.getByLabel("Your comment").fill("Demo review: arrived on time.");
  await lister.getByRole("button", { name: "Send review" }).click();
  await expect(lister.getByText("Demo review: the flat matched the listing.")).toBeVisible();

  const renter = await open(data.renterToken);
  await expect(renter.getByText("Demo review: arrived on time.")).toBeVisible();
  await renter.getByRole("button", { name: "Release to the lister" }).click();
  await expect(renter.locator("strong", { hasText: "Released to the lister" })).toBeVisible();

  await lister.reload();
  await expect(lister.locator("strong", { hasText: "Released to the lister" })).toBeVisible();
  await expect(lister.getByRole("button", { name: "Refund to the renter" })).toHaveCount(0);
});

test("the listing page shows a price insight or says there is not enough data", async ({
  page,
}) => {
  await prepare(page, "en");
  await page.goto(`/listings/${data.listingId}`);
  await settled(page);
  const panel = page.getByRole("region", { name: "Price compared with similar flats" });
  await expect(panel).toContainText(/Not enough data|Compared with \d+ active listings/);
});
