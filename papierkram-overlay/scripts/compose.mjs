// Lay the bird's frames over the dashboard's frames (record.mjs output) into one video, timed by each frame's real
// capture time. Compositing runs in headless Chrome (canvas), so nothing extra is installed.
//   node scripts/compose.mjs --dir=<record.mjs --out dir>   → <dir>/raw.mp4 (1920 wide, dashboard window area)
import { createRequire } from "node:module";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";

const require = createRequire(import.meta.url);
const arg = (k, d) => (process.argv.find((a) => a.startsWith(`--${k}=`)) || "").split("=").slice(1).join("=") || d;
const DIR = path.resolve(arg("dir"));
const FR = path.join(DIR, "frames");
const OUTF = path.join(DIR, "composed");
fs.rmSync(OUTF, { recursive: true, force: true });
fs.mkdirSync(OUTF);
const frames = JSON.parse(fs.readFileSync(path.join(DIR, "frames.json"), "utf8")).filter((f) => f.t >= 0);
const { chromium } = require(process.env.PLAYWRIGHT_CORE || "/Users/mac/Documents/Work/RL/RSL-repo/simple-ai/node_modules/playwright-core");
const exe = execFileSync("bash", ["-c", "ls -d ~/Library/Caches/ms-playwright/chromium-1223/chrome-mac*/Google\\ Chrome\\ for\\ Testing.app/Contents/MacOS/Google\\ Chrome\\ for\\ Testing | head -1"]).toString().trim();
const browser = await chromium.launch({ executablePath: exe });
const page = await browser.newPage();
await page.setContent("<canvas id=c></canvas>");
for (const [n, f] of frames.entries()) {
  const d = fs.readFileSync(path.join(FR, `d${f.i}.jpg`)).toString("base64");
  const b = fs.readFileSync(path.join(FR, `b${f.i}.png`)).toString("base64");
  const jpg = await page.evaluate(async ({ d, b, bb, db }) => {
    const load = (src) => new Promise((r) => { const im = new Image(); im.onload = () => r(im); im.src = src; });
    const [di, bi] = await Promise.all([load("data:image/jpeg;base64," + d), load("data:image/png;base64," + b)]);
    const c = document.getElementById("c");
    c.width = di.width; c.height = di.height - (di.height % 2);
    const k = di.width / db.width;
    const x = c.getContext("2d");
    x.drawImage(di, 0, 0);
    x.drawImage(bi, (bb.x - db.x) * k, (bb.y - db.y) * k, bb.width * k, bb.height * k);
    return c.toDataURL("image/jpeg", 0.9).split(",")[1];
  }, { d, b, bb: f.bb, db: f.db });
  fs.writeFileSync(path.join(OUTF, `f${String(n).padStart(5, "0")}.jpg`), Buffer.from(jpg, "base64"));
}
await browser.close();
// concat list with the real time between frames
const lines = [];
frames.forEach((f, n) => {
  const next = frames[n + 1] ? frames[n + 1].t : f.t + 0.08;
  lines.push(`file '${path.join(OUTF, `f${String(n).padStart(5, "0")}.jpg`)}'`, `duration ${Math.max(0.01, next - f.t).toFixed(3)}`);
});
lines.push(`file '${path.join(OUTF, `f${String(frames.length - 1).padStart(5, "0")}.jpg`)}'`);
fs.writeFileSync(path.join(DIR, "frames.txt"), lines.join("\n"));
const first = frames[0].t;
execFileSync("/opt/homebrew/bin/ffmpeg", ["-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", path.join(DIR, "frames.txt"),
  "-vf", `tpad=start_duration=${first.toFixed(3)}:start_mode=clone,fps=30,format=yuv420p`, "-c:v", "libx264", "-crf", "18", path.join(DIR, "raw.mp4")], { stdio: "inherit" });
console.log(path.join(DIR, "raw.mp4"), frames.length, "frames");
