import { expect, test } from "@playwright/test";
import { prepare } from "./seed";

for (const width of [375, 1440]) {
  test("radius search, reset and back at " + String(width), async ({ page }) => {
    await prepare(page, "en");
    await page.setViewportSize({ width, height: 900 });
    const requests: URLSearchParams[] = [];
    await page.route("https://tile.openstreetmap.org/**", route => route.fulfill({
      contentType: "image/svg+xml",
      body: '<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256"/>',
    }));
    await page.route("**/api/v1/**", route => {
      const url = new URL(route.request().url());
      if (url.pathname === "/api/v1/locations") {
        return route.fulfill({ json: ["Almaty","Astana"].map(key => ({
          key, ru: key, kk: key, area_kind: "district", areas: [],
        })) });
      }
      if (url.pathname === "/api/v1/listings") {
        requests.push(url.searchParams);
        return route.fulfill({ json: { items: [], total: 0, page: 1, page_size: 20 } });
      }
      return route.fulfill({ status: 204 });
    });
    await page.goto("/");
    await page.selectOption("[name=city]", "Astana");
    await page.fill("[name=max_total]", "200000");
    await expect(page.locator(".radius-map")).toHaveCount(0);
    await page.getByRole("button", { name: "Search on map" }).click();
    await page.locator(".radius-map img").first().waitFor();
    await page.locator(".radius-map").click({ position: { x: 80, y: 115 } });
    await page.getByText("2 km", { exact: true }).click();
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
    await page.getByRole("button", { name: "Search this area" }).click();
    await expect.poll(() => requests.at(-1)?.get("radius_km")).toBe("2");
    expect(Number(requests.at(-1)?.get("near_lat"))).toBeGreaterThan(51.128);
    expect(requests.at(-1)?.get("max_total")).toBe("200000");
    const clear = page.getByRole("button", { name: "Clear area" });
    await clear.click();
    await page.waitForURL(url => !url.searchParams.has("radius_km"));
    await page.goBack();
    await expect(clear).toBeVisible();
    await page.selectOption("[name=city]", "Almaty");
    await expect(page.locator("[name=near_lat]")).toHaveCount(0);
  });
}
