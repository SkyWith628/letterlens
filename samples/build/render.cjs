// Render the sample letter HTML to PNG. Usage: node render.cjs <htmlDir> <outDir> <fontDir>
const { readdirSync, readFileSync, writeFileSync } = require("node:fs");
const { join, resolve } = require("node:path");
const { pathToFileURL } = require("node:url");
const { chromium } = require("playwright");

(async () => {
  const [htmlDir, outDir, fontDir] = process.argv.slice(2).map((p) => resolve(p));
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 800, height: 400 }, deviceScaleFactor: 2 });
  for (const file of readdirSync(htmlDir).filter((f) => f.endsWith(".html"))) {
    const path = join(htmlDir, file);
    writeFileSync(path, readFileSync(path, "utf8").replaceAll("FONT/", pathToFileURL(fontDir).href + "/"));
    await page.goto(pathToFileURL(path).href);
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: join(outDir, file.replace(".html", ".png")), fullPage: true });
  }
  await browser.close();
})();
