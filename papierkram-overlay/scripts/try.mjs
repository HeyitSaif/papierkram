// One command for teammates: checks the shared brain, sets up the web app, starts the dashboard and the bird.
import { spawn, spawnSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const overlay = path.resolve(here, "..");
const web = path.resolve(overlay, "..", "papierkram-web");
const WIN = process.platform === "win32";
const arg = (k) => (process.argv.find((a) => a.startsWith(`--${k}=`)) || "").split("=").slice(1).join("=");
const HUB = (arg("api") || process.env.PAPIERKRAM_API || "https://heyitsaif.ngrok.io").replace(/\/$/, "");
const WEB = "http://127.0.0.1:3000";
const say = (s) => console.log(`papierkram · ${s}`);
const fail = (s) => { console.error(`papierkram · ${s}`); process.exit(1); };
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

async function up(url, headers = {}) {
  try {
    const r = await fetch(url, { headers, signal: AbortSignal.timeout(8000) });
    return r.ok ? r : null;
  } catch {
    return null;
  }
}

function npm(cwd, args) {
  say(`npm ${args.join(" ")} in ${path.basename(cwd)} (first run only)…`);
  const r = spawnSync(WIN ? "npm.cmd" : "npm", args, { cwd, stdio: "inherit", shell: WIN });
  if (r.status !== 0) fail(`npm ${args.join(" ")} failed in ${cwd}`);
}

function stop(child) {
  if (!child || child.exitCode !== null) return;
  if (WIN) spawnSync("taskkill", ["/pid", String(child.pid), "/T", "/F"], { stdio: "ignore" });
  else try { process.kill(-child.pid, "SIGTERM"); } catch {}
}

if (Number(process.versions.node.split(".")[0]) < 20) fail(`Node 20 or newer needed, you have ${process.versions.node}.`);

say(`checking the brain at ${HUB} …`);
const sys = await up(`${HUB}/system`, { "ngrok-skip-browser-warning": "1" });
if (!sys) fail(`The brain at ${HUB} doesn't answer. Ask Saif to start it (scripts/share.sh), or try the bird offline: npm run mock`);
const status = await sys.json();
const down = (status.models || []).filter((m) => !m.ok).map((m) => m.name);
say(down.length ? `brain is up, but these models are down: ${down.join(", ")}` : "brain is up, all models running");

const envFile = path.join(web, ".env.local");
if (!fs.existsSync(envFile)) {
  const host = new URL(HUB).host;
  const ws = HUB.startsWith("https") ? `wss://${host}` : `ws://${host}`;
  fs.writeFileSync(envFile, [
    "# Written by papierkram-overlay/scripts/try.mjs: the web app talks to the shared test brain.",
    `BRAIN_URL=${HUB}`,
    `CHAT_BASE_URL=${HUB}/v1`,
    "CHAT_MODEL=qwen3.5-4b",
    "NEXT_TELEMETRY_DISABLED=1",
    `NEXT_PUBLIC_VOICE_URL=${ws}/voice/live`,
    `NEXT_PUBLIC_SHARED_BRAIN=${host}`,
    "",
  ].join("\n"));
  say("wrote papierkram-web/.env.local");
} else if (!fs.readFileSync(envFile, "utf8").includes(`BRAIN_URL=${HUB}`)) {
  say(`note: papierkram-web/.env.local points somewhere else than ${HUB}; leaving it as it is`);
}

if (!fs.existsSync(path.join(web, "node_modules"))) npm(web, ["ci", "--ignore-scripts"]);
if (!fs.existsSync(path.join(overlay, "node_modules"))) npm(overlay, ["ci", "--ignore-scripts"]);
const require = createRequire(path.join(overlay, "package.json"));
let electronBin = null;
try { electronBin = require("electron"); } catch {}
if (!electronBin || !fs.existsSync(electronBin)) {
  say("downloading Electron (first run only)…");
  const r = spawnSync(process.execPath, [path.join(overlay, "node_modules", "electron", "install.js")], { cwd: overlay, stdio: "inherit" });
  if (r.status !== 0) fail("Electron download failed");
  delete require.cache[require.resolve("electron")];
  electronBin = require("electron");
}

let next = null;
if (await up(`${WEB}/dashboard`)) {
  say(`web app already running at ${WEB}, using it`);
} else {
  say("starting the web app…");
  next = spawn(WIN ? "npx.cmd" : "npx", ["next", "dev", "--hostname", "127.0.0.1", "--port", "3000"], {
    cwd: web, stdio: ["ignore", "inherit", "inherit"], shell: WIN, detached: !WIN,
    env: { ...process.env, NEXT_TELEMETRY_DISABLED: "1" },
  });
  let ready = false;
  for (let i = 0; i < 90 && !ready; i++) {
    if (next.exitCode !== null) fail("the web app stopped while starting; see the lines above");
    await wait(2000);
    ready = !!(await up(`${WEB}/dashboard`));
  }
  if (!ready) { stop(next); fail("the web app didn't start within 3 minutes"); }
}
say(`dashboard: ${WEB}/dashboard`);

say(`starting the bird · ${WIN ? "Ctrl+Shift+Space" : "Option+Space"} to ask · Ctrl+C here to quit`);
const bird = spawn(electronBin, [".", `--api=${HUB}`], { cwd: overlay, stdio: "inherit" });
const quit = () => { stop(bird); stop(next); process.exit(0); };
process.on("SIGINT", quit);
process.on("SIGTERM", quit);
bird.on("exit", () => { stop(next); process.exit(0); });
