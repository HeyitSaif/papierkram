#!/usr/bin/env node
// Automated, captioned, narrated demo video of Papierkram (test data only): one take per story, then a 2:00 master.
//
//   node scripts/record_demo/record.mjs --all                    record expat, household, patient, lawyer, then cut the master
//   node scripts/record_demo/record.mjs --story household        record one take (and cut it on its own into takes/)
//   node scripts/record_demo/record.mjs --master <run> <run> ... cut the master again from earlier runs (no recording)
//   options: --voice Samantha  --rate 165  --keep (leave the test servers up)  --out notes/video-2026-12-11
//
// It never touches the live :8765 / :3000 pair or data/brains: each take copies data/brains/<story> to
// /private/tmp/papierkram-record/<story>-<time>/brain, starts its own API (first free port from 8779) and web (from 3009)
// on 127.0.0.1 with the built .next, runs the story's setup (expat: the Rundfunkbeitrag reminder leaves the copy, so it can
// arrive on camera), records, and stops both servers.
// Frames come from the Chrome DevTools screencast (1920x1080 JPEGs with timestamps). Model waits are fast-forwarded in
// ffmpeg with a visible "fast-forward xN, real time N s" label. Every frame is the real app; no answer is faked.
// Needs: playwright-core (absolute path below, nothing installed), Chrome for Testing 1223 or Google Chrome, ffmpeg, `say`.
import { spawn, execFileSync } from "node:child_process";
import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { MASTER, STORIES } from "./shots.mjs";
import { OVERLAY_CSS, SLIDES_HTML, overlayInit } from "./slides.mjs";

const require = createRequire(import.meta.url);
const { chromium } = require("/Users/mac/Documents/Work/RL/RSL-repo/simple-ai/node_modules/playwright-core");
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const FFMPEG = "/opt/homebrew/bin/ffmpeg", FFPROBE = "/opt/homebrew/bin/ffprobe";
const CHROME_1223 = `${process.env.HOME}/Library/Caches/ms-playwright/chromium-1223/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing`;
const FONT = "/System/Library/Fonts/Supplemental/Arial Bold.ttf";
const W = 1600, H = 900, DSF = 1.2, FPS = 30; // 1600x900 CSS px at 1.2 = 1920x1080 frames
const LEAD = 0.3, TAIL = 0.55; // seconds of picture before / after each narration line
const TMP = "/private/tmp/papierkram-record";

const argv = process.argv.slice(2);
const arg = (k, d) => { const i = argv.indexOf(k); return i >= 0 ? argv[i + 1] : d; };
const has = (k) => argv.includes(k);
const VOICE = arg("--voice", "Samantha"), RATE = Number(arg("--rate", "165"));
const OUT = path.resolve(ROOT, arg("--out", "notes/video-2026-12-11"));
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const log = (...a) => console.log(new Date().toTimeString().slice(0, 8), ...a);
const sh = (cmd, args, opts = {}) => execFileSync(cmd, args, { stdio: ["ignore", "pipe", "pipe"], maxBuffer: 1 << 26, ...opts }).toString();
const dur = (f) => Number(sh(FFPROBE, ["-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]).trim());
const waitOut = (w) => Math.min(w, Math.max(1.6, w / 8)); // a model wait of w seconds is shown in this many seconds
const shotById = Object.fromEntries(Object.values(STORIES).flatMap((s) => s.shots).map((s) => [s.id, s]));
const mmss = (x) => `${Math.floor(x / 60)}:${String(Math.floor(x % 60)).padStart(2, "0")}`;

// ---------- 1. test servers on a copy of the brain ----------
function freePort(from, to) {
  for (let p = from; p <= to; p++) {
    try { sh("lsof", ["-tiTCP:" + p, "-sTCP:LISTEN"]); } catch { return p; } // lsof exits 1 when nothing listens
  }
  throw new Error(`no free port ${from}-${to}`);
}
async function until(fn, ms, what) {
  const t = Date.now();
  while (Date.now() - t < ms) { try { if (await fn()) return; } catch {} await sleep(400); }
  throw new Error("timed out: " + what);
}
const j = (url, opt) => fetch(url, opt).then((r) => { if (!r.ok) throw new Error(url + " " + r.status); return r.json(); });

async function prep(run, story) {
  const src = path.join(ROOT, STORIES[story].brain), brain = path.join(run, "brain");
  fs.cpSync(src, brain, { recursive: true, filter: (s) => !/brain\.sqlite(-wal|-shm)?$/.test(s) });
  sh("sqlite3", [path.join(src, ".index/brain.sqlite"), `.backup ${path.join(brain, ".index/brain.sqlite")}`]);
  const apiPort = freePort(8779, 8799), webPort = freePort(3009, 3029);
  const api = `http://127.0.0.1:${apiPort}`, web = `http://127.0.0.1:${webPort}`;
  const procs = [];
  const start = (cmd, args, cwd, env, logf) => {
    const out = fs.openSync(logf, "a");
    const p = spawn(cmd, args, { cwd, env: { ...process.env, ...env }, stdio: ["ignore", out, out], detached: true });
    procs.push(p); return p;
  };
  try {
    log(`API ${api} on ${brain}`);
    start("uv", ["run", "uvicorn", "papierkram.api:app", "--host", "127.0.0.1", "--port", String(apiPort)],
      path.join(ROOT, "papierkram-api"), { PAPIERKRAM_BRAIN: brain }, path.join(run, "api.log"));
    await until(() => j(api + "/health").then((d) => d.ok), 40000, "API health");
    await sleep(3000); // proactive.startup rebuilds links and cards
    if (STORIES[story].setup) await STORIES[story].setup({ api, j });
    const cards = (await j(api + "/drafts")).drafts.map((c) => `${c.status}: ${c.title}`);
    log("cards:", cards);
    const bf = path.join(ROOT, "papierkram-web/.next/BUILD_ID");
    const build = { id: fs.readFileSync(bf, "utf8").trim(), at: fs.statSync(bf).mtime.toISOString() };
    log(`web ${web} (build ${build.id}, ${fs.statSync(bf).mtime.toTimeString().slice(0, 8)})`);
    start("npx", ["next", "start", "--hostname", "127.0.0.1", "--port", String(webPort)],
      path.join(ROOT, "papierkram-web"), { BRAIN_URL: api }, path.join(run, "web.log"));
    await until(() => fetch(web + "/dashboard").then((r) => r.ok), 40000, "web");
    return { api, web, procs, cards, build };
  } catch (e) { stop(procs); throw e; }
}
function stop(procs) { for (const p of procs) { try { process.kill(-p.pid, "SIGTERM"); } catch {} } }

// ---------- 2. narration ----------
function narrate(run, shots) {
  const dir = path.join(run, "voice"); fs.mkdirSync(dir, { recursive: true });
  return shots.map((s, i) => {
    const f = path.join(dir, `${String(i).padStart(2, "0")}_${s.id}.aiff`);
    sh("say", ["-v", VOICE, "-r", String(RATE), "-o", f, s.say || s.voice]);
    return { id: s.id, file: f, len: dur(f) };
  });
}

// ---------- 3. record ----------
async function record(run, srv, shots, voice) {
  const framesDir = path.join(run, "frames"); fs.mkdirSync(framesDir, { recursive: true });
  const own = fs.existsSync(CHROME_1223);
  const browser = await chromium.launch({ headless: true, ...(own ? { executablePath: CHROME_1223 } : { channel: "chrome" }) });
  const ctx = await browser.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: DSF, locale: "en-GB", timezoneId: "Europe/Berlin" });
  await ctx.addInitScript(overlayInit, { css: OVERLAY_CSS, html: SLIDES_HTML });
  const page = await ctx.newPage();
  page.on("pageerror", (e) => log("pageerror", e.message.slice(0, 200)));
  await page.goto(srv.web + "/dashboard", { waitUntil: "networkidle" });
  await page.waitForSelector(".dk-root", { timeout: 30000 });
  await page.waitForSelector(".tc-wrap", { timeout: 8000 }).catch(() => log("  no cards section on this brain"));
  if (shots.some((s) => s.id === "hook")) await page.evaluate(() => window.__rec.pile());
  if (shots[0].id === "hook") await page.evaluate(() => window.__rec.slide("hook"));
  await sleep(800);

  const frames = []; let writing = Promise.resolve(), n = 0;
  const cdp = await ctx.newCDPSession(page);
  cdp.on("Page.screencastFrame", (f) => {
    const file = path.join(framesDir, `f${String(++n).padStart(6, "0")}.jpg`);
    frames.push({ ts: f.metadata.timestamp, file });
    writing = writing.then(() => fs.promises.writeFile(file, Buffer.from(f.data, "base64")));
    cdp.send("Page.screencastFrameAck", { sessionId: f.sessionId }).catch(() => {});
  });
  await cdp.send("Page.startScreencast", { format: "jpeg", quality: 90, maxWidth: W * DSF, maxHeight: H * DSF, everyNthFrame: 1 });
  // a 4 fps heartbeat (an invisible 1px change) so still screens still produce frames
  await page.evaluate(() => { const d = document.createElement("div"); d.style.cssText = "position:fixed;left:0;top:0;width:1px;height:1px;z-index:2147483647;opacity:.01;background:#000"; document.body.appendChild(d); let k = 0; setInterval(() => { d.style.opacity = (k++ % 2) ? ".01" : ".02"; }, 250); });
  await sleep(600);

  const now = () => Date.now() / 1000;
  const marks = [], shotWaits = [], shotZooms = [], notes = {};
  const lastAnswer = () => page.evaluate(() => [...document.querySelectorAll(".dk-chat-body .pk-fade.py-1\\.5:not(.justify-end)")].pop()?.innerText || "");
  const h = {
    page, sleep, abs: (p) => path.join(ROOT, p),
    slide: (name) => page.evaluate((x) => window.__rec.slide(x), name),
    spot: async (s, instant) => { const ok = await page.evaluate(([x, i]) => window.__rec.spot(x, i), [s, !!instant]); if (!ok && s) log("  spot not found:", JSON.stringify(s)); await sleep(instant ? 150 : 450); },
    // zoom the editor's frame onto these elements (union box) from now until the next zoom/unzoom
    zoom: async (specs) => { const r = await page.evaluate((x) => window.__rec.rect(x), specs); if (!r) log("  zoom target not found:", JSON.stringify(specs)); shotZooms.push({ t: now(), rect: r }); },
    unzoom: async () => { shotZooms.push({ t: now(), rect: null }); },
    tag: (t) => page.evaluate((x) => window.__rec.tag(x), t),
    click: async (s) => { await page.locator(s).first().click({ timeout: 8000 }); },
    attach: async (file) => {
      const [fc] = await Promise.all([page.waitForEvent("filechooser", { timeout: 8000 }), page.locator(".dk-chat [title='Add files to the brain']").first().click()]);
      await fc.setFiles(file);
    },
    clearChip: async () => { // the upload went to the brain on attach; drop the pending chip so the next question is clean
      const x = page.locator(".dk-chat form .rounded-chip button").first();
      if (await x.count()) await x.click().catch(() => {});
    },
    wait: async (what, fn) => { const w0 = now(); const end = await fn(); const w1 = typeof end === "number" ? Math.min(end, now()) : now(); shotWaits.push([w0, w1]); log(`  wait ${what}: ${(w1 - w0).toFixed(1)} s`); },
    ask: async (q) => {
      await h.clearChip();
      const box = page.locator(".dk-chat textarea").first();
      await page.evaluate(() => window.__rec.spot(".dk-chat form"));
      await box.click();
      await box.pressSequentially(q, { delay: 62 });
      await sleep(500);
      const before = await page.evaluate(() => document.querySelector(".dk-chat-body").innerText.length);
      await box.press("Enter");
      await page.evaluate(() => window.__rec.spot(null));
      await h.wait("answer", async () => { // ends when the answer text last changed (a stream that hangs open is not counted)
        let last = "", changed = now(); const t = Date.now();
        while (Date.now() - t < 150000) {
          await sleep(400);
          const s = await page.evaluate(() => ({ txt: document.querySelector(".dk-chat-body").innerText, busy: !!document.querySelector(".dk-chat [title='Stop']") }));
          if (s.txt !== last) { last = s.txt; changed = now(); continue; }
          const grown = s.txt.length > before + q.length + 40;
          if (grown && ((!s.busy && now() - changed >= 1.6) || now() - changed >= 8)) break;
        }
        return changed + 0.3;
      });
      await page.evaluate(() => { const m = [...document.querySelectorAll(".dk-chat-body .pk-fade.py-1\\.5:not(.justify-end)")].pop(); if (m) { m.scrollIntoView({ block: "nearest" }); m.classList.add("rec-spot"); } });
      notes[q] = await lastAnswer();
      log("  answer:", notes[q].slice(0, 400).replace(/\n+/g, " | "));
    },
  };

  for (let i = 0; i < shots.length; i++) {
    const s = shots[i], v = voice[i];
    shotWaits.length = 0; shotZooms.length = 0;
    if (s.pre) await s.pre(h);
    const t0 = now();
    await page.evaluate((t) => window.__rec.caption(t), s.caption);
    log(`shot ${s.id} (voice ${v.len.toFixed(1)} s)`);
    await s.run(h);
    // hold until the cut shot covers its narration: real time minus the waits, plus their fast-forwarded length
    const waited = shotWaits.reduce((a, [a0, a1]) => a + (a1 - a0), 0), shown = shotWaits.reduce((a, [a0, a1]) => a + waitOut(a1 - a0), 0);
    const need = (s.lead ?? LEAD) + v.len + (s.tail ?? TAIL) - ((now() - t0) - waited + shown);
    if (need > 0) await sleep(need * 1000);
    marks.push({ id: s.id, t0, t1: now(), waits: shotWaits.map((w) => [...w]), zooms: shotZooms.map((z) => ({ ...z })) });
    await page.evaluate(() => window.__rec.tag(""));
    if (s.id === "card" || s.id === "household" || s.id === "patient") notes[s.id] = await page.evaluate(() => [...document.querySelectorAll("article.tc-card")].map((c) => c.innerText).join("\n----\n"));
  }
  await sleep(300);
  await cdp.send("Page.stopScreencast").catch(() => {});
  await writing;
  await page.screenshot({ path: path.join(run, "last.png") });
  await browser.close();
  const end = now();
  fs.writeFileSync(path.join(run, "frames.json"), JSON.stringify({ frames: frames.map((f) => ({ ts: f.ts, file: path.basename(f.file) })), end }));
  fs.writeFileSync(path.join(run, "marks.json"), JSON.stringify(marks, null, 1));
  fs.writeFileSync(path.join(run, "notes.json"), JSON.stringify(notes, null, 1));
  log(`${frames.length} frames over ${(end - frames[0].ts).toFixed(1)} s`);
}

async function take(story) {
  const only = arg("--only")?.split(",");
  const shots = STORIES[story].shots.filter((s) => !only || only.includes(s.id));
  const RUN = `${TMP}/${story}-${new Date().toTimeString().slice(0, 8).replace(/:/g, "")}`;
  fs.mkdirSync(RUN, { recursive: true });
  log(`== take ${story}: ${RUN}`);
  const voice = narrate(RUN, shots);
  fs.writeFileSync(path.join(RUN, "voice.json"), JSON.stringify(voice, null, 1));
  log("narration", voice.reduce((a, v) => a + v.len, 0).toFixed(1), "s:", voice.map((v) => `${v.id} ${v.len.toFixed(1)}`).join(", "));
  let srv;
  try {
    srv = await prep(RUN, story);
    fs.writeFileSync(path.join(RUN, "server.json"), JSON.stringify({ story, api: srv.api, web: srv.web, cards: srv.cards, build: srv.build, voice: VOICE, rate: RATE }, null, 1));
    await record(RUN, srv, shots, voice);
  } finally {
    if (srv && !has("--keep")) { stop(srv.procs); log("test servers stopped"); }
  }
  return RUN;
}

// ---------- 4. edit: cut shots (from one or more runs) into one video ----------
function rawOf(run) {
  const raw = path.join(run, "raw.mp4");
  if (fs.existsSync(raw)) return raw;
  const { frames, end } = JSON.parse(fs.readFileSync(path.join(run, "frames.json"), "utf8"));
  const list = frames.map((f, i) => `file '${path.join(run, "frames", f.file)}'\nduration ${Math.max(0.001, ((frames[i + 1]?.ts ?? end) - f.ts)).toFixed(4)}`).join("\n")
    + `\nfile '${path.join(run, "frames", frames.at(-1).file)}'\n`;
  fs.writeFileSync(path.join(run, "frames.txt"), list);
  log("raw video", run);
  sh(FFMPEG, ["-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", path.join(run, "frames.txt"), "-vf", `fps=${FPS},scale=1920:1080:flags=lanczos,format=yuv420p`,
    "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", raw]);
  return raw;
}
function loadRun(run) {
  return {
    run, raw: rawOf(run), T0: JSON.parse(fs.readFileSync(path.join(run, "frames.json"), "utf8")).frames[0].ts,
    marks: JSON.parse(fs.readFileSync(path.join(run, "marks.json"), "utf8")),
    voice: JSON.parse(fs.readFileSync(path.join(run, "voice.json"), "utf8")),
  };
}

async function cut(runs, order, outDir, name) {
  const loaded = runs.map(loadRun);
  const find = (id) => { for (const r of loaded) { const i = r.marks.findIndex((m) => m.id === id); if (i >= 0) return { r, m: r.marks[i], v: r.voice.find((v) => v.id === id) }; } return null; };
  const work = path.join(TMP, `cut-${name}-${Date.now()}`); fs.mkdirSync(work, { recursive: true });
  const pieces = [], shots = [];
  let tOut = 0, k = 0;
  // zoom: crop the app area (above the caption bar) around a CSS-px box, keep the caption strip as it is
  const AW = 1920, AH = 970, CAPY = 970;
  const crop = (rc) => {
    const S = DSF, A = AW / AH, pad = 30 * S;
    let w = rc.w * S + 2 * pad, h = rc.h * S + 2 * pad;
    const cx = rc.x * S + rc.w * S / 2, cy = rc.y * S + rc.h * S / 2;
    if (w / h > A) h = w / A; else w = h * A;
    if (w < AW / 1.8) { w = AW / 1.8; h = w / A; }
    if (w > AW) { w = AW; h = AH; }
    const x = Math.min(Math.max(0, cx - w / 2), AW - w), y = Math.min(Math.max(0, cy - h / 2), AH - h);
    return [w, h, x, y].map((v) => Math.round(v / 2) * 2);
  };
  const enc = (r, from, to, speed, label, padTo, rect) => {
    const f = path.join(work, `p${String(k++).padStart(3, "0")}.mp4`);
    let fc = `[0:v]setpts=(PTS-STARTPTS)/${speed.toFixed(4)},fps=${FPS}[b]`, last = "b";
    if (rect) { const [w, h, x, y] = crop(rect); fc += `;[b]split[z1][z2];[z1]crop=${w}:${h}:${x}:${y},scale=${AW}:${AH}:flags=lanczos[top];[z2]crop=${AW}:${1080 - CAPY}:0:${CAPY}[bot];[top][bot]vstack[z]`; last = "z"; }
    const inputs = ["-ss", (from - r.T0).toFixed(3), "-to", (to - r.T0).toFixed(3), "-i", r.raw];
    if (label) { inputs.push("-loop", "1", "-i", labels[label]); fc += `;[${last}][1:v]overlay=W-w-36:28:shortest=1[l]`; last = "l"; }
    if (padTo) { fc += `;[${last}]tpad=stop_mode=clone:stop_duration=${padTo.toFixed(3)}[p]`; last = "p"; }
    sh(FFMPEG, ["-y", "-v", "error", ...inputs, "-filter_complex", fc, "-map", `[${last}]`, "-an",
      "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", "-r", String(FPS), f]);
    pieces.push(f); return dur(f);
  };
  // fast-forward labels, rendered once as PNGs (this ffmpeg has no drawtext)
  const labels = {};
  const ff = (w) => { const sp = w / waitOut(w); return sp > 1.05 ? `fast-forward x${Math.round(sp)} · real time ${Math.round(w)} s` : null; };
  const want = [...new Set(order.map(find).filter(Boolean).flatMap(({ m }) => m.waits.map(([a, b]) => ff(b - a))).filter(Boolean))];
  if (want.length) {
    const b = await chromium.launch({ headless: true, ...(fs.existsSync(CHROME_1223) ? { executablePath: CHROME_1223 } : { channel: "chrome" }) });
    const pg = await b.newPage({ deviceScaleFactor: DSF });
    for (const [i, t] of want.entries()) {
      await pg.setContent(`<div id=l style="display:inline-block;padding:10px 18px;border-radius:10px;background:rgba(22,21,15,.86);color:#fff;font:600 24px/1.2 -apple-system,system-ui,sans-serif">&#9193; ${t}</div>`);
      labels[t] = path.join(work, `label${i}.png`);
      await pg.locator("#l").screenshot({ path: labels[t], omitBackground: true });
    }
    await b.close();
  }
  for (const id of order) {
    const hit = find(id);
    if (!hit) { log(`  (no take has shot ${id}, skipped)`); continue; }
    const { r, m, v } = hit;
    const parts = []; let cur = m.t0;
    for (const [w0, w1] of m.waits) {
      if (w0 > cur) parts.push([cur, w0, 1, null]);
      parts.push([w0, w1, (w1 - w0) / waitOut(w1 - w0), ff(w1 - w0)]);
      cur = w1;
    }
    parts.push([cur, m.t1, 1, null]);
    // split at zoom changes; each piece keeps the zoom active at its start
    const zs = (m.zooms || []).slice().sort((a, b) => a.t - b.t);
    const zoomAt = (t) => { let z = null; for (const e of zs) if (e.t <= t + 1e-3) z = e.rect; return z; };
    const split = [];
    for (const [f, t, sp, lab] of parts) {
      const cuts = [f, ...zs.map((e) => e.t).filter((x) => x > f + 0.05 && x < t - 0.05), t];
      for (let c = 0; c < cuts.length - 1; c++) split.push([cuts[c], cuts[c + 1], sp, lab, zoomAt(cuts[c])]);
    }
    const sd = shotById[id], lead = sd.lead ?? LEAD, tail = sd.tail ?? TAIL;
    const planned = split.reduce((a, [f, t, sp]) => a + (t - f) / sp, 0), want = lead + v.len + tail;
    let got = 0;
    split.forEach(([f, t, sp, lab, rect], pi) => { got += enc(r, f, t, sp, lab, pi === split.length - 1 && want > planned ? want - planned + 0.05 : 0, rect); });
    shots.push({ id, start: tOut, dur: got, lead, voice: v.len, voiceFile: v.file, waits: m.waits.map(([a, b]) => +(b - a).toFixed(1)), run: r.run });
    tOut += got;
  }
  log(`${name}: ${tOut.toFixed(1)} s`);
  fs.writeFileSync(path.join(work, "pieces.txt"), pieces.map((p) => `file '${p}'`).join("\n"));
  const silent = path.join(work, "video.mp4");
  sh(FFMPEG, ["-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", path.join(work, "pieces.txt"), "-c", "copy", silent]);
  const alist = shots.map((s, i) => {
    const f = path.join(work, `a${String(i).padStart(2, "0")}.wav`);
    sh(FFMPEG, ["-y", "-v", "error", "-i", s.voiceFile, "-af", `aresample=48000,adelay=${Math.round(s.lead * 1000)},apad=whole_dur=${s.dur.toFixed(3)},atrim=0:${s.dur.toFixed(3)}`, "-ac", "1", "-c:a", "pcm_s16le", f]);
    return `file '${f}'`;
  });
  fs.writeFileSync(path.join(work, "audio.txt"), alist.join("\n"));
  const wav = path.join(work, "voice.wav");
  sh(FFMPEG, ["-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", path.join(work, "audio.txt"), "-c:a", "pcm_s16le", wav]);
  fs.mkdirSync(outDir, { recursive: true });
  const final = path.join(outDir, `${name}.mp4`), noVoice = path.join(outDir, `${name}_captions_only.mp4`);
  sh(FFMPEG, ["-y", "-v", "error", "-i", silent, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-shortest", "-movflags", "+faststart", final]);
  sh(FFMPEG, ["-y", "-v", "error", "-i", silent, "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-shortest", "-movflags", "+faststart", noVoice]);
  const ts = (x) => { const ms = Math.round(x * 1000); const p = (n, w = 2) => String(n).padStart(w, "0"); return `${p(Math.floor(ms / 3600000))}:${p(Math.floor(ms / 60000) % 60)}:${p(Math.floor(ms / 1000) % 60)},${p(ms % 1000, 3)}`; };
  fs.writeFileSync(path.join(outDir, `${name}.srt`), shots.map((s, i) => `${i + 1}\n${ts(s.start + s.lead)} --> ${ts(Math.min(s.start + s.dur - 0.05, s.start + s.lead + s.voice + 0.2))}\n${shotById[s.id].voice}\n`).join("\n"));
  const md = [`# Shot list: ${name}`, "", `Generated by \`scripts/record_demo/record.mjs\`. Voice: macOS ${VOICE} at ${RATE} wpm. Length ${mmss(tOut)} (${tOut.toFixed(1)} s).`,
    `Takes: ${[...new Set(shots.map((s) => s.run))].map((x) => "`" + x + "`").join(", ")}`, "",
    "| Time | Shot | Caption on screen | Voice | Real model wait |", "|---|---|---|---|---|",
    ...shots.map((s) => `| ${mmss(s.start)} | ${s.id} | ${shotById[s.id].caption} | ${shotById[s.id].voice} | ${s.waits.length ? s.waits.map((w) => w + " s").join(", ") + " (fast-forwarded, labelled)" : ""} |`)].join("\n");
  fs.writeFileSync(path.join(outDir, `${name}_SHOTLIST.md`), md + "\n");
  const still = path.join(work, "stills"); fs.mkdirSync(still, { recursive: true });
  const full = path.join(outDir, "stills"); if (name === "papierkram_demo") fs.mkdirSync(full, { recursive: true });
  for (const s of shots) {
    sh(FFMPEG, ["-y", "-v", "error", "-ss", (s.start + s.dur * 0.85).toFixed(2), "-i", final, "-frames:v", "1", "-vf", "scale=960:-1", path.join(still, `${s.id}.jpg`)]);
    if (name === "papierkram_demo") sh(FFMPEG, ["-y", "-v", "error", "-ss", (s.start + s.dur * 0.85).toFixed(2), "-i", final, "-frames:v", "1", "-q:v", "3", path.join(full, `${String(shots.indexOf(s) + 1).padStart(2, "0")}_${s.id}.jpg`)]);
  }
  log(`done: ${final} (${dur(final).toFixed(1)} s) + captions-only + .srt + shot list; stills in ${still}`);
  return { final, len: tOut, work };
}

// ---------- main ----------
if (has("--probe")) { // prep a story, print its cards and due list, screenshot the dashboard top to bottom, stop
  const story = arg("--probe"), run = `${TMP}/probe-${story}-${Date.now()}`; fs.mkdirSync(run, { recursive: true });
  const srv = await prep(run, story);
  try {
    const due = await j(srv.api + "/due-soon?days=31");
    for (const [g, l] of Object.entries(due.groups || {})) for (const e of l) log(`due ${g}: ${e.date} ${e.label} | ${e.money ?? ""}`);
    const b = await chromium.launch({ headless: true, ...(fs.existsSync(CHROME_1223) ? { executablePath: CHROME_1223 } : { channel: "chrome" }) });
    const ctx = await b.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
    await ctx.addInitScript(overlayInit, { css: OVERLAY_CSS, html: SLIDES_HTML });
    const pg = await ctx.newPage(); await pg.goto(srv.web + "/dashboard", { waitUntil: "networkidle" }); await sleep(2500);
    for (let i = 0; i < 4; i++) { await pg.screenshot({ path: path.join(run, `dash${i}.png`) }); await pg.evaluate((k) => { const m = document.querySelector(".dk-main"); const sc = [m, ...m.querySelectorAll("*")].find((e) => e.scrollHeight > e.clientHeight + 10 && /(auto|scroll)/.test(getComputedStyle(e).overflowY)); if (sc) sc.scrollTop = (k + 1) * 700; }, i); await sleep(400); }
    await b.close();
    log("screens in", run);
  } finally { stop(srv.procs); }
} else if (has("--master")) {
  const runs = argv.slice(argv.indexOf("--master") + 1).filter((x) => !x.startsWith("--") && fs.existsSync(path.join(x, "marks.json")));
  await cut(runs, MASTER, OUT, "papierkram_demo");
} else {
  const stories = has("--all") ? Object.keys(STORIES) : [arg("--story", "expat")];
  const runs = [];
  for (const s of stories) {
    const run = await take(s);
    runs.push(run);
    await cut([run], JSON.parse(fs.readFileSync(path.join(run, "marks.json"), "utf8")).map((x) => x.id), path.join(OUT, "takes"), `take_${s}`);
  }
  if (has("--all")) await cut(runs, MASTER, OUT, "papierkram_demo");
}
