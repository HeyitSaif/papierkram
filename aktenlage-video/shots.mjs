// Captures the real Aktenlage screens (1920x1200) for the video:  node shots.mjs [baseUrl]
// The app must run on 127.0.0.1:8787 with the synthetic corpus loaded. Writes assets/shots/*.jpg.
import { createRequire } from "node:module"; import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url"; import path from "node:path";
const require = createRequire(import.meta.url);
const { chromium } = require(process.env.PW || "/Users/mac/Documents/Work/RL/RSL-repo/simple-ai/node_modules/playwright-core");
const dir = path.dirname(fileURLToPath(import.meta.url));
const BASE = process.argv[2] || "http://127.0.0.1:8787";
const chrome = execFileSync("sh", ["-c", "ls -d ~/Library/Caches/ms-playwright/chromium-*/chrome-mac*/Google\\ Chrome\\ for\\ Testing.app/Contents/MacOS/Google\\ Chrome\\ for\\ Testing | tail -1"]).toString().trim();
const b = await chromium.launch({ executablePath: chrome });
const ctx = await b.newContext({ viewport: { width: 1920, height: 1200 }, deviceScaleFactor: 1 });
const p = await ctx.newPage();
const settle = async (ms = 900) => { await p.waitForLoadState("networkidle").catch(() => {}); await p.waitForTimeout(ms); };
const shot = async (name) => { await p.screenshot({ path: `${dir}/assets/shots/${name}.jpg`, type: "jpeg", quality: 90 }); console.log("shot", name); };
const go = async (hash, ms) => { await p.goto(`${BASE}/${hash}`); await settle(ms); };
const org = async (o, as) => { await p.goto(BASE); await p.evaluate(([o, as]) => { localStorage.org = o; localStorage.as = as; localStorage.bird = JSON.stringify({ x: 1840, y: 1100 }); }, [o, as]); };
const steps = JSON.parse(process.env.SHOTS || "null");

await org("kanzlei-hartmann", "dr.hartmann");
const plan = steps || [
  ["today", "#/"],
  ["search", "#/search?q=" + encodeURIComponent("Welche Zeugin hat den Wasserschaden gesehen?")],
  ["matter", "#/w/m_2026-0417?tab=tasks"],
  ["register", "#/register"],
  ["graph", "#/graph?ws=m_2026-0417&name=" + encodeURIComponent("Jens Krämer"), 2200],
  ["system", "#/system"],
  ["batch", "#/batch"],
  ["agent", "#/agent"],
];
for (const [name, hash, ms] of plan) { await go(hash, ms || 1200); await shot(name); }

// the floating bird: rest, hover, open
await go("#/", 1200);
const pill = p.locator("#birdpill");
await shot("bird-rest");
await pill.hover(); await p.waitForTimeout(600); await shot("bird-hover");
await pill.click(); await p.waitForTimeout(1500); await shot("bird-open");
await p.keyboard.press("Escape");

// a document: the scanned expert report, page with the witness
await go("#/search?q=" + encodeURIComponent("Zeugin Petra Albers Gutachten"), 1500);
const first = p.locator(".list a.row").first(); await first.click(); await settle(2000); await shot("document");
await p.locator('.tabs button[data-tab="stored"]').click(); await settle(1200); await shot("document-stored");

// ask with the local model
await p.goto(`${BASE}/#/ask?ws=m_2026-0417&q=` + encodeURIComponent("Bereite mich auf die Verhandlung am 3. Februar vor."));
await p.waitForSelector("#amodel:not(:empty)", { timeout: 120000 }); await settle(600); await shot("ask");

// the practice
await org("praxis-dr-krueger", "dr.krueger");
await go("#/workspaces", 1200); await shot("patients");
await go("#/w/p_P-1001", 1200); await shot("patient");
await go("#/search?q=" + encodeURIComponent("MRT Befund Knie"), 1500); await shot("patient-search");
await b.close();
