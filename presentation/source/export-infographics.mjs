// Export the diagrams used by the infographics, then print the three *-info.html files to PDF.
// Run from presentation/source after build.py and md2html.py:  node export-infographics.mjs
import { chromium } from "playwright";
import { mkdirSync } from "node:fs";
import { pathToFileURL } from "node:url";
import path from "node:path";

const b = await chromium.launch();
const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
await p.emulateMedia({ media: "print", reducedMotion: "reduce" });
await p.goto(pathToFileURL(path.resolve("../index.html")).href);
await p.evaluate(() => document.fonts.ready);
mkdirSync(path.resolve("../assets/diagrams"), { recursive: true });
for (const n of ["app", "agent", "infra"]) {
  await p.locator(`svg.diagram.${n}`).screenshot({ path: path.resolve(`../assets/diagrams/${n}.png`) });
}
await p.emulateMedia({ media: null });
for (const n of ["product-info", "dev-info", "infra-info"]) {
  await p.goto(pathToFileURL(path.resolve(`${n}.html`)).href);
  await p.evaluate(() => document.fonts.ready);
  await p.pdf({ path: path.resolve(`../${n}.pdf`), format: "A4", printBackground: true, preferCSSPageSize: true });
}
await b.close();
console.log("diagrams and infographic PDFs written");
