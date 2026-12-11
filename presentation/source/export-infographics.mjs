import { chromium } from "playwright";
import { pathToFileURL } from "node:url";
import path from "node:path";
const b = await chromium.launch(); const p = await b.newPage();
for (const n of ["product-info", "dev-info", "infra-info"]) {
  await p.goto(pathToFileURL(path.resolve(`${n}.html`)).href); await p.evaluate(() => document.fonts.ready);
  await p.pdf({ path: path.resolve(`../${n}.pdf`), format: "A4", printBackground: true, preferCSSPageSize: true });
}
await b.close(); console.log("infographic PDFs written");
