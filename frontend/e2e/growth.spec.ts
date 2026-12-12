import { expect, test, type Page } from "@playwright/test";
import { prepare, seed, settled, type Seed } from "./seed";

// The share loop and the first-party funnel, end to end against the real API.

let data: Seed;

test.beforeAll(async ({ playwright, baseURL }) => {
  const request = await playwright.request.newContext({ baseURL });
  data = await seed(request, `growth-${Date.now().toString(36)}`);
  await request.dispose();
});

type Sent = { body: Record<string, string>; status: number; authorised: boolean };

function record(page: Page): Sent[] {
  const events: Sent[] = [];
  page.on("response", (response) => {
    const request = response.request();
    if (!request.url().endsWith("/api/v1/events")) return;
    events.push({
      body: request.postDataJSON() as Record<string, string>,
      status: response.status(),
      authorised: "authorization" in request.headers(),
    });
  });
  return events;
}

test("a shared link lands on the listing and is counted through to a booking", async ({
  page,
}) => {
  const events = record(page);
  await prepare(page, "en", data.renterToken);
  await page.goto(
    `/listings/${data.listingId}?utm_source=share&utm_medium=copy&utm_campaign=listing_cost`,
  );
  await settled(page);
  await expect(page).toHaveURL(new RegExp(`/listings/${data.listingId}$`));
  await expect(page.getByRole("button", { name: "Share the monthly cost" })).toBeVisible();

  await page.getByRole("button", { name: /Book viewing/ }).click();
  await expect(page.getByText("Viewing booked.", { exact: false })).toBeVisible();

  await expect
    .poll(() => events.map((e) => e.body.event).sort())
    .toEqual(["booking", "detail", "first_visit", "visit"]);
  for (const event of events) {
    expect(event.status).toBe(204);
    expect(event.authorised).toBe(false); // the session token never travels with analytics
    expect(event.body).toMatchObject({ utm_source: "share", utm_medium: "copy" });
    expect(Object.keys(event.body).sort()).toEqual([
      "event",
      "utm_campaign",
      "utm_medium",
      "utm_source",
    ]);
  }
});

test("Do Not Track sends nothing", async ({ page }) => {
  const events = record(page);
  await page.addInitScript(() => {
    Object.defineProperty(navigator, "doNotTrack", { value: "1" });
  });
  await prepare(page, "en");
  await page.goto(`/listings/${data.listingId}?utm_source=share`);
  await settled(page);
  expect(events).toEqual([]);
});
