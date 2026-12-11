// Record the Mac app (the paper bird over the dashboard window) as a real screen video, then cut it with captions,
// fast-forwarded waits (labelled with the real time) and an optional macOS voice-over. Nothing is faked: every frame
// is the running app on a local brain; only waits are sped up.
//
//   node scripts/record.mjs --api=http://127.0.0.1:8772 --web=http://127.0.0.1:3007 --wav=q.wav --drop=<file> --out=<dir>
//
// Window 1280x800 at (40,110) screen points; the screen recording is cropped to exactly that window (Retina x2),
// so nothing else on the desktop is in the video. Needs: playwright-core (PLAYWRIGHT_CORE), ffmpeg, Screen Recording
// permission for the app that runs this. Scenes and voice lines: SCENES below; voice lines are filled in from the
// real answers after the run (see notes in the generated SHOTLIST.md).
import { spawn, execFileSync } from "node:child_process";
import { createRequire } from "node:module";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const arg = (k, d) => (process.argv.find((a) => a.startsWith(`--${k}=`)) || "").split("=").slice(1).join("=") || d;
const PW = process.env.PLAYWRIGHT_CORE || "/Users/mac/Documents/Work/RL/RSL-repo/simple-ai/node_modules/playwright-core";
const { _electron } = require(PW);
const FFMPEG = "/opt/homebrew/bin/ffmpeg";
const DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const OUT = path.resolve(arg("out", "/tmp/bird-video"));
const API = arg("api", "http://127.0.0.1:8765");
const WEB = arg("web", "http://127.0.0.1:3000");
const WAV = path.resolve(arg("wav"));
const DROP = path.resolve(arg("drop"));
const WIN = { x: 40, y: 110, w: 1280, h: 800 };
const SCALE = 2;
fs.mkdirSync(OUT, { recursive: true });
const log = (...a) => console.log(new Date().toISOString().slice(11, 19), ...a);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// fresh app data, with the bird placed inside the window's lower right
const userData = fs.mkdtempSync(path.join(os.tmpdir(), "bird-rec-"));
const inbox = path.join(userData, "Inbox");
fs.mkdirSync(inbox);
fs.writeFileSync(path.join(userData, "overlay-state.json"), JSON.stringify({ anchor: { x: WIN.x + WIN.w - 80, y: WIN.y + WIN.h - 70 }, dock: null }));

const app = await _electron.launch({
  executablePath: path.join(DIR, "node_modules/electron/dist/Electron.app/Contents/MacOS/Electron"),
  args: [DIR, `--api=${API}`],
  env: { ...process.env, PAPIERKRAM_USER_DATA: userData, PAPIERKRAM_FAKE_MIC: WAV, PAPIERKRAM_WEB: WEB, PAPIERKRAM_INBOX: inbox },
});
const bird = await app.firstWindow();
bird.on("console", (m) => m.type() === "error" && log("bird console:", m.text()));
await bird.waitForSelector("#mic", { state: "attached" });

// the dashboard window behind the bird, at exactly the recorded rectangle
const waitDash = app.waitForEvent("window", { predicate: (w) => /dashboard|:\d+\/?$/.test(w.url()) || true, timeout: 30000 });
await bird.evaluate(() => window.pk.openWeb(""));
let dash = await waitDash;
for (let i = 0; i < 60 && !/dashboard/.test(dash.url()); i++) { await sleep(250); dash = app.windows().find((w) => w !== bird && /dashboard/.test(w.url())) || dash; }
await app.evaluate(({ BrowserWindow }, r) => {
  const w = BrowserWindow.getAllWindows().find((x) => /dashboard/.test(x.webContents.getURL()));
  w.setBounds({ x: r.x, y: r.y, width: r.w, height: r.h });
  for (const x of BrowserWindow.getAllWindows()) x.webContents.setBackgroundThrottling(false);
  w.show();
}, WIN);
await dash.waitForSelector(".dk-overview", { timeout: 60000 });
await dash.waitForTimeout(2500);
await app.evaluate(({ BrowserWindow }) => { const b = BrowserWindow.getAllWindows()[0]; b.showInactive(); b.moveTop(); });

// No Screen Recording permission needed: grab both windows' pixels (the bird with its transparency) ~12 times a
// second from inside Electron, then lay the bird over the dashboard at its real position.
const FR = path.join(OUT, "frames");
fs.rmSync(FR, { recursive: true, force: true });
fs.mkdirSync(FR);
let grabbing = true;
let grabN = 0;
const frames = [];
const grabLoop = (async () => {
  while (grabning()) {
    const t0 = Date.now();
    try {
      const f = await app.evaluate(async ({ BrowserWindow }) => {
        const ws = BrowserWindow.getAllWindows();
        const dw = ws.find((w) => /dashboard/.test(w.webContents.getURL()));
        const bw = ws.find((w) => w.webContents.getURL().startsWith("file:"));
        const [di, bi] = await Promise.all([dw.webContents.capturePage(), bw.webContents.capturePage()]);
        return { d: di.resize({ width: 1920 }).toJPEG(88).toString("base64"), b: bi.toPNG().toString("base64"), bb: bw.getBounds(), db: dw.getBounds() };
      });
      const i = ++grabN;
      fs.writeFileSync(path.join(FR, `d${i}.jpg`), Buffer.from(f.d, "base64"));
      fs.writeFileSync(path.join(FR, `b${i}.png`), Buffer.from(f.b, "base64"));
      frames.push({ i, t: (Date.now() - (globalThis.T0 || Date.now())) / 1000, bb: f.bb, db: f.db });
    } catch (e) { if (grabbing) log("grab:", e.message.split("\n")[0]); }
    await sleep(Math.max(0, 80 - (Date.now() - t0)));
  }
})();
function grabning() { return grabbing; }
await sleep(1500);
const T0 = Date.now();
globalThis.T0 = T0;
frames.length = 0;
const marks = [];
const mark = (name, extra = {}) => { const t = (Date.now() - T0) / 1000; marks.push({ name, t, ...extra }); log("mark", name, t.toFixed(1)); };
const openCard = () => app.evaluate(({ BrowserWindow }) => BrowserWindow.getAllWindows()[0].webContents.send("shortcut:ask"));

try {
  mark("intro");
  await sleep(4000);

  // 1. Tom drops the payment reminder on the bird (the Inbox folder is what a Finder drop on the bird uses too)
  mark("drop");
  fs.copyFileSync(DROP, path.join(inbox, path.basename(DROP)));
  await bird.waitForSelector(".stamp, .ingest, [data-kind=ingest]", { timeout: 20000 }).catch(() => {});
  mark("reading");
  const tRead = Date.now();
  await bird.waitForFunction(() => /Filed|filed|EINGEGANGEN/.test(document.body.innerText), null, { timeout: 120000 }).catch(() => {});
  mark("filed", { wait_s: (Date.now() - tRead) / 1000 });
  await sleep(3500);

  // 2. the dashboard has the payment card ready (proactive)
  await app.evaluate(({ BrowserWindow }) => BrowserWindow.getAllWindows()[0].webContents.send("noop"));
  await dash.evaluate(() => window.scrollTo(0, 0));
  const tCard = Date.now();
  await dash.waitForFunction(() => /Pay 63,08/.test(document.body.innerText), null, { timeout: 60000 }).catch(() => {});
  mark("card", { wait_s: (Date.now() - tCard) / 1000 });
  const cardEl = await dash.$("text=Pay 63,08");
  if (cardEl) await cardEl.scrollIntoViewIfNeeded();
  await sleep(6000);

  // 2b. the other prepared cards: Blue Card checklist and the letter to the health insurer
  for (const [name, text] of [["checklist", "4 of 7"], ["letter", "Krankenkasse Spree"]]) {
    const el = await dash.$(`text=${text}`);
    if (el) await el.evaluate((n) => (n.closest("article") || n).scrollIntoView({ behavior: "smooth", block: "center" }));
    mark(name);
    await sleep(5000);
  }
  const de = await dash.$("text=Show the German letter");
  if (de) { await de.click().catch(() => {}); await sleep(3500); }
  await dash.evaluate(() => document.querySelector(".dk-main, main")?.scrollTo({ top: 0, behavior: "smooth" }));
  await sleep(1200);

  // 2c. find a file by typing a few letters
  const box = await dash.$(".dk-find-box input");
  if (box) {
    mark("search");
    await box.click();
    await box.type("rundfunk", { delay: 140 });
    await sleep(3500);
    await box.fill("");
    await dash.keyboard.press("Escape");
    await sleep(800);
  }

  // 3. what's due, from the bird
  await bird.evaluate(() => document.querySelector('[data-act="due"]').click());
  mark("due");
  await sleep(7000);
  const dueText = await bird.evaluate(() => document.querySelector("#body")?.innerText || "");

  // 4. Tom asks out loud
  await openCard();
  await sleep(1200);
  mark("ask");
  await bird.click("#mic");
  const tAsk = Date.now();
  await bird.waitForFunction(() => document.querySelector(".section-label") && !document.querySelector("#mic.on"), null, { timeout: 30000 });
  mark("asked", { wait_s: (Date.now() - tAsk) / 1000 });
  const heard = await bird.$eval(".section-label", (e) => e.textContent);
  const tAns = Date.now();
  await bird.waitForFunction(() => { const a = document.querySelector(".answer"); return a && !a.querySelector(".caret") && a.textContent.trim().length > 10; }, null, { timeout: 120000 });
  mark("answer", { wait_s: (Date.now() - tAns) / 1000 });
  const answer = await bird.$eval(".answer", (e) => e.textContent.trim());
  await sleep(7000);
  mark("end");
  fs.writeFileSync(path.join(OUT, "run.json"), JSON.stringify({ marks, heard, answer, due: dueText }, null, 1));
  log("heard:", heard); log("answer:", answer); log("due:", dueText.replace(/\n+/g, " | ").slice(0, 400));
} finally {
  grabbing = false;
  await grabLoop;
  fs.writeFileSync(path.join(OUT, "frames.json"), JSON.stringify(frames));
  await app.close().catch(() => {});
  fs.rmSync(userData, { recursive: true, force: true });
}
log("frames:", frames.length, "→ node scripts/compose.mjs --dir=" + OUT);
