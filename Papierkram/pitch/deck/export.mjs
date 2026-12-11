// Export the Papierkram pitch deck: one PNG per slide + one PDF (1920x1080 pages).
// Run from anywhere:  node Papierkram/pitch/deck/export.mjs
// Also prints a layout check: elements that overflow their slide and text under 24 px.
import { createRequire } from "node:module";
import { fileURLToPath, pathToFileURL } from "node:url";
import { dirname, join } from "node:path";
import { readdirSync } from "node:fs";
import { homedir } from "node:os";

const require = createRequire(import.meta.url);
const { chromium } = require("/Users/mac/Documents/Work/RL/RSL-repo/simple-ai/node_modules/playwright-core");

const here = dirname(fileURLToPath(import.meta.url));
const root = join(homedir(), "Library/Caches/ms-playwright/chromium-1223");
const arch = readdirSync(root).find((d) => d.startsWith("chrome-mac"));
const executablePath = join(root, arch, "Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing");

const browser = await chromium.launch({ executablePath });
const page = await browser.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
await page.goto(pathToFileURL(join(here, "index.html")).href, { waitUntil: "load" });
await page.evaluate(() => document.fonts.ready);

// Layout check
const problems = await page.evaluate(() => {
  const out = [];
  document.querySelectorAll(".slide").forEach((s, i) => {
    const sr = s.getBoundingClientRect();
    s.querySelectorAll("*").forEach((el) => {
      if (el.closest(".notes")) return;
      const r = el.getBoundingClientRect();
      if (!r.width || !r.height) return;
      const tag = `${el.tagName.toLowerCase()}.${el.className || ""}`;
      if (r.right > sr.right + 1 || r.bottom > sr.bottom + 1 || r.left < sr.left - 1 || r.top < sr.top - 1)
        out.push(`slide ${i + 1}: ${tag} outside the slide`);
      if (el.scrollHeight > el.clientHeight + 2 && getComputedStyle(el).overflow === "hidden" && !el.matches(".doc"))
        out.push(`slide ${i + 1}: ${tag} clips its content`);
      const hasText = [...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim());
      const fs = parseFloat(getComputedStyle(el).fontSize);
      if (hasText && fs < 24) out.push(`slide ${i + 1}: ${tag} text at ${fs}px`);
    });
  });
  return out;
});
console.log(problems.length ? problems.join("\n") : "layout check: no overflow, no text under 24 px");
console.log("serif in use:", await page.evaluate(() => document.fonts.check('700 76px "New York"') ? "New York" : "fallback"));

// PNG previews
const slides = await page.$$(".slide");
for (let i = 0; i < slides.length; i++) {
  const file = join(here, `slide-${String(i + 1).padStart(2, "0")}.png`);
  await slides[i].screenshot({ path: file });
  console.log("wrote", file);
}

// PDF
await page.emulateMedia({ media: "print" });
const pdf = join(here, "Papierkram_pitch.pdf");
await page.pdf({ path: pdf, width: "1920px", height: "1080px", printBackground: true });
console.log("wrote", pdf);
await browser.close();
