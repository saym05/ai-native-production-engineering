// Export index.html to final_presentation.pdf (one 1920x1080 page per slide, final animation state).
import { chromium } from "playwright";
import { pathToFileURL } from "node:url";
import path from "node:path";
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
await page.emulateMedia({ media: "print", reducedMotion: "reduce" });
await page.goto(pathToFileURL(path.resolve("../index.html")).href, { waitUntil: "load" });
await page.evaluate(() => document.fonts.ready);
await page.pdf({
  path: path.resolve("../final_presentation.pdf"),
  width: "1920px", height: "1080px", printBackground: true,
  margin: { top: 0, right: 0, bottom: 0, left: 0 }, preferCSSPageSize: true,
});
await browser.close();
console.log("final_presentation.pdf written");
