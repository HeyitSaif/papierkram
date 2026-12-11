// Drive the bird for tests and recordings: launches the overlay with Playwright's Electron driver, optionally with a
// WAV file as the microphone (PAPIERKRAM_FAKE_MIC), asks by voice, and saves screenshots along the way.
//   node scripts/drive.mjs --wav=q.wav --out=<dir> [--mock] [--api=http://127.0.0.1:8765] [--web=http://127.0.0.1:3000]
//        [--at=x,y]   where the bird sits (screen points), so a region recording knows where to look
// Needs playwright-core (PLAYWRIGHT_CORE=<path to its folder>); nothing is installed for it.
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const arg = (k, d) => (process.argv.find((a) => a.startsWith(`--${k}=`)) || "").split("=").slice(1).join("=") || d;
const has = (k) => process.argv.includes(`--${k}`);
const PW = process.env.PLAYWRIGHT_CORE || "/Users/mac/Documents/Work/RL/RSL-repo/simple-ai/node_modules/playwright-core";
const { _electron } = require(PW);
const DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const OUT = path.resolve(arg("out", "/tmp/bird-run"));
fs.mkdirSync(OUT, { recursive: true });
const wav = arg("wav", "");
const log = (...a) => console.log(new Date().toISOString().slice(11, 19), ...a);

const args = [DIR];
if (has("mock")) args.push("--mock");
if (arg("api")) args.push(`--api=${arg("api")}`);
const env = { ...process.env, ...(wav ? { PAPIERKRAM_FAKE_MIC: path.resolve(wav) } : {}), ...(arg("web") ? { PAPIERKRAM_WEB: arg("web") } : {}) };

const app = await _electron.launch({ executablePath: path.join(DIR, "node_modules/electron/dist/Electron.app/Contents/MacOS/Electron"), args, env });
const page = await app.firstWindow();
page.on("console", (m) => m.type() === "error" && log("console error:", m.text()));
await page.waitForSelector("#mic", { state: "attached" });
if (arg("at")) {
  const [x, y] = arg("at").split(",").map(Number);
  await app.evaluate(({ BrowserWindow }, p) => { const w = BrowserWindow.getAllWindows()[0]; w.setPosition(p.x, p.y); }, { x, y });
}
await page.waitForTimeout(800);
const shot = async (name) => { await page.screenshot({ path: path.join(OUT, `${name}.png`) }); log("shot", name); };

// open the ask card the way ⌥Space does
await app.evaluate(({ BrowserWindow }) => BrowserWindow.getAllWindows()[0].webContents.send("shortcut:ask"));
await page.waitForSelector("#card #q", { state: "visible" });
await page.waitForTimeout(700);
await shot("01-ask");

const t0 = Date.now();
await page.click("#mic");
log("mic on");
await page.waitForTimeout(1800);
await shot("02-listening");
// the question shows up word by word, then it asks
await page.waitForFunction(() => document.querySelector(".section-label") && !document.querySelector("#mic.on"), null, { timeout: 30000 });
const heard = await page.$eval(".section-label", (e) => e.textContent);
log("asked:", heard, `${((Date.now() - t0) / 1000).toFixed(1)} s after the click`);
await shot("03-asked");
await page.waitForFunction(() => { const a = document.querySelector(".answer"); return a && !a.querySelector(".caret") && a.textContent.trim().length > 10; }, null, { timeout: 90000 });
const answer = await page.$eval(".answer", (e) => e.textContent.trim());
log("answer:", answer.slice(0, 300), `${((Date.now() - t0) / 1000).toFixed(1)} s`);
await page.waitForTimeout(1200);
await shot("04-answer");
fs.writeFileSync(path.join(OUT, "result.json"), JSON.stringify({ heard, answer, seconds: (Date.now() - t0) / 1000 }, null, 1));
if (!has("keep")) await app.close();
