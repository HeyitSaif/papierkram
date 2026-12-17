// Records a real walk through the running app, paced to the narration:  node walk.mjs  ->  demo/demo.mp4 + demo/markers.json
// Needs: the API on 127.0.0.1:8787 against a freshly seeded database (the two files in corpus/kanzlei-hartmann/_live
// not yet uploaded), the chat model on 8181, and assets/vo/vo.json from tts.py. Every person and file is test data.
// Frames come from Chrome's screencast (crisp JPEGs); a drawn cursor shows where the clicks land. The wait for the
// model's answer is cut out and the later markers shifted, so demo.mp4 and markers.json stay in step.
import { createRequire } from "node:module"; import { execFileSync } from "node:child_process";
import { mkdirSync, writeFileSync, readFileSync, rmSync } from "node:fs"; import { fileURLToPath } from "node:url"; import path from "node:path";
const require = createRequire(import.meta.url);
const { chromium } = require(process.env.PW || "/Users/mac/Documents/Work/RL/RSL-repo/simple-ai/node_modules/playwright-core");
const dir = path.dirname(fileURLToPath(import.meta.url)); const OUT = `${dir}/demo`; const FF = "/opt/homebrew/bin/ffmpeg";
const BASE = process.env.BASE || "http://127.0.0.1:8787"; const LIVE = path.resolve(dir, "../corpus/kanzlei-hartmann/_live");
const VO = JSON.parse(readFileSync(`${dir}/assets/vo/vo.json`, "utf8"));
rmSync(OUT, { recursive: true, force: true }); mkdirSync(`${OUT}/f`, { recursive: true });
const chrome = execFileSync("sh", ["-c", "ls -d ~/Library/Caches/ms-playwright/chromium-*/chrome-mac*/Google\\ Chrome\\ for\\ Testing.app/Contents/MacOS/Google\\ Chrome\\ for\\ Testing | tail -1"]).toString().trim();
const b = await chromium.launch({ executablePath: chrome });
const ctx = await b.newContext({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
await ctx.addInitScript(() => {
  addEventListener("DOMContentLoaded", () => {
    const c = document.createElement("div"); c.id = "__cur";
    c.innerHTML = `<svg viewBox="0 0 24 24" width="30" height="30"><path d="M4 2l15 9-7 1.6L8.6 20z" fill="#1A1714" stroke="#fff" stroke-width="1.6" stroke-linejoin="round"/></svg><i></i>`;
    c.style.cssText = "position:fixed;left:0;top:0;z-index:99999;pointer-events:none;transform:translate(1500px,600px);transition:none";
    const st = document.createElement("style");
    st.textContent = `#__cur i{position:absolute;left:-14px;top:-14px;width:28px;height:28px;border-radius:50%;border:2px solid #ED1C24;opacity:0}
      #__cur.down i{animation:__r .45s ease-out}@keyframes __r{from{opacity:.8;transform:scale(.4)}to{opacity:0;transform:scale(1.8)}}
      #__drag{position:fixed;z-index:99998;width:150px;border-radius:4px;box-shadow:0 18px 40px rgba(26,23,20,.3);pointer-events:none;transform:rotate(-5deg)}`;
    document.head.append(st); document.body.append(c);
    addEventListener("mousemove", (e) => { c.style.transform = `translate(${e.clientX}px,${e.clientY}px)`; const d = document.getElementById("__drag"); if (d) { d.style.left = e.clientX - 40 + "px"; d.style.top = e.clientY - 30 + "px"; } }, true);
    addEventListener("mousedown", () => { c.classList.remove("down"); void c.offsetWidth; c.classList.add("down"); }, true);
  });
});
const p = await ctx.newPage();
p.on("pageerror", (e) => console.log("pageerror", e.message));
await p.goto(BASE + "/");
await p.evaluate(() => { localStorage.org = "kanzlei-hartmann"; localStorage.as = "dr.hartmann"; localStorage.bird = JSON.stringify({ x: 1840, y: 990 }); });
await p.reload(); await p.waitForLoadState("networkidle"); await p.waitForTimeout(1500);

// ---- recording
const cdp = await ctx.newCDPSession(p); const frames = [];
cdp.on("Page.screencastFrame", ({ data, metadata, sessionId }) => { frames.push({ t: metadata.timestamp, data }); cdp.send("Page.screencastFrameAck", { sessionId }).catch(() => {}); });
const marks = {}; const now = () => Date.now() / 1000;
const mark = (k) => { marks[k] = now(); console.log("mark", k); };
await cdp.send("Page.startScreencast", { format: "jpeg", quality: 92, maxWidth: 1920, maxHeight: 1080, everyNthFrame: 1 });
mark("start");
let cx = 1500, cy = 600;
const move = async (x, y, ms = 700) => { const n = Math.max(8, Math.round(ms / 16)); await p.mouse.move(x, y, { steps: n }); cx = x; cy = y; };
const at = async (sel, ms) => { const el = typeof sel === "string" ? p.locator(sel).first() : sel; await el.waitFor({ state: "visible", timeout: 30000 }); const r = await el.boundingBox(); await move(r.x + Math.min(r.width / 2, 120), r.y + r.height / 2, ms); return el; };
const click = async (sel, ms) => { await at(sel, ms); await p.mouse.down(); await p.waitForTimeout(70); await p.mouse.up(); };
const type = async (text) => { // quick, even typing: a few keys, then the rest in short bursts
  await p.keyboard.type(text.slice(0, 4), { delay: 35 });
  for (let i = 4; i < text.length; i += 6) { await p.keyboard.insertText(text.slice(i, i + 6)); await p.waitForTimeout(45); } };
const wait = (ms) => p.waitForTimeout(ms);
// One narrated step: run the actions, then hold until the line (plus a breath) has been spoken.
const step = async (k, fn, hold = 0.5) => { mark(k); const t0 = now(); await fn(); const left = t0 + VO[k].dur + hold - now(); if (left > 0) await wait(left * 1000); };
const rail = (name) => p.locator(".rail a", { hasText: name });
// A real drop on the bird's drop zone with the file's bytes, and a thumbnail riding the cursor on the way there.
const dropFile = async (file, thumb) => {
  await click("#birdpill", 600); await p.locator("#bdrop").waitFor();
  const b64 = readFileSync(`${LIVE}/${file}`).toString("base64");
  await move(760, 520, 400);
  await p.evaluate((src) => { const i = document.createElement("img"); i.id = "__drag"; i.src = src; i.style.left = "720px"; i.style.top = "490px"; document.body.append(i); }, thumb);
  await wait(500);
  await at("#bdrop", 1100);
  await p.evaluate(({ b64, file }) => {
    const bytes = Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));
    const type = file.endsWith(".jpg") ? "image/jpeg" : "message/rfc822";
    const dt = new DataTransfer(); dt.items.add(new File([bytes], file, { type }));
    const z = document.getElementById("bdrop");
    for (const ev of ["dragenter", "dragover", "drop"]) z.dispatchEvent(new DragEvent(ev, { dataTransfer: dt, bubbles: true, cancelable: true }));
    document.getElementById("__drag")?.remove();
  }, { b64, file });
};
const thumbOf = (f, mime) => `data:${mime};base64,${readFileSync(f).toString("base64")}`;
const orderThumb = thumbOf(`${dir}/assets/pages/order.jpg`, "image/jpeg");
const mailThumb = "data:image/svg+xml;base64," + Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" width="300" height="200"><rect width="300" height="200" rx="10" fill="#FFFDF8" stroke="#BDB3A2"/><path d="M20 30 L150 110 L280 30" fill="none" stroke="#1A1714" stroke-width="5"/><text x="20" y="175" font-family="Menlo" font-size="20" fill="#1A1714">anfrage_jens_kramer.eml</text></svg>`).toString("base64");

// d1: Today, on Atlas
await step("d1", async () => {
  await wait(1200); await at(".dbbadge", 900); await wait(1500);
  await at(".list .binder.red", 1000); await wait(1400);
  await move(cx + 30, cy + 110, 700);
});
// d2 + d3: a photographed court order, dropped on the clerk
await step("d2", async () => { await dropFile("2026-12-09_landgericht_verfuegung_foto.jpg", orderThumb); }, 0.3);
await step("d3", async () => {
  await wait(2500); await p.keyboard.press("Escape"); await wait(400);
  await click(rail("Today"), 700); await p.locator(".list li", { hasText: "23.12.2026" }).first().waitFor({ timeout: 20000 }); await wait(300);
  const due = p.locator(".list li", { hasText: "23.12.2026" }).first();
  await at(due, 900); await wait(800);
  const filed = p.locator(".list li", { hasText: "Verfügung" }).first();
  if (await filed.count()) await at(filed, 900);
});
// d4 + d5: an e-mail from a possible new client, and the conflict
await step("d4", async () => { await dropFile("2026-12-17_anfrage_jens_kramer.eml", mailThumb); }, 0.2);
await step("d5", async () => {
  await wait(1800); await p.keyboard.press("Escape");
  await click(rail("Graph"), 800); await wait(900);
  await click("#cn", 600); await p.fill("#cn", ""); await type("Jens Krämer"); await wait(250);
  await click("#cf button", 500); await wait(1400);
  await at("#cres .binder", 800);
});
// d6: search
await step("d6", async () => {
  await click("#q", 800); await type("Welche Zeugin hat den Wasserschaden gesehen?"); await p.keyboard.press("Enter");
  await wait(1800); await at(".list a.row", 900); await wait(700); await p.mouse.wheel(0, 300);
});
// d7: ask; the wait for the model is cut out of the video
await step("d7", async () => {
  await click(rail("Ask"), 800); await wait(700);
  await p.selectOption("#ascope", "m_2026-0417");
  await click("#aq", 600); await type("Bereite mich auf die Verhandlung am 3. Februar vor.");
  await click("#af button.btn", 500); await wait(1100);
  mark("cut_in"); await p.waitForSelector("#amodel:not(:empty)", { timeout: 120000 }); mark("cut_out");
  await wait(600); await at("#ans", 900); await p.mouse.wheel(0, 260); await wait(900);
}, 1.2);
// d8: the practice and a patient
await step("d8", async () => {
  await at("#org", 700); await p.selectOption("#org", "praxis-dr-krueger"); await wait(1500);
  await click(rail("Patients"), 800); await wait(900);
  await click(p.locator("a", { hasText: "Mustermann" }).first(), 800); await wait(1200);
  await move(cx + 200, cy + 160, 900);
});
// d9: a lab report as stored: ciphertext, and its access log
await step("d9", async () => {
  await click(p.locator("#wbody a", { hasText: /Labor|Befund/ }).first(), 700); await wait(1300);
  await click('.tabs button[data-tab="stored"]', 600); await wait(1300);
  await click('.tabs button[data-tab="access"]', 600); await wait(600);
}, 0.4);
// d10: one click from Atlas to the firm's own server
await step("d10", async () => {
  await click(rail("Today"), 600); await p.locator(".list li").first().waitFor({ timeout: 20000 }); await wait(500);
  await click("#dbbadge", 800); await wait(700);
  await click('.menu button[data-t="local"]', 700); await wait(2200);
  await at("#dbbadge", 600); await wait(800);
}, 1.0);
mark("end");
await cdp.send("Page.stopScreencast"); await wait(300); await b.close();

// ---- frames -> demo.mp4, with the model's wait cut out
const cutIn = marks.cut_in + 0.25, cutOut = marks.cut_out - 0.15, cut = Math.max(0, cutOut - cutIn);
const shift = (t) => (t >= cutOut ? t - cut : t);
const kept = frames.filter((f) => f.t < cutIn || f.t >= cutOut).map((f) => ({ ...f, t: shift(f.t) - marks.start }));
let list = "";
kept.forEach((f, i) => { const name = `f/${String(i).padStart(5, "0")}.jpg`; writeFileSync(`${OUT}/${name}`, Buffer.from(f.data, "base64"));
  const next = i + 1 < kept.length ? kept[i + 1].t : marks.end - marks.start + 0.5; list += `file '${name}'\nduration ${Math.max(0.001, next - f.t).toFixed(4)}\n`; });
list += `file 'f/${String(kept.length - 1).padStart(5, "0")}.jpg'\n`;
writeFileSync(`${OUT}/frames.txt`, list);
const first = kept[0].t;  // the first frame may come a moment after "start": pad the head with it
execFileSync(FF, ["-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", `${OUT}/frames.txt`, "-vf", `tpad=start_duration=${Math.max(0, first).toFixed(3)}:start_mode=clone,fps=30,format=yuv420p`,
  "-c:v", "libx264", "-preset", "medium", "-crf", "16", `${OUT}/demo.mp4`], { cwd: OUT });
const rel = Object.fromEntries(Object.entries(marks).filter(([k]) => !k.startsWith("cut")).map(([k, v]) => [k, +(shift(v) - marks.start).toFixed(2)]));
writeFileSync(`${OUT}/markers.json`, JSON.stringify({ ...rel, cut: +cut.toFixed(2) }, null, 1));
rmSync(`${OUT}/f`, { recursive: true, force: true });
console.log("demo", rel.end, "s, cut", cut.toFixed(1), "s,", kept.length, "frames");
