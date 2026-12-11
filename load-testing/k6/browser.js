// Real headless Chromium users running alongside protocol VUs (k6 browser module).
// Measures Core Web Vitals (LCP, FCP, INP/CLS where available) under load.
// Run: k6 run -e WEB_URL=http://app.turaq.local -e BROWSER_VUS=2 browser.js
import { browser } from "k6/browser";
import { check } from "k6";
import { plan } from "./config.js";

const P = plan(__ENV);
const WEB = __ENV.WEB_URL || "http://localhost:5173";

export const options = {
  scenarios: {
    ui: {
      executor: "constant-vus",
      vus: P.browserVus,
      duration: `${P.rampSec + P.holdSec}s`,
      options: { browser: { type: "chromium" } },
    },
  },
  thresholds: { browser_web_vital_lcp: ["p(75)<2500"], checks: ["rate>0.95"] },
  tags: { tier: P.tier },
};

export default async function () {
  const page = await browser.newPage();
  try {
    await page.goto(WEB, { waitUntil: "networkidle" });
    const budget = page.locator('input[name="max_total"]');
    if (await budget.count()) {
      await budget.fill(String(200000 + Math.floor(Math.random() * 150000)));
      await page.locator('button[type="submit"]').first().click();
      await page.waitForLoadState("networkidle");
    }
    const card = page.locator("a[href^='/listings/']").first();
    if (await card.count()) {
      await card.click();
      await page.waitForLoadState("networkidle");
    }
    check(page, { "page has a heading": async (p) => (await p.locator("h1, h2").count()) > 0 });
  } finally {
    await page.close();
  }
}
