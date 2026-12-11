// Renders index.html frame by frame (1920x1080, 30 fps) and mixes the narration and music.
//   node render.mjs  ->  papierkram_pitch.mp4   (narration times: SCRIPT.md)
import { createRequire } from "node:module"; import { spawn, execFileSync } from "node:child_process";
import { readFileSync, existsSync } from "node:fs"; import { fileURLToPath } from "node:url"; import path from "node:path";
const require = createRequire(import.meta.url);
const { chromium } = require(process.env.PW || "/Users/mac/Documents/Work/RL/RSL-repo/simple-ai/node_modules/playwright-core");
const dir = path.dirname(fileURLToPath(import.meta.url)); const FF = "/opt/homebrew/bin/ffmpeg"; const FPS = 30;
const chrome = execFileSync("sh", ["-c", "ls -d ~/Library/Caches/ms-playwright/chromium-*/chrome-mac*/Google\\ Chrome\\ for\\ Testing.app/Contents/MacOS/Google\\ Chrome\\ for\\ Testing | tail -1"]).toString().trim();
const b = await chromium.launch({ executablePath: chrome });
const p = await b.newPage({ viewport: { width: 1200, height: 675 }, deviceScaleFactor: 1.6 });
await p.goto(`file://${dir}/index.html?controls=0&autoplay=0&loop=0&unmute=0&music=0`);
await p.waitForFunction(() => window.__userdemo); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(800);
const dur = await p.evaluate(() => __userdemo.duration); const n = Math.round(dur * FPS);
const ff = spawn(FF, ["-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", String(FPS), "-c:v", "mjpeg", "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", `${dir}/build_silent.mp4`], { stdio: ["pipe", "inherit", "inherit"] });
for (let i = 0; i < n; i++) {
  await p.evaluate((t) => { __userdemo.seek(t); }, i / FPS);
  await p.evaluate(() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))));
  const buf = await p.screenshot({ type: "jpeg", quality: 92 });
  if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once("drain", r));
}
ff.stdin.end(); await new Promise((r) => ff.on("close", r)); await b.close();
const place = { v0: 0.3, v1: 3.9, v2: 9.45, v3: 15.4, v4: 22.55, v5: 25.55, v6: 28.5, v7: 32.65, v8: 35.8, v9: 38.8,
  v10: 42.0, v11: 46.9, v12: 50.0, v13: 55.3, v14: 70.6, v15: 75.6, v16: 85.85, v17: 95.0 };
const ins = [], fl = []; let k = 0;
for (const [v, at] of Object.entries(place)) { ins.push("-i", `${dir}/assets/vo/${v}.wav`); const ms = Math.round(at * 1000);
  fl.push(`[${k + 1}:a]aresample=48000,aformat=channel_layouts=stereo,adelay=${ms}|${ms}[a${k}]`); k++; }
const music = `${dir}/assets/music.mp3`; let mixIn = Object.keys(place).map((_, i) => `[a${i}]`).join("");
if (existsSync(music)) { ins.push("-i", music); fl.push(`[${k + 1}:a]aresample=48000,aformat=channel_layouts=stereo,volume=0.07,afade=t=in:d=1,afade=t=out:st=${dur - 2.5}:d=2.5[m]`); mixIn += "[m]"; k++; }
const fc = fl.join(";") + `;${mixIn}amix=inputs=${k}:normalize=0,atrim=0:${dur},loudnorm=I=-16:TP=-1.5[a]`;
execFileSync(FF, ["-y", "-loglevel", "error", "-i", `${dir}/build_silent.mp4`, ...ins, "-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", "-shortest", `${dir}/papierkram_pitch.mp4`]);
console.log("done", n, "frames", dur, "s");
