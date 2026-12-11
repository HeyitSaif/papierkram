const { app, BrowserWindow, ipcMain, screen, globalShortcut, shell, Menu, protocol, session, systemPreferences } = require("electron");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const mock = require("./mock");
const forms = require("./forms");
const chat = require("./chat");
const fill = require("./fill");
const voice = require("./voice");

const MOCK = process.argv.includes("--mock") || process.env.PAPIERKRAM_MOCK === "1";
const arg = (k) => (process.argv.find((a) => a.startsWith(`--${k}=`)) || "").split("=").slice(1).join("=");
const API = (arg("api") || process.env.PAPIERKRAM_API || "http://127.0.0.1:8765").replace(/\/$/, "");
const SHARED = !/^http:\/\/127\.0\.0\.1[:/]/.test(API + "/");
const rawFetch = globalThis.fetch;
globalThis.fetch = (url, opts = {}) =>
  String(url).startsWith(API) ? rawFetch(url, { ...opts, headers: { "ngrok-skip-browser-warning": "1", ...(opts.headers || {}) } }) : rawFetch(url, opts);
// Tests and recordings keep their own window position and settings: PAPIERKRAM_USER_DATA=<dir>.
if (process.env.PAPIERKRAM_USER_DATA) app.setPath("userData", process.env.PAPIERKRAM_USER_DATA);
// Recording without a person at the mic: PAPIERKRAM_FAKE_MIC=<file.wav> plays that file as the microphone.
if (process.env.PAPIERKRAM_FAKE_MIC) {
  app.commandLine.appendSwitch("use-fake-device-for-media-stream");
  app.commandLine.appendSwitch("use-file-for-fake-audio-capture", process.env.PAPIERKRAM_FAKE_MIC);
  // the sandboxed audio service can't open files, so the fake mic would only send silence
  app.commandLine.appendSwitch("disable-features", "AudioServiceSandbox,AudioServiceOutOfProcess");
}
protocol.registerSchemesAsPrivileged([{ scheme: "brain", privileges: { standard: true, secure: true, supportFetchAPI: true, stream: true } }]);
const WEB = process.env.PAPIERKRAM_WEB || "http://127.0.0.1:3000";
const CHAT = process.env.PAPIERKRAM_CHAT_URL || API;
const INBOX = process.env.PAPIERKRAM_INBOX || path.join(os.homedir(), "Papierkram Inbox");
const IS_MAC = process.platform === "darwin";

const BUB = 56;
const PAD = 10;
const SNAP = 28;
const MENU_H = 56 + 4 * 44 + 6;
const TAB_LONG = 238;
const TAB_SHORT = 48;
const CARD_W = 440;

let win = null;
let webWin = null;
const stateFile = () => path.join(app.getPath("userData"), "overlay-state.json");
let st = { anchor: null, dock: null, view: "idle", cardH: 120 };
let drag = null;

function loadState() {
  try {
    const s = JSON.parse(fs.readFileSync(stateFile(), "utf8"));
    st.anchor = s.anchor;
    st.dock = s.dock;
  } catch {}
  const wa = screen.getPrimaryDisplay().workArea;
  if (!st.anchor) st.anchor = { x: wa.x + wa.width - 90, y: wa.y + wa.height - 120 };
}

function saveState() {
  try {
    fs.writeFileSync(stateFile(), JSON.stringify({ anchor: st.anchor, dock: st.dock }));
  } catch {}
}

const workArea = () => screen.getDisplayNearestPoint({ x: Math.round(st.anchor.x), y: Math.round(st.anchor.y) }).workArea;
const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));

function bounds() {
  const wa = workArea();
  const { x: ax, y: ay } = st.anchor;
  const right = ax < wa.x + wa.width / 2;
  const down = ay < wa.y + wa.height / 2;
  const vibrant = IS_MAC && st.view === "card" && !st.dock;
  const pad = st.dock || vibrant ? 0 : PAD;
  let w, h, x, y;

  if (st.dock) {
    const horiz = st.dock === "top" || st.dock === "bottom";
    if (st.view === "card") {
      w = CARD_W;
      h = Math.min(st.cardH, wa.height - 40);
      if (!horiz) [w, h] = [CARD_W, Math.min(st.cardH, wa.height - 40)];
    } else {
      [w, h] = horiz ? [TAB_LONG, TAB_SHORT] : [TAB_SHORT, TAB_LONG];
    }
    if (st.dock === "top") { x = ax - w / 2; y = wa.y; }
    if (st.dock === "bottom") { x = ax - w / 2; y = wa.y + wa.height - h; }
    if (st.dock === "left") { x = wa.x; y = ay - (st.view === "card" ? TAB_LONG / 2 : h / 2); }
    if (st.dock === "right") { x = wa.x + wa.width - w; y = ay - (st.view === "card" ? TAB_LONG / 2 : h / 2); }
  } else if (st.view === "menu") {
    w = BUB + 2 * pad;
    h = MENU_H + 2 * pad;
    x = ax - w / 2;
    y = down ? ay - BUB / 2 - pad : ay + BUB / 2 + pad - h;
  } else if (st.view === "card") {
    w = CARD_W + 2 * pad;
    h = Math.min(st.cardH + 2 * pad, wa.height - 40);
    x = right ? ax - BUB / 2 - pad : ax + BUB / 2 + pad - w;
    y = down ? ay - BUB / 2 - pad : ay + BUB / 2 + pad - h;
  } else {
    w = h = BUB + 2 * pad;
    x = ax - w / 2;
    y = ay - h / 2;
  }
  x = clamp(x, wa.x, wa.x + wa.width - w);
  y = clamp(y, wa.y, wa.y + wa.height - h);
  return { x: Math.round(x), y: Math.round(y), width: Math.round(w), height: Math.round(h), right, down, pad, vibrant };
}

function place(animate = false) {
  if (!win) return;
  const b = bounds();
  if (IS_MAC) {
    win.setVibrancy(b.vibrant ? "popover" : null);
    win.setHasShadow(b.vibrant || (st.dock && st.view === "card"));
  }
  win.setBounds({ x: b.x, y: b.y, width: b.width, height: b.height }, IS_MAC && animate);
  send("layout", { dock: st.dock, view: st.view, right: b.right, down: b.down, pad: b.pad, vibrant: b.vibrant, mac: IS_MAC });
}

function send(ch, data) {
  if (win && !win.isDestroyed()) win.webContents.send(ch, data);
}

function createWindow() {
  win = new BrowserWindow({
    width: BUB + 2 * PAD,
    height: BUB + 2 * PAD,
    frame: false,
    transparent: true,
    backgroundColor: "#00000000",
    resizable: false,
    movable: true,
    minimizable: false,
    maximizable: false,
    fullscreenable: false,
    skipTaskbar: true,
    hasShadow: false,
    alwaysOnTop: true,
    show: false,
    title: "Papierkram",
    ...(IS_MAC ? { visualEffectState: "active", roundedCorners: true } : {}),
    webPreferences: { preload: path.join(__dirname, "preload.js"), contextIsolation: true, nodeIntegration: false },
  });
  win.setAlwaysOnTop(true, IS_MAC ? "floating" : "screen-saver");
  if (IS_MAC) win.setVisibleOnAllWorkspaces(true, { visibleOnFullScreen: true });
  win.loadFile(path.join(__dirname, "renderer", "index.html"));
  win.webContents.on("did-finish-load", () => {
    place();
    send("hello", { mock: MOCK, inbox: INBOX, mac: IS_MAC, api: "brain://brain", shared: SHARED && !MOCK, host: new URL(API).host });
    win.showInactive();
  });
  win.webContents.setWindowOpenHandler(() => ({ action: "deny" }));
  win.webContents.on("will-navigate", (e) => e.preventDefault());
}

function openWeb(q) {
  const url = `${WEB}/dashboard${q ? `?q=${encodeURIComponent(q)}` : ""}`;
  if (webWin && !webWin.isDestroyed()) {
    if (q) webWin.loadURL(url);
    webWin.show();
    return webWin.focus();
  }
  webWin = new BrowserWindow({
    width: 1440, height: 900, minWidth: 980, minHeight: 640, title: "Papierkram",
    backgroundColor: IS_MAC ? "#00000000" : "#F3EFE7",
    ...(IS_MAC ? { titleBarStyle: "hiddenInset", vibrancy: "under-window", visualEffectState: "followWindow", trafficLightPosition: { x: 16, y: 18 } } : {}),
  });
  webWin.loadURL(url).catch(() => webWin.loadURL(`data:text/html,<body style="font:16px system-ui;padding:40px;background:#EFEAE0">The Papierkram web app is not running on ${WEB}. Start it with <code>./scripts/up.sh</code>.</body>`));
}

async function apiGet(p) {
  if (MOCK) return mock.get(p);
  const r = await fetch(API + p);
  if (!r.ok) throw new Error(`${r.status} ${p}`);
  return r.json();
}

async function ingestPaths(paths) {
  const out = [];
  for (const p of paths) {
    if (MOCK) {
      out.push(mock.ingest(p, send));
      continue;
    }
    const fd = new FormData();
    fd.append("files", new Blob([fs.readFileSync(p)]), path.basename(p));
    const r = await fetch(API + "/ingest", { method: "POST", body: fd });
    if (!r.ok) throw new Error(`ingest ${r.status}`);
    out.push(...(await r.json()));
  }
  return out;
}

async function handleFiles(paths) {
  paths = paths.filter((p) => p && fs.existsSync(p) && fs.statSync(p).isFile());
  if (!paths.length) return;
  const formPaths = [];
  const rest = [];
  for (const p of paths) ((await forms.isForm(p)) ? formPaths : rest).push(p);
  if (formPaths.length) send("form:start", await forms.read(formPaths[0]));
  if (rest.length) {
    send("ingest:start", rest.map((p) => ({ name: path.basename(p) })));
    try {
      send("ingest:accepted", await ingestPaths(rest));
    } catch (e) {
      send("ingest:error", String(e.message || e));
    }
  }
}

async function listenEvents() {
  if (MOCK) return;
  for (;;) {
    try {
      const r = await fetch(API + "/events");
      send("brain:online", true);
      const reader = r.body.getReader();
      const dec = new TextDecoder();
      let buf = "";
      for (;;) {
        const { value, done } = await reader.read();
        if (done) break;
        buf += dec.decode(value, { stream: true });
        let i;
        while ((i = buf.indexOf("\n\n")) >= 0) {
          const chunk = buf.slice(0, i);
          buf = buf.slice(i + 2);
          for (const line of chunk.split("\n")) {
            if (line.startsWith("data: ")) {
              try { send("brain:event", JSON.parse(line.slice(6))); } catch {}
            }
          }
        }
      }
    } catch {}
    send("brain:online", false);
    await new Promise((res) => setTimeout(res, 3000));
  }
}

function watchInbox() {
  fs.mkdirSync(INBOX, { recursive: true });
  const seen = new Map();
  fs.watch(INBOX, (_ev, name) => {
    if (!name || name.startsWith(".") || /_filled\.pdf$/i.test(name)) return;
    const p = path.join(INBOX, name);
    clearTimeout(seen.get(p));
    seen.set(p, setTimeout(() => {
      seen.delete(p);
      if (!fs.existsSync(p)) return;
      const size = fs.statSync(p).size;
      setTimeout(() => {
        if (fs.existsSync(p) && fs.statSync(p).size === size) {
          send("inbox:noticed", { name });
          handleFiles([p]);
        }
      }, 400);
    }, 500));
  });
}

ipcMain.handle("view", (_e, { view, h, focus }) => {
  const changed = st.view !== view;
  st.view = view;
  if (h) st.cardH = Math.ceil(h);
  place(changed);
  if (focus) { win.show(); win.focus(); }
});

ipcMain.on("drag:start", (_e, pt) => {
  const [x, y] = win.getPosition();
  drag = { pt, x, y, undocked: !st.dock };
});

ipcMain.on("drag:move", (_e, pt) => {
  if (!drag) return;
  if (!drag.undocked) {
    st.dock = null;
    st.view = "idle";
    st.anchor = { x: pt.x, y: pt.y };
    drag.undocked = true;
    place();
    const [x, y] = win.getPosition();
    drag = { pt, x, y, undocked: true };
    return;
  }
  win.setPosition(Math.round(drag.x + pt.x - drag.pt.x), Math.round(drag.y + pt.y - drag.pt.y));
});

ipcMain.on("drag:end", () => {
  if (!drag) return;
  drag = null;
  const [x, y] = win.getPosition();
  const [w, h] = win.getSize();
  const c = { x: x + w / 2, y: y + h / 2 };
  const wa = screen.getDisplayNearestPoint({ x: Math.round(c.x), y: Math.round(c.y) }).workArea;
  const d = { left: c.x - BUB / 2 - wa.x, right: wa.x + wa.width - (c.x + BUB / 2), top: c.y - BUB / 2 - wa.y, bottom: wa.y + wa.height - (c.y + BUB / 2) };
  const [edge, dist] = Object.entries(d).sort((a, b) => a[1] - b[1])[0];
  st.anchor = c;
  st.dock = dist < SNAP ? edge : null;
  st.view = "idle";
  place(true);
  saveState();
});

ipcMain.handle("api", (_e, p) => apiGet(p));
ipcMain.handle("voice:start", async (_e, { lang }) => {
  if (IS_MAC && !MOCK && !process.env.PAPIERKRAM_FAKE_MIC && systemPreferences.getMediaAccessStatus("microphone") !== "granted") {
    const ok = await systemPreferences.askForMediaAccess("microphone").catch(() => false);
    if (!ok) return { ok: false, reason: "mic" };
  }
  voice.start(API, lang, send, MOCK);
  return { ok: true };
});
ipcMain.on("voice:pcm", (_e, buf) => voice.pcm(buf));
ipcMain.handle("voice:end", () => voice.end());
ipcMain.handle("voice:stop", () => voice.stop());
ipcMain.handle("files", (_e, paths) => handleFiles(paths));
ipcMain.handle("form:fill", (_e, form) => forms.fill(form, { mock: MOCK, apiGet, chatUrl: CHAT }));
ipcMain.handle("form:save", (_e, { file, values }) => forms.save(file, values));
ipcMain.handle("reveal", (_e, p) => shell.showItemInFolder(p));
ipcMain.handle("open:web", (_e, q) => openWeb(q));
const fillCtx = () => ({ mock: MOCK, apiGet, chatUrl: CHAT });
ipcMain.handle("chat", (_e, { history, screen, voice: spoken }) => (MOCK ? chat.mockStream(history[history.length - 1].text, send, screen) : chat.stream(WEB, history, send, screen, spoken)));
ipcMain.handle("screen:look", () => fill.lookScreen(win, { mock: MOCK, api: API }));
ipcMain.handle("fill:perm", (_e, prompt) => fill.permissions(prompt));
ipcMain.handle("fill:target", () => fill.getTarget());
ipcMain.handle("fill:field", (_e, request) => fill.fillField(request, fillCtx()));
ipcMain.handle("fill:scan", () => fill.scanForm(win, fillCtx()));
ipcMain.handle("fill:type", (_e, { values, tab }) => fill.typeValues(values, { tab }));
ipcMain.handle("open:item", async (_e, item) => {
  if (MOCK) return openWeb();
  const r = await fetch(`${API}/items/${encodeURIComponent(item.id)}/file`);
  const tmp = path.join(app.getPath("temp"), "papierkram-open");
  fs.mkdirSync(tmp, { recursive: true });
  const dest = path.join(tmp, item.name || `${item.id}`);
  fs.writeFileSync(dest, Buffer.from(await r.arrayBuffer()));
  return shell.openPath(dest);
});
ipcMain.handle("menu", () => {
  Menu.buildFromTemplate([
    { label: "Open Papierkram", click: () => openWeb() },
    { label: "Open Inbox folder", click: () => shell.openPath(INBOX) },
    { type: "separator" },
    { label: st.dock ? "Undock" : "Dock to top", click: () => { st.dock = st.dock ? null : "top"; if (!st.dock) st.anchor = { x: st.anchor.x, y: st.anchor.y + 80 }; st.view = "idle"; place(true); saveState(); } },
    { type: "separator" },
    { label: "Quit Papierkram", role: "quit" },
  ]).popup({ window: win });
});

app.whenReady().then(() => {
  if (IS_MAC && app.dock) app.dock.hide();
  protocol.handle("brain", async (req) => {
    const u = new URL(req.url);
    const range = req.headers.get("range");
    try {
      return await fetch(API + u.pathname + u.search, range ? { headers: { range } } : {});
    } catch {
      return new Response("", { status: 502 });
    }
  });
  // the mic is the only device the bird asks for
  session.defaultSession.setPermissionRequestHandler((_wc, perm, cb, details) => cb(perm === "media" && !(details.mediaTypes || []).includes("video")));
  session.defaultSession.setPermissionCheckHandler((_wc, perm) => perm === "media");
  loadState();
  createWindow();
  watchInbox();
  listenEvents();
  fill.trackFrontmost();
  globalShortcut.register(IS_MAC ? "Alt+Space" : "Control+Shift+Space", () => {
    win.show();
    win.focus();
    send("shortcut:ask");
  });
  screen.on("display-metrics-changed", () => place());
});

app.on("will-quit", () => globalShortcut.unregisterAll());
app.on("window-all-closed", () => {});
