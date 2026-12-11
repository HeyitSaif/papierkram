// Cut the raw Mac-app recording from record.mjs into the shareable video: title and end card, one caption per scene,
// waits fast-forwarded to a few seconds with the real time written on screen, a macOS voice-over, the question Tom
// "speaks" (the same WAV that was the fake microphone) and the bird's spoken answer (the real answer text, read by the
// same Mac voice the app uses).
//   node scripts/cut.mjs --dir=<record.mjs --out dir> --wav=q.wav [--name=papierkram_mac_app]
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";

const arg = (k, d) => (process.argv.find((a) => a.startsWith(`--${k}=`)) || "").split("=").slice(1).join("=") || d;
const FF = "/opt/homebrew/bin/ffmpeg";
const DIR = path.resolve(arg("dir"));
const WAV = path.resolve(arg("wav"));
const NAME = arg("name", "papierkram_mac_app");
const run = JSON.parse(fs.readFileSync(path.join(DIR, "run.json"), "utf8"));
const W = path.join(DIR, "cut");
fs.rmSync(W, { recursive: true, force: true });
fs.mkdirSync(W);
const at = (n) => run.marks.find((m) => m.name === n);
const ff = (...a) => execFileSync(FF, ["-y", "-loglevel", "error", ...a], { stdio: "inherit" });
const dur = (f) => Number(execFileSync("/opt/homebrew/bin/ffprobe", ["-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]).toString());
const FONT = "/System/Library/Fonts/SFNS.ttf";
const MONO = "/System/Library/Fonts/SFNSMono.ttf";
const VO = "Daniel";

const TAG = "A private, proactive agent that manages your paperwork. On your own Mac.";
// [from mark, to mark, caption, voice-over, target seconds for a fast-forwarded wait (null = real time)]
const SCENES = [
  ["intro", "drop", "Tom's Mac. The paper bird lives in the corner.", "This is Tom's Mac. Papierkram lives in the corner.", null],
  ["drop", "reading", "A payment reminder arrives. Tom drops it on the bird.", "A payment reminder arrives. Tom drops it on the bird.", null],
  ["reading", "filed", "Read on this Mac", "It reads the letter right here. Nothing is uploaded.", 5],
  ["filed", "card", "Filed and understood", null, 4],
  ["card", "due", "Nobody asked. The payment is already prepared and checked.", "Nobody asked. The payment is already prepared, and checked against his bank statement.", null],
  ["due", "ask", "What's due, one click.", "One click shows what's due.", null],
  ["ask", "asked", "Tom asks out loud", null, null],
  ["asked", "answer", "Thinking on this Mac", null, 4],
  ["answer", "end", "The answer, spoken back. Offline.", null, null],
];

// title and end cards
const card = (file, big, small, secs) => {
  fs.writeFileSync(`${file}.big.txt`, big);
  fs.writeFileSync(`${file}.small.txt`, small);
  ff("-f", "lavfi", "-i", `color=c=0xEFEAE0:s=1920x1200:d=${secs}:r=30`, "-vf",
    `drawtext=fontfile=${FONT}:textfile=${file}.big.txt:fontsize=110:fontcolor=0x1A1714:x=(w-tw)/2:y=h/2-130,` +
    `drawtext=fontfile=${FONT}:textfile=${file}.small.txt:fontsize=44:fontcolor=0x5A524A:x=(w-tw)/2:y=h/2+30`,
    "-c:v", "libx264", "-pix_fmt", "yuv420p", `${file}.mp4`);
};
card(path.join(W, "00-title"), "Papierkram", TAG, 5);

const parts = [path.join(W, "00-title.mp4")];
const voice = [{ t: 0.6, text: `Papierkram. ${TAG.replace("On your own Mac.", "On your own laptop.")}` }];
let clock = 5;
SCENES.forEach(([a, b, cap, vo, target], i) => {
  const s = at(a).t, e = at(b).t, real = e - s;
  if (real <= 0.05) return;
  const speed = target ? Math.max(1, real / target) : 1;
  const out = path.join(W, `${String(i + 1).padStart(2, "0")}-${a}.mp4`);
  const capFile = path.join(W, `${i}.cap.txt`);
  fs.writeFileSync(capFile, cap);
  let vf = `setpts=(PTS-STARTPTS)/${speed.toFixed(3)},scale=1920:1200:force_original_aspect_ratio=decrease,pad=1920:1200:(ow-iw)/2:(oh-ih)/2:color=0xEFEAE0,` +
    `drawbox=x=0:y=ih-150:w=iw:h=150:color=0x1A1714@0.82:t=fill,` +
    `drawtext=fontfile=${FONT}:textfile=${capFile}:fontsize=50:fontcolor=white:x=70:y=h-103`;
  if (speed > 1.05) {
    const lab = path.join(W, `${i}.lab.txt`);
    fs.writeFileSync(lab, `fast-forward x${speed.toFixed(0)}  ·  real time ${real.toFixed(0)} s`);
    vf += `,drawtext=fontfile=${MONO}:textfile=${lab}:fontsize=36:fontcolor=0xED1C24:box=1:boxcolor=white@0.9:boxborderw=14:x=w-tw-60:y=50`;
  }
  ff("-ss", s.toFixed(2), "-t", real.toFixed(2), "-i", path.join(DIR, "raw.mp4"), "-vf", vf, "-r", "30", "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", out);
  if (vo) voice.push({ t: clock + 0.4, text: vo });
  if (a === "ask") voice.push({ t: clock + 0.3, wav: WAV });
  if (a === "answer") voice.push({ t: clock + 0.5, text: run.answer.replace(/\*\*/g, ""), v: "Samantha" });
  clock += dur(out);
  parts.push(out);
});
card(path.join(W, "99-end"), "Private. Proactive.", "Your paperwork, handled on your own Mac. Never uploaded.", 5);
parts.push(path.join(W, "99-end.mp4"));
voice.push({ t: clock + 0.5, text: "Private. Proactive. Never uploaded." });

fs.writeFileSync(path.join(W, "list.txt"), parts.map((p) => `file '${p}'`).join("\n"));
const silent = path.join(W, "silent.mp4");
ff("-f", "concat", "-safe", "0", "-i", path.join(W, "list.txt"), "-c", "copy", silent);
const total = dur(silent);

// voice-over track
const ins = [], fl = [];
voice.forEach((v, i) => {
  let f = v.wav;
  if (!f) { f = path.join(W, `vo${i}.aiff`); execFileSync("say", ["-v", v.v || VO, "-r", "178", "-o", f, v.text]); }
  ins.push("-i", f);
  const ms = Math.round(v.t * 1000);
  fl.push(`[${i + 1}:a]aresample=48000,aformat=channel_layouts=stereo,adelay=${ms}|${ms}[a${i}]`);
});
const mix = `${fl.join(";")};${voice.map((_, i) => `[a${i}]`).join("")}amix=inputs=${voice.length}:normalize=0,apad,atrim=0:${total.toFixed(2)}[a]`;
const final = path.join(DIR, `${NAME}.mp4`);
ff("-i", silent, ...ins, "-filter_complex", mix, "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", final);
fs.writeFileSync(path.join(DIR, `${NAME}_SHOTLIST.md`), [
  `# ${NAME}.mp4 (${total.toFixed(1)} s)`, "",
  "Every frame is the running Mac app (Electron overlay + dashboard window) on a local brain built from demo-data-expat (Tom Mathew). Waits are fast-forwarded and labelled with the real time. The spoken question is the WAV fed as the microphone; the spoken answer is the app's real answer read by the Mac voice Samantha (the app speaks it the same way).", "",
  "| Scene | Real time | Caption |", "|---|---|---|",
  ...SCENES.map(([a, b, cap]) => at(a) && at(b) ? `| ${a} | ${(at(b).t - at(a).t).toFixed(1)} s | ${cap} |` : ""),
  "", `Heard: ${run.heard}`, "", `Answer: ${run.answer}`, "",
].join("\n"));
console.log(final, total.toFixed(1), "s");
