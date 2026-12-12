import { randomUUID } from "node:crypto";
import { expect, type APIRequestContext, type Page } from "@playwright/test";

// Demo data for the accessibility and screenshot specs, created through the public API.
// Everything is invented; titles start with "Demo listing" so it cannot pass for real.

export type Seed = {
  district: string;
  listingId: number;
  renterToken: string;
  listerToken: string;
};

async function account(request: APIRequestContext, role: "renter" | "lister", name: string) {
  // Passwords are generated at runtime; nothing secret-looking is committed.
  const email = `${role}-${randomUUID()}@example.com`;
  const password = `pw-${randomUUID()}`;
  const registered = await request.post("/api/v1/auth/register", {
    data: { email, password, display_name: name, role },
  });
  expect(registered.status()).toBe(201);
  const login = await request.post("/api/v1/auth/login", { data: { email, password } });
  const { access_token: token } = (await login.json()) as { access_token: string };
  return { token, headers: { Authorization: `Bearer ${token}` } };
}

const FLATS = [
  {
    title: "Demo listing: 2-room flat near a university",
    rooms: 2,
    area_m2: 54,
    rent_kzt: 240_000,
    utilities_kzt: 30_000,
  },
  {
    title: "Demo listing: studio, utilities not stated",
    rooms: 0,
    area_m2: 28,
    rent_kzt: 180_000,
    utilities_kzt: null,
  },
  {
    title: "Demo listing: 1-room flat, utilities included",
    rooms: 1,
    area_m2: 38,
    rent_kzt: 210_000,
    utilities_included: true,
  },
];

export async function seed(request: APIRequestContext, district: string): Promise<Seed> {
  const lister = await account(request, "lister", "Demo lister");
  const renter = await account(request, "renter", "Demo renter");
  const ids: number[] = [];
  for (const flat of FLATS) {
    const created = await request.post("/api/v1/listings", {
      headers: lister.headers,
      data: {
        ...flat,
        description: "Demo data for testing. This flat does not exist.",
        city: "Almaty",
        district,
        address: "Demo street 1 (not a real address)",
        deposit_kzt: flat.rent_kzt,
        commission_pct: 50,
      },
    });
    expect(created.status()).toBe(201);
    ids.push(((await created.json()) as { id: number }).id);
  }
  const listingId = ids[0] as number;

  const slotIds: number[] = [];
  for (const days of [2, 3]) {
    const start = new Date(Date.now() + days * 24 * 3600 * 1000);
    start.setUTCHours(5, 0, 0, 0);
    const slot = await request.post(`/api/v1/listings/${listingId}/slots`, {
      headers: lister.headers,
      data: {
        starts_at: start.toISOString(),
        ends_at: new Date(start.getTime() + 30 * 60_000).toISOString(),
      },
    });
    expect(slot.status()).toBe(201);
    slotIds.push(((await slot.json()) as { id: number }).id);
  }
  const booked = await request.post(`/api/v1/slots/${slotIds[0]}/bookings`, {
    headers: renter.headers,
  });
  expect(booked.status()).toBe(201);
  const alert = await request.post(`/api/v1/listings/${listingId}/alerts`, {
    headers: renter.headers,
  });
  expect(alert.status()).toBe(201);
  return { district, listingId, renterToken: renter.token, listerToken: lister.token };
}

/** Sets the UI language and, optionally, the session token before the app's scripts run. */
export async function prepare(page: Page, lang: string, token?: string): Promise<void> {
  await page.addInitScript(
    ([language, jwt]) => {
      localStorage.setItem("turaq.lang", language as string);
      if (jwt) sessionStorage.setItem("turaq.token", jwt);
      else sessionStorage.removeItem("turaq.token");
    },
    [lang, token ?? ""],
  );
}

/** Waits until no loading placeholder is left, so scans and screenshots see the real content. */
export async function settled(page: Page): Promise<void> {
  await expect(page.locator("main h1")).toBeVisible();
  await expect(page.locator(".skeleton")).toHaveCount(0);
  await page.waitForLoadState("networkidle");
}
