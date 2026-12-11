const { execFile } = require("node:child_process");
const { clipboard, desktopCapturer, screen, systemPreferences } = require("electron");
const forms = require("./forms");

const IS_MAC = process.platform === "darwin";
const run = (cmd, args) => new Promise((res) => execFile(cmd, args, { timeout: 4000 }, (err, out) => res(err ? "" : String(out))));
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

let target = null;
let selfBundle = "";

async function frontApp() {
  const asn = (await run("lsappinfo", ["front"])).trim();
  if (!asn) return null;
  const info = await run("lsappinfo", ["info", "-only", "bundleid", "-only", "name", asn]);
  const bundle = (info.match(/"CFBundleIdentifier"="([^"]+)"/) || [])[1];
  const name = (info.match(/"LSDisplayName"="([^"]+)"/) || [])[1] || bundle;
  return bundle ? { bundle, name } : null;
}

function trackFrontmost() {
  if (!IS_MAC) return;
  const tick = async () => {
    const a = await frontApp();
    if (a && !selfBundle && /electron|papierkram/i.test(a.bundle + a.name)) selfBundle = a.bundle;
    if (a && a.bundle !== selfBundle && !/electron|papierkram/i.test(a.bundle)) target = a;
  };
  tick();
  setInterval(tick, 700);
}

function permissions(prompt = false) {
  if (!IS_MAC) return { accessibility: false, screen: false, platform: process.platform };
  return {
    accessibility: systemPreferences.isTrustedAccessibilityClient(prompt),
    screen: systemPreferences.getMediaAccessStatus("screen") === "granted",
    platform: "darwin",
  };
}

const osa = (script) => run("osascript", ["-e", script]);

async function typeValues(values, { tab = false } = {}) {
  if (!IS_MAC) throw new Error("Typing into other apps is built for macOS.");
  if (!permissions(true).accessibility) throw new Error("Allow Papierkram in System Settings → Privacy & Security → Accessibility, then try again.");
  const saved = clipboard.readText();
  if (target) await osa(`tell application id "${target.bundle}" to activate`);
  await wait(350);
  for (let i = 0; i < values.length; i++) {
    const v = values[i];
    if (v) {
      clipboard.writeText(v);
      await wait(60);
      await osa('tell application "System Events" to keystroke "v" using command down');
      await wait(140);
    }
    if (tab && i < values.length - 1) {
      await osa('tell application "System Events" to key code 48');
      await wait(140);
    }
  }
  await wait(300);
  clipboard.writeText(saved);
  return { ok: true, app: target && target.name };
}

async function fillField(request, ctx) {
  const form = { title: request, fields: [{ name: "value", label: request, type: "text" }] };
  const r = await forms.fill(form, ctx);
  const v = r.values.value;
  return { app: target && target.name, value: v && v.value, source: v && v.source, masked: !!(v && v.masked), note: r.note };
}

async function capture(win) {
  const cursor = screen.getCursorScreenPoint();
  const display = screen.getDisplayNearestPoint(cursor);
  win.setContentProtection(true);
  await wait(80);
  try {
    const sources = await desktopCapturer.getSources({ types: ["screen"], thumbnailSize: { width: 1600, height: Math.round(1600 * display.size.height / display.size.width) } });
    const src = sources.find((s) => String(s.display_id) === String(display.id)) || sources[0];
    return src.thumbnail.toJPEG(78).toString("base64");
  } finally {
    win.setContentProtection(false);
  }
}

async function scanForm(win, ctx) {
  if (ctx.mock) {
    await wait(900);
    const fields = ["Vorname", "Nachname", "Straße und Hausnummer", "PLZ / Ort", "Steuernummer", "IBAN", "Telefon"].map((label, i) => ({ name: `f${i}`, label, type: "text" }));
    const values = {
      f0: { value: "Max", source: { id: "fa", title: "Finanzamt Berlin-Mitte: Erinnerung Einkommensteuer 2025" } },
      f1: { value: "Mustermann", source: { id: "fa", title: "Finanzamt Berlin-Mitte: Erinnerung Einkommensteuer 2025" } },
      f2: { value: "Beispielweg 12", source: { id: "fa", title: "Finanzamt Berlin-Mitte: Erinnerung Einkommensteuer 2025" } },
      f3: { value: "10115 Berlin", source: { id: "fa", title: "Finanzamt Berlin-Mitte: Erinnerung Einkommensteuer 2025" } },
      f4: { value: "27/123/45678", source: { id: "fa", title: "Finanzamt Berlin-Mitte: Erinnerung Einkommensteuer 2025" } },
      f5: { value: "", masked: true },
    };
    return { app: (target && target.name) || "Safari", fields, values };
  }
  if (IS_MAC && systemPreferences.getMediaAccessStatus("screen") !== "granted") {
    throw new Error("Allow Papierkram in System Settings → Privacy & Security → Screen Recording, then try again.");
  }
  const jpg = await capture(win);
  const schema = { type: "object", properties: { fields: { type: "array", items: { type: "object", properties: { label: { type: "string" } }, required: ["label"] } } }, required: ["fields"] };
  const r = await fetch(`${ctx.chatUrl}/v1/chat/completions`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      model: "qwen3.5-4b",
      temperature: 0,
      max_tokens: 500,
      chat_template_kwargs: { enable_thinking: false },
      response_format: { type: "json_schema", json_schema: { name: "fields", schema, strict: true } },
      messages: [{
        role: "user",
        content: [
          { type: "text", text: `Screenshot of the user's screen${target ? ` (app: ${target.name})` : ""}. List the empty input fields of the form the user is filling, in Tab order from top to bottom, starting with the focused field. Copy each label exactly as written. At most 12. JSON only.` },
          { type: "image_url", image_url: { url: `data:image/jpeg;base64,${jpg}` } },
        ],
      }],
    }),
  });
  if (!r.ok) throw new Error(`vision model ${r.status}`);
  const j = await r.json();
  let labels = [];
  try { labels = JSON.parse(j.choices[0].message.content.replace(/^```json|```$/g, "")).fields.map((f) => f.label).filter(Boolean); } catch {}
  if (!labels.length) throw new Error("I couldn't see a form on screen. Click into its first field and try again.");
  const fields = labels.slice(0, 12).map((label, i) => ({ name: `f${i}`, label, type: "text" }));
  const res = await forms.fill({ title: `${target ? target.name : "Form"}: ${labels.join(", ")}`.slice(0, 200), fields }, ctx);
  return { app: target && target.name, fields, values: res.values };
}

async function lookScreen(win, { mock, api }) {
  if (mock) {
    await wait(700);
    return { screen_id: "mock", app: (target && target.name) || "Safari", matches: [{ id: "fa", title: "Finanzamt Berlin-Mitte: Erinnerung Einkommensteuer 2025", kind: "image", category: "tax", doc_date: "2026-11-28" }], hints: ["Steuernummer 27/123/45678"] };
  }
  if (IS_MAC && systemPreferences.getMediaAccessStatus("screen") !== "granted") {
    throw new Error("Allow Papierkram in System Settings → Privacy & Security → Screen Recording, then try again.");
  }
  const jpg = Buffer.from(await capture(win), "base64");
  const fd = new FormData();
  fd.append("image", new Blob([jpg], { type: "image/jpeg" }), "screen.jpg");
  if (target) fd.append("app", target.name);
  const r = await fetch(`${api}/screen/context`, { method: "POST", body: fd });
  if (!r.ok) throw new Error(`screen context ${r.status}`);
  return { ...(await r.json()), app: target && target.name };
}

module.exports = { lookScreen, trackFrontmost, permissions, typeValues, fillField, scanForm, getTarget: () => target };
