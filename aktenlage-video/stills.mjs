// Still frames at chosen times, for checking scenes without a full render:  node stills.mjs 3 12.5 40 ...  -> stills/t*.jpg
import { createRequire } from "node:module"; import { execFileSync } from "node:child_process"; import { mkdirSync } from "node:fs";
import { fileURLToPath } from "node:url"; import path from "node:path";
const require = createRequire(import.meta.url);
const { chromium } = require(process.env.PW || "/Users/mac/Documents/Work/RL/RSL-repo/simple-ai/node_modules/playwright-core");
const dir = path.dirname(fileURLToPath(import.meta.url)); mkdirSync(`${dir}/stills`, { recursive: true });
const chrome = execFileSync("sh", ["-c", "ls -d ~/Library/Caches/ms-playwright/chromium-*/chrome-mac*/Google\\ Chrome\\ for\\ Testing.app/Contents/MacOS/Google\\ Chrome\\ for\\ Testing | tail -1"]).toString().trim();
const b = await chromium.launch({ executablePath: chrome });
const p = await b.newPage({ viewport: { width: 1200, height: 675 } });
p.on("pageerror", (e) => console.log("pageerror", e.message));
await p.goto(`file://${dir}/index.html?controls=0&autoplay=0&loop=0&unmute=0&music=0`);
await p.waitForFunction(() => window.__userdemo); await p.waitForTimeout(500);
const ts = process.argv.slice(2).map(Number);
for (const t of ts) { await p.evaluate((t) => __userdemo.seek(t), t); await p.waitForTimeout(120);
  await p.screenshot({ path: `${dir}/stills/t${t}.jpg`, type: "jpeg", quality: 80 }); }
console.log(await p.evaluate(() => JSON.stringify(window.VO)));
await b.close();
