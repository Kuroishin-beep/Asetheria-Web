import { chromium } from "file:///E:/Github/Asetheria/Asetheria-Web/node_modules/playwright/index.mjs";
import fs from "node:fs"; import path from "node:path";
const root = process.argv[2];
const browser = await chromium.launch();
const page = await browser.newPage();
for (const ed of ["player", "dm"]) {
  const dir = path.join(root, "html", ed); const outDir = path.join(root, "pdf", ed);
  fs.mkdirSync(outDir, { recursive: true });
  for (const f of fs.readdirSync(dir).filter((x) => x.endsWith(".html"))) {
    await page.goto("file:///" + path.join(dir, f).split(path.sep).join("/"), { waitUntil: "networkidle" });
    await page.evaluate(() => document.fonts.ready);
    const fam = await page.evaluate(() => [...document.fonts].filter((x) => x.status === "loaded").map((x) => x.family).join(","));
    const out = path.join(outDir, f.replace(".html", ".pdf"));
    await page.pdf({ path: out, format: "A4", printBackground: true, displayHeaderFooter: true,
      headerTemplate: "<span></span>",
      footerTemplate: `<div style="width:100%;font:8px Georgia,serif;color:#6b5640;padding:0 14mm;display:flex;justify-content:space-between"><span>${f.replace(".html","").replace(/-/g," ")}${ed === "dm" ? " · DM edition" : ""}</span><span><span class="pageNumber"></span> / <span class="totalPages"></span></span></div>`,
      margin: { top: "14mm", bottom: "16mm", left: "14mm", right: "14mm" } });
    console.log(ed, f, fs.statSync(out).size, fam ? "fonts:" + [...new Set(fam.split(","))].join("/") : "NO WEB FONTS");
  }
}
await browser.close();
