// Screenshot every slide at a viewport and report overflow. Usage: node shots.mjs [w] [h] [outdir]
import { chromium } from "playwright";
import { pathToFileURL } from "node:url";
import path from "node:path";
import fs from "node:fs";
const [w = 1920, h = 1136, out = "../../.qa/shots"] = process.argv.slice(2);
fs.mkdirSync(out, { recursive: true });
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: +w, height: +h } });
const errors = [];
page.on("console", m => { if (m.type() === "error") errors.push(m.text()); });
page.on("pageerror", e => errors.push(String(e)));
page.on("requestfailed", r => errors.push("request failed: " + r.url()));
await page.emulateMedia({ reducedMotion: "reduce" });
await page.goto(pathToFileURL(path.resolve("../index.html")).href);
const n = await page.locator(".slide").count();
const report = [];
for (let i = 0; i < n; i++) {
  await page.evaluate(i => { location.hash = document.querySelectorAll(".slide")[i].id; }, i);
  await page.waitForTimeout(400);
  const ov = await page.evaluate(i => {
    const s = document.querySelectorAll(".slide")[i];
    const r = s.getBoundingClientRect(), sc = r.width / 1920;
    const foot = s.querySelector(".foot").getBoundingClientRect();
    const bad = [];
    s.querySelectorAll(".content *").forEach(el => {
      const b = el.getBoundingClientRect();
      if (!b.width) return;
      if (b.right > r.right - 96 * sc + 2 || b.bottom > foot.top + 1) bad.push((el.getAttribute("class") || el.tagName) + "@" + Math.round((b.bottom - foot.top) / sc));
    });
    return [...new Set(bad)].slice(0, 6);
  }, i);
  report.push(`slide ${i + 1}: ${ov.length ? "OVERFLOW " + ov.join(", ") : "ok"}`);
  await page.screenshot({ path: `${out}/slide-${String(i + 1).padStart(2, "0")}-${w}x${h}.png` });
}
const fonts = await page.evaluate(() => [...document.fonts].filter(f => f.status === "loaded").map(f => f.family));
console.log(report.join("\n"));
console.log("fonts loaded:", [...new Set(fonts)].join(", ") || "none");
console.log("errors:", errors.length ? errors : "none");
await browser.close();
