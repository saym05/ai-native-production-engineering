import { randomUUID } from "node:crypto";
import { expect, test, type Browser, type Page } from "@playwright/test";

// Everything this test creates is demo data: titles start with "Demo listing (E2E)" and the
// district is unique per run, so the test also works against a database that is not empty.
const runId = `${Date.now().toString(36)}${Math.random().toString(36).slice(2, 6)}`;
const district = `E2E ${runId}`;
const shots = "e2e/artifacts";

type Account = { name: string; email: string; password: string; role: "renter" | "lister" };

function account(role: Account["role"], label: string): Account {
  // Passwords are generated at runtime; nothing secret-looking is committed.
  return {
    name: `${label} ${runId}`,
    email: `${label.toLowerCase()}-${runId}@example.com`,
    password: `pw-${randomUUID()}`,
    role,
  };
}

async function register(browser: Browser, who: Account): Promise<Page> {
  const context = await browser.newContext();
  const page = await context.newPage();
  await page.goto("/register");
  await page
    .getByLabel(who.role === "lister" ? /List a flat/ : /Rent a flat/)
    .check();
  await page.getByLabel("Name").fill(who.name);
  await page.getByLabel("Email").fill(who.email);
  await page.getByLabel(/^Password/).fill(who.password);
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page.getByText(`${who.name} (${who.role})`)).toBeVisible();
  return page;
}

type ListingInput = { title: string; rent: number; utilities: number | null };

async function createListing(page: Page, l: ListingInput): Promise<string> {
  await page.getByRole("link", { name: "New listing" }).click();
  await page.getByLabel("Title").fill(l.title);
  await page.getByLabel("City").selectOption("Almaty");
  await page.getByLabel("District").fill(district);
  await page.getByLabel("Address").fill("Demo street 1 (not a real address)");
  await page.getByLabel(/^Rooms/).fill("2");
  await page.getByLabel("Rent per month, KZT").fill(String(l.rent));
  if (l.utilities !== null) await page.getByLabel(/^Utilities per month/).fill(String(l.utilities));
  await page.getByLabel("Deposit, KZT").fill(String(l.rent));
  await page.getByLabel(/Agent commission/).fill("50");
  await page.getByRole("button", { name: "Publish listing" }).click();
  await expect(page).toHaveURL(/\/lister\/listings\/\d+$/);
  const id = /(\d+)$/.exec(page.url())?.[1];
  if (id === undefined) throw new Error("listing id missing from URL");
  return id;
}

function slotStartLocal(): string {
  const d = new Date(Date.now() + 2 * 24 * 3600 * 1000);
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T10:00`;
}

test("lister publishes, renter books by monthly total, second renter sees the slot taken", async ({
  browser,
}) => {
  const inBudget = {
    title: `Demo listing (E2E) 2-room, utilities known ${runId}`,
    rent: 240_000,
    utilities: 30_000, // monthly total 270 000
  };
  const unknownUtilities = {
    title: `Demo listing (E2E) 2-room, utilities unknown ${runId}`,
    rent: 200_000,
    utilities: null, // monthly total 200 000 + unknown utilities
  };
  const overBudget = {
    title: `Demo listing (E2E) 2-room, rent fits but total does not ${runId}`,
    rent: 260_000,
    utilities: 40_000, // monthly total 300 000 > budget, although rent < budget
  };

  // 1. Lister registers, creates listings and adds a viewing slot.
  const lister = await register(browser, account("lister", "Lister"));
  const listingId = await createListing(lister, inBudget);
  await lister.getByLabel("Starts at").fill(slotStartLocal());
  await lister.getByRole("button", { name: "Add slot" }).click();
  await expect(lister.getByRole("status")).toHaveText("Viewing slot added.");
  await expect(lister.getByRole("list", { name: "Viewing slots" }).getByRole("listitem")).toHaveCount(1);
  await lister.screenshot({ path: `${shots}/01-lister-listing-with-slot.png`, fullPage: true });
  await createListing(lister, unknownUtilities);
  await createListing(lister, overBudget);

  // 2. Renter searches by max monthly total (not rent).
  const renter = await register(browser, account("renter", "Renter"));
  await renter.getByLabel("City").selectOption("Almaty");
  await renter.getByLabel("District").fill(district);
  await renter.getByLabel("Max monthly total, KZT").fill("280000");
  await renter.getByRole("button", { name: "Search", exact: true }).click();
  await expect(renter.getByText("2 listings found")).toBeVisible();
  const cards = renter.getByRole("article");
  await expect(cards).toHaveCount(2);
  await expect(renter.getByRole("link", { name: overBudget.title })).toHaveCount(0);
  const knownCard = cards.filter({ hasText: inBudget.title });
  await expect(knownCard.getByTestId("monthly-total")).toHaveText(/^270\s000\sKZT$/);
  const unknownCard = cards.filter({ hasText: unknownUtilities.title });
  await expect(unknownCard.getByRole("note")).toContainText("Utilities unknown");
  await renter.screenshot({ path: `${shots}/02-search-by-monthly-total.png`, fullPage: true });

  // 3. A second renter opens the same listing before the slot is booked.
  const second = await register(browser, account("renter", "Second"));
  await second.goto(`/listings/${listingId}`);
  const secondBook = second.getByRole("button", { name: /Book viewing/ });
  await expect(secondBook).toBeEnabled();

  // 4. The first renter opens the listing and books the slot.
  await knownCard.getByRole("link", { name: inBudget.title }).click();
  await expect(renter).toHaveURL(`/listings/${listingId}`);
  // Scoped to the detail view: search cards can still be mounted while the route changes.
  await expect(renter.locator("article.detail").getByTestId("move-in")).toHaveText(/^630\s000\sKZT$/); // 270k total + 240k deposit + 120k commission
  await renter.getByRole("button", { name: "Alert me when the price drops" }).click();
  await expect(renter.getByText("Alert set.", { exact: false })).toBeVisible();
  await renter.getByRole("button", { name: /Book viewing/ }).click();
  const renterSlots = renter.getByRole("list", { name: "Viewing slots" });
  await expect(renterSlots.getByRole("status")).toContainText("Viewing booked");
  await expect(renter.getByText("Nearby places are unavailable right now.")).toBeVisible();
  await renter.screenshot({ path: `${shots}/03-renter-booked-viewing.png`, fullPage: true });
  await renter.getByRole("link", { name: "My bookings" }).click();
  await expect(renter.getByRole("row").filter({ hasText: `Listing #${listingId}` })).toContainText(
    "Confirmed",
  );

  // 5. The second renter, still on the stale page, tries the same slot and gets the 409 message.
  await secondBook.click();
  const secondSlots = second.getByRole("list", { name: "Viewing slots" });
  await expect(secondSlots.getByRole("status")).toContainText("This slot was just taken");
  await expect(secondSlots.getByText("Booked", { exact: true })).toBeVisible();
  await second.screenshot({ path: `${shots}/04-second-renter-slot-taken.png`, fullPage: true });
});
