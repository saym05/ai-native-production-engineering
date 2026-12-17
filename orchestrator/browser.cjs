// Trusted browser harness. Never accept a remote base URL or save authenticated state.
const { chromium } = require("../frontend/node_modules/playwright");
const { randomUUID } = require("node:crypto");

async function verify() {
  const [base, screenshot] = process.argv.slice(2);
  if (!/^http:\/\/127\.0\.0\.1:\d{1,5}$/.test(base)) throw Error("Local preview required");
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage({ baseURL: base, serviceWorkers: "block" });
    await page.route("**/*", route =>
      new URL(route.request().url()).origin === base ? route.continue() : route.abort()
    );
    await page.goto("/register");
    await page.getByLabel(/Rent a flat/).check();
    await page.screenshot({ path: screenshot });
    await page.getByLabel("Name").fill("QA Renter");
    await page.getByLabel("Email").fill(randomUUID() + "@example.com");
    await page.getByLabel(/^Password/).fill("Qa-" + randomUUID());
    await page.getByRole("button", { name: "Create account" }).click();
    await page.getByText("QA Renter (renter)").waitFor({ state: "visible" });
    const response = await page.request.get("/api/v1/listings?page_size=1", { maxRedirects: 0 });
    if (!response.ok() || !Array.isArray((await response.json()).items)) throw Error("Listings failed");
  } finally {
    await browser.close();
  }
}
verify().catch(() => { process.exitCode = 1; });
