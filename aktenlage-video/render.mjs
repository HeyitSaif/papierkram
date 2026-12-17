// Renders the slides (index.html) frame by frame at 1920x1080, 30 fps, lays the recorded walk-through (demo/demo.mp4)
// over them at window.DEMO, and mixes the narration at the times in timing.js.
//   python3 tts.py && node walk.mjs && python3 timing.py && node render.mjs  ->  aktenlage_pitch.mp4
import { createRequire } from "node:module"; import { spawn, execFileSync } from "node:child_process";
import { existsSync } from "node:fs"; import { fileURLToPath } from "node:url"; import path from "node:path";
const require = createRequire(import.meta.url);
const { chromium } = require(process.env.PW || "/Users/mac/Documents/Work/RL/RSL-repo/simple-ai/node_modules/playwright-core");
const dir = path.dirname(fileURLToPath(import.meta.url)); const FF = "/opt/homebrew/bin/ffmpeg"; const FPS = 30;
const chrome = execFileSync("sh", ["-c", "ls -d ~/Library/Caches/ms-playwright/chromium-*/chrome-mac*/Google\\ Chrome\\ for\\ Testing.app/Contents/MacOS/Google\\ Chrome\\ for\\ Testing | tail -1"]).toString().trim();
const b = await chromium.launch({ executablePath: chrome });
const p = await b.newPage({ viewport: { width: 1200, height: 675 }, deviceScaleFactor: 1.6 });
await p.goto(`file://${dir}/index.html?controls=0&autoplay=0&loop=0&unmute=0&music=0`);
await p.waitForFunction(() => window.__userdemo); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(800);
const { dur, VO, DEMO } = await p.evaluate(() => ({ dur: __userdemo.duration, VO: window.VO, DEMO: window.DEMO }));
const n = Math.round(dur * FPS);
const ff = spawn(FF, ["-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", String(FPS), "-c:v", "mjpeg", "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", `${dir}/build_silent.mp4`], { stdio: ["pipe", "inherit", "inherit"] });
let last = null;
for (let i = 0; i < n; i++) {
  const t = i / FPS;
  if (last && t > DEMO.at + 0.5 && t < DEMO.at + DEMO.dur - 0.5) { if (!ff.stdin.write(last)) await new Promise((r) => ff.stdin.once("drain", r)); continue; } // covered by the demo clip
  await p.evaluate((t) => { __userdemo.seek(t); }, t);
  await p.evaluate(() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))));
  last = await p.screenshot({ type: "jpeg", quality: 92 });
  if (!ff.stdin.write(last)) await new Promise((r) => ff.stdin.once("drain", r));
}
ff.stdin.end(); await new Promise((r) => ff.on("close", r)); await b.close();

const ins = ["-i", `${dir}/demo/demo.mp4`], fl = []; let k = 1;
const F = 0.45, da = DEMO.at, dd = DEMO.dur;
fl.push(`[1:v]format=yuva420p,fade=t=in:st=0:d=${F}:alpha=1,fade=t=out:st=${(dd - F).toFixed(2)}:d=${F}:alpha=1,setpts=PTS-STARTPTS+${da}/TB[dv]`);
fl.push(`[0:v][dv]overlay=eof_action=pass:format=auto,format=yuv420p[v]`);
const voices = [];
for (const [v, { at }] of Object.entries(VO)) { ins.push("-i", `${dir}/assets/vo/${v}.wav`); k++; const ms = Math.round(at * 1000);
  fl.push(`[${k}:a]aresample=48000,aformat=channel_layouts=stereo,adelay=${ms}|${ms}[a${k}]`); voices.push(`[a${k}]`); }
const music = `${dir}/assets/music.mp3`;
if (existsSync(music)) { ins.push("-i", music); k++; fl.push(`[${k}:a]aresample=48000,aformat=channel_layouts=stereo,volume=0.07,afade=t=in:d=1,afade=t=out:st=${dur - 2.5}:d=2.5[m]`); voices.push("[m]"); }
const fc = fl.join(";") + `;${voices.join("")}amix=inputs=${voices.length}:normalize=0,atrim=0:${dur},loudnorm=I=-16:TP=-1.5[a]`;
execFileSync(FF, ["-y", "-loglevel", "error", "-i", `${dir}/build_silent.mp4`, ...ins, "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
  "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", "-t", String(dur), `${dir}/aktenlage_pitch.mp4`]);
console.log("done", n, "frames", dur, "s");
