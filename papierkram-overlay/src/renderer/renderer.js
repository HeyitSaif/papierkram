const $ = (s) => document.querySelector(s);
const app = $("#app");
const handle = $("#handle");
const card = $("#card");
const body = $("#body");
const foot = $("#foot");
const q = $("#q");

const birdTpl = $("#bird");
$("#lib").prepend(birdTpl.content.cloneNode(true));
$("#libmini").append(birdTpl.content.cloneNode(true));

let L = { dock: null, view: "idle", down: true, right: true };
const S = { screen: null, mock: false, api: "http://127.0.0.1:8765", mac: false, online: true, history: [], ingest: [], busy: false, lastQ: "" };
let hoverT = 0;
let leaveT = 0;
let closeT = 0;

const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const md = (t) => esc(t).replace(/\*\*(.+?)\*\*/g, "<b>$1</b>").replace(/^[ \t]*[*-][ \t]+/gm, "• ").replace(/\n{3,}/g, "\n\n").trim();
const h = (html) => { const t = document.createElement("template"); t.innerHTML = html.trim(); return t.content.firstElementChild; };
const fmtDate = (d) => { if (!d) return ""; const x = new Date(d); return isNaN(x) ? d : x.toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" }); };
const mmss = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
const iso = (d) => d.toISOString().slice(0, 10);
const mood = (m, ms) => { app.dataset.mood = m; if (ms) setTimeout(() => { if (app.dataset.mood === m) app.dataset.mood = "idle"; }, ms); };

pk.on("hello", (d) => { Object.assign(S, d); app.dataset.online = "1"; });
pk.on("layout", (l) => {
  L = l;
  app.dataset.dock = l.dock || "";
  app.dataset.view = l.view;
  app.dataset.down = l.down ? "1" : "0";
  app.dataset.right = l.right ? "1" : "0";
  app.dataset.vibrant = l.vibrant ? "1" : "0";
  app.style.setProperty("--pad", `${l.pad}px`);
  handle.classList.toggle("glass", !l.dock);
});
pk.on("brain:online", (on) => { S.online = on; app.dataset.online = on ? "1" : "0"; });

function setView(view, focus) {
  app.dataset.view = view;
  if (view !== "card") { card.dataset.kind = ""; S.busy = false; }
  return pk.view(view, view === "card" ? card.getBoundingClientRect().height : 0, focus);
}

new ResizeObserver(() => {
  if (app.dataset.view === "card") pk.view("card", card.getBoundingClientRect().height);
}).observe(card);

function openCard(kind, { placeholder = "Ask Papierkram", focus = false, readonly = false, value = "" } = {}) {
  clearTimeout(closeT);
  card.dataset.kind = kind;
  body.innerHTML = "";
  foot.innerHTML = "";
  q.value = value;
  q.placeholder = placeholder;
  q.readOnly = readonly;
  setView("card", focus);
  if (focus) setTimeout(() => q.focus(), 30);
  updatePill();
}

function updatePill() { card.classList.toggle("pill", !body.children.length && !foot.children.length); }
new MutationObserver(updatePill).observe(body, { childList: true });
new MutationObserver(updatePill).observe(foot, { childList: true });

function close() {
  clearTimeout(closeT);
  S.screen = null;
  $("#look").classList.remove("on");
  q.blur();
  setView("idle");
}

function footer(html) {
  foot.innerHTML = html;
  foot.querySelectorAll("[data-go]").forEach((a) => a.addEventListener("click", (e) => { e.preventDefault(); pk.openWeb(a.dataset.go || ""); close(); }));
}

const where = () => (S.shared ? "on the shared test brain" : "on this Mac");
const trust = () => `<span title="${S.shared ? esc(S.host || "") : ""}"><span class="dot ${S.online || S.mock ? "ok" : ""}"></span>${S.mock ? "demo data" : !S.online ? "brain offline" : S.shared ? "shared test brain" : "on this Mac"}</span>`;

/* ---------------- drag + click on the bird ---------------- */
let drag = null;
document.querySelectorAll("#lib").forEach((el) => {
  el.addEventListener("pointerdown", (e) => {
    if (e.button !== 0) return;
    el.setPointerCapture(e.pointerId);
    drag = { x: e.screenX, y: e.screenY, moved: false };
  });
  el.addEventListener("pointermove", (e) => {
    if (!drag) return;
    const pt = { x: e.screenX, y: e.screenY };
    if (!drag.moved && Math.hypot(pt.x - drag.x, pt.y - drag.y) > 4) {
      drag.moved = true;
      clearTimeout(hoverT);
      if (!L.dock && app.dataset.view !== "idle") setView("idle");
      pk.dragStart({ x: drag.x, y: drag.y });
    }
    if (drag.moved) pk.dragMove(pt);
  });
  el.addEventListener("pointerup", () => {
    if (!drag) return;
    const moved = drag.moved;
    drag = null;
    if (moved) pk.dragEnd();
    else openAsk(true);
  });
  el.addEventListener("contextmenu", (e) => { e.preventDefault(); pk.menu(); });
});

handle.addEventListener("mouseenter", () => {
  clearTimeout(leaveT);
  if (L.dock || drag || app.dataset.view !== "idle") return;
  hoverT = setTimeout(() => setView("menu"), 110);
});
app.addEventListener("mouseleave", () => {
  clearTimeout(hoverT);
  if (app.dataset.view === "menu") leaveT = setTimeout(() => setView("idle"), 420);
});
app.addEventListener("mouseenter", () => clearTimeout(leaveT));

document.querySelectorAll(".actions button").forEach((b) =>
  b.addEventListener("click", () => {
    const a = b.dataset.act;
    if (a === "ask") openAsk(true);
    if (a === "fill") openFill();
    if (a === "due") openDue();
    if (a === "library") { pk.openWeb(); setView("idle"); }
  }));

$("#look").addEventListener("click", async () => {
  const btn = $("#look");
  if (S.screen) { S.screen = null; btn.classList.remove("on"); body.querySelector(".screenctx")?.remove(); return; }
  btn.classList.add("on");
  mood("reading");
  const line = h(`<div class="screenctx"><span class="spin"></span><span>${S.shared ? "sending a screenshot to the shared test brain…" : "looking at your screen, on this Mac…"}</span></div>`);
  body.prepend(line);
  try {
    const r = await pk.lookScreen();
    S.screen = r.screen_id;
    const n = (r.matches || []).length;
    line.innerHTML = `<span class="dot ok"></span><span>Looking at <b>${esc(r.app || "your screen")}</b>${n ? ` · ${n} related file${n === 1 ? "" : "s"}` : ""}. Ask "what is this?"</span>`;
    (r.matches || []).slice(0, 3).forEach((c) => line.after(rowFor(c)));
    q.placeholder = "What is this? What do I have to do?";
    q.focus();
  } catch (e) {
    btn.classList.remove("on");
    line.className = "note warn";
    line.textContent = String(e.message || e);
  }
  mood("idle");
});
$("#expand").addEventListener("click", () => { pk.openWeb(q.value.trim() || S.lastQ); close(); });
$("#send").addEventListener("click", () => submit());
q.addEventListener("keydown", (e) => { if (e.key === "Enter") submit(); });
document.addEventListener("keydown", (e) => { if (e.key === "Escape") close(); });
window.addEventListener("blur", () => {
  const k = card.dataset.kind;
  if (app.dataset.view === "card" && (k === "ask" || k === "due") && !S.busy) closeT = setTimeout(close, 180);
});
window.addEventListener("focus", () => clearTimeout(closeT));
pk.on("shortcut:ask", () => openAsk(true));

function submit() {
  const text = q.value.trim();
  const k = card.dataset.kind;
  if (!text) return;
  if (k === "fill") return fillField(text);
  if (k === "ask" || k === "chat") return ask(text);
}

/* ---------------- ask / chat ---------------- */
const SUGGEST = ["What do I have to do before Christmas?", "What's due this month?", "What does the Krankenkasse want from me?", "Am I ready for my Blue Card appointment?"];

async function openAsk(focus) {
  if (card.dataset.kind === "chat" && app.dataset.view === "card") return q.focus();
  S.history = [];
  openCard("ask", { focus, placeholder: "Ask Papierkram" });
  const sug = h(`<div><div class="section-label">Try</div><div class="suggest">${SUGGEST.map((s) => `<button class="chip">${esc(s)}</button>`).join("")}</div></div>`);
  sug.querySelectorAll("button").forEach((b) => b.addEventListener("click", () => { q.value = b.textContent; ask(b.textContent); }));
  body.append(sug);
  let files = "";
  try { const st = await pk.api("/stats"); if (st && st.files != null) files = ` · ${st.files} files`; } catch {}
  footer(`${trust()}<span>${files}</span><span class="grow"></span><a href="#" data-go="">Open dashboard ↗</a>`);
}

function rowFor(c) {
  const kind = (c.kind || "file").slice(0, 4);
  const when = c.due ? `due ${fmtDate(c.due)}` : fmtDate(c.doc_date);
  const meta = [c.category, when].filter(Boolean).join(" · ");
  const start = c.hit && c.hit.start_s != null ? c.hit.start_s : null;
  const r = h(`<div class="row">
      <div class="thumb"><img src="${S.api}/items/${encodeURIComponent(c.id)}/thumb" alt=""></div>
      <div class="txt"><div class="title">${esc(c.due_label || c.title)}</div><div class="meta">${esc(meta)}${start != null ? ` · at ${mmss(start)}` : ""}</div></div>
      ${c.kind === "audio" && start != null ? `<button class="play" title="Play from ${mmss(start)}"><svg viewBox="0 0 12 12"><path d="M3 1.5v9l7.5-4.5z"/></svg></button>` : ""}
    </div>`);
  const img = r.querySelector("img");
  if (img) img.addEventListener("error", () => { img.parentElement.textContent = kind; });
  r.addEventListener("click", () => pk.openItem(c));
  const play = r.querySelector(".play");
  if (play) play.addEventListener("click", (e) => { e.stopPropagation(); playAudio(c, start, play); });
  return r;
}

let audio = null;
function playAudio(c, start, btn) {
  if (S.mock) { btn.style.background = "var(--stamp-ink)"; return; }
  if (audio) audio.pause();
  audio = new Audio(`${S.api}/items/${encodeURIComponent(c.id)}/file`);
  audio.addEventListener("loadedmetadata", () => { audio.currentTime = start || 0; audio.play(); });
  btn.style.background = "var(--stamp-ink)";
}

let chatEls = null;
async function ask(text, opts = {}) {
  S.lastQ = text;
  S.speak = opts.voice ? opts.lang || "en" : null;
  if (card.dataset.kind !== "chat") { card.dataset.kind = "chat"; body.innerHTML = ""; }
  S.history.push({ role: "user", text });
  q.value = "";
  q.placeholder = "Ask a follow-up";
  S.busy = true;
  mood("thinking");
  body.innerHTML = "";
  chatEls = {
    tool: h(`<div class="toolline"><span class="spin"></span><span>thinking ${where()}…</span></div>`),
    answer: h(`<div class="answer thinking"><span class="caret"></span></div>`),
    rows: h(`<div class="rows"></div>`),
  };
  body.append(h(`<div class="section-label">${S.screen ? "about your screen · " : ""}${esc(text)}</div>`), chatEls.tool, chatEls.answer, chatEls.rows);
  footer(`${trust()}<span class="grow"></span><a href="#" data-go="${esc(text)}">Open in dashboard ↗</a>`);
  try {
    const answer = await pk.chat(S.history, S.screen, !!opts.voice);
    S.history.push({ role: "assistant", text: answer || chatEls.answer.textContent });
  } catch (e) {
    chatEls.answer.className = "answer";
    chatEls.answer.innerHTML = `<div class="note warn">${esc(S.online ? "The chat didn't answer. Is the web app running on 127.0.0.1:3000?" : "The brain is offline. Start ./scripts/up.sh on the demo Mac.")}</div>`;
  }
  S.busy = false;
  mood("idle");
}

const TOOL_WORDS = { search_files: "searched your files", read_files: "read the files", open_file: "opened the file", get_deadlines: "checked deadlines", browse_folder: "opened the folder", render_canvas: "drew an overview" };
pk.on("chat:tool", (t) => {
  if (!chatEls) return;
  const words = TOOL_WORDS[t.name] || (t.name ? t.name.replace(/_/g, " ") : "looked in your files");
  chatEls.tool.innerHTML = t.state === "running" ? `<span class="spin"></span><span>${esc(words.replace(/^(\w+)ed/, "$1ing").replace("searching", "searching").replace("readd", "read"))}…</span>` : `<span>✓ ${esc(words)}${t.cards && t.cards.length ? ` · ${t.cards.length}` : ""}</span>`;
  if (t.cards && t.cards.length) {
    chatEls.rows.innerHTML = "";
    t.cards.forEach((c) => {
      chatEls.rows.append(rowFor(c));
      if (t.cards.length === 1 && c.hit && c.hit.snippet) chatEls.rows.append(h(`<div class="hit">${esc(c.hit.snippet)}</div>`));
    });
  }
});
pk.on("chat:delta", ({ text }) => {
  if (!chatEls) return;
  chatEls.answer.className = "answer";
  chatEls.answer.innerHTML = `${md(text)}<span class="caret"></span>`;
});
pk.on("chat:done", ({ text }) => {
  if (!chatEls) return;
  if (S.speak && text) speak(text, S.speak);
  if (text) chatEls.answer.innerHTML = md(text);
  else if (chatEls.rows.children.length) chatEls.answer.remove();
  mood("happy", 800);
});
pk.on("chat:error", (msg) => { if (chatEls) chatEls.answer.innerHTML = `<div class="note warn">${esc(msg)}</div>`; });

/* ---------------- voice: click the mic, talk, it stops when you pause ---------------- */
const mic = $("#mic");
let rec = null;
const SILENCE_MS = 1400, MAX_MS = 15000, LOUD = 0.015;

async function startVoice(lang) {
  if (rec) return stopVoice(false);
  if (card.dataset.kind !== "ask" && card.dataset.kind !== "chat") await openAsk(true);
  const go = await pk.voiceStart(lang);
  if (!go || !go.ok) {
    body.prepend(h(`<div class="note warn">${go && go.reason === "mic" ? "Papierkram may not use the microphone. Allow it in System Settings → Privacy &amp; Security → Microphone." : "Voice couldn't start."}</div>`));
    return;
  }
  const lines = {};
  rec = { lang, lines, heard: false, loudAt: Date.now(), t0: Date.now() };
  mic.classList.add("on");
  q.value = "";
  q.classList.add("heard");
  q.placeholder = lang === "de" ? "Ich höre zu…" : "Listening…";
  mood("thinking");
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true } });
    const ctx = new AudioContext();
    await ctx.audioWorklet.addModule("pcm-worklet.js");
    const node = new AudioWorkletNode(ctx, "down16k");
    ctx.createMediaStreamSource(stream).connect(node);
    Object.assign(rec, { stream, ctx });
    node.port.onmessage = ({ data }) => {
      if (!rec) return;
      pk.voicePcm(data.pcm);
      const now = Date.now();
      if (data.rms > LOUD) { rec.heard = true; rec.loudAt = now; }
      if ((rec.heard && now - rec.loudAt > SILENCE_MS) || now - rec.t0 > MAX_MS) stopVoice(false);
    };
  } catch (e) {
    stopVoice(true);
    body.prepend(h(`<div class="note warn">No microphone: ${esc(e.message || e)}</div>`));
  }
}

function stopVoice(cancel) {
  if (!rec) return;
  const r = rec;
  rec = null;
  mic.classList.remove("on");
  if (r.stream) r.stream.getTracks().forEach((tr) => tr.stop());
  if (r.ctx) r.ctx.close();
  if (cancel) { pk.voiceStop(); q.classList.remove("heard"); mood("idle"); }
  else { pk.voiceEnd(); q.placeholder = "Understanding…"; }
  S.voiceLang = r.lang;
  S.voiceLines = r.lines;
}

pk.on("voice:msg", (m) => {
  const lines = (rec && rec.lines) || S.voiceLines || {};
  if (m.type === "partial" || m.type === "final") {
    lines[m.line] = m.text;
    q.value = Object.keys(lines).sort((a, b) => a - b).map((k) => lines[k]).join(" ");
  } else if (m.type === "done") {
    if (rec) stopVoice(true);
    pk.voiceStop();
    q.classList.remove("heard");
    const text = (m.text || q.value).trim();
    if (text) ask(text, { voice: true, lang: S.voiceLang || "en" });
    else { q.placeholder = "I didn't catch that. Try again"; mood("idle"); }
  } else if (m.type === "error") {
    stopVoice(true);
    body.prepend(h(`<div class="note warn">${esc(m.message || "voice error")}</div>`));
  }
});

mic.addEventListener("click", (e) => startVoice(e.shiftKey ? "de" : (navigator.language || "en").startsWith("de") ? "de" : "en"));
pk.on("shortcut:voice", () => startVoice("en"));

// Answers to a spoken question are read aloud with the Mac's own offline voices.
function speak(text, lang) {
  if (!window.speechSynthesis) return;
  speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(text.replace(/\*\*/g, "").replace(/^[•*-]\s*/gm, ""));
  const want = lang === "de" ? /Anna/ : /Samantha/;
  u.voice = speechSynthesis.getVoices().find((v) => want.test(v.name)) || null;
  u.lang = lang === "de" ? "de-DE" : "en-US";
  speechSynthesis.speak(u);
}

/* ---------------- due ---------------- */
async function openDue() {
  openCard("due", { readonly: true, placeholder: "What's due" });
  body.append(h(`<div class="toolline"><span class="spin"></span><span>checking your deadlines…</span></div>`));
  const now = new Date();
  const to = new Date(now.getTime() + 45 * 864e5);
  let ev = [];
  try { ev = (await pk.api(`/deadlines?from=${iso(now)}&to=${iso(to)}`)).events || []; } catch {
    body.innerHTML = `<div class="note warn">The brain is offline. Start ./scripts/up.sh on the demo Mac.</div>`;
    return;
  }
  body.innerHTML = "";
  if (!ev.length) body.append(h(`<div class="note">Nothing due in the next six weeks.</div>`));
  const week = ev.filter((e) => (new Date(e.date) - now) / 864e5 <= 7);
  const later = ev.filter((e) => !week.includes(e));
  const group = (label, list) => {
    if (!list.length) return;
    body.append(h(`<div class="section-label">${label}</div>`));
    list.forEach((e) => {
      const d = new Date(e.date);
      const days = Math.ceil((d - now) / 864e5);
      const hot = days <= 3 || e.urgency === "high";
      const r = h(`<div class="due ${hot ? "hot" : ""}">
        <div class="cal"><div class="m">${d.toLocaleDateString("en-GB", { month: "short" })}</div><div class="d">${d.getDate()}</div></div>
        <div class="txt" style="flex:1;min-width:0"><div class="title" style="font:500 13.5px/18px var(--sans)">${esc(e.label)}</div><div class="meta">${esc(e.who || (e.item && e.item.title) || "")}</div></div>
        <span class="left">${days <= 0 ? "today" : days === 1 ? "tomorrow" : `in ${days} days`}</span></div>`);
      if (e.item) r.addEventListener("click", () => pk.openItem(e.item));
      body.append(r);
    });
  };
  group("This week", week);
  group("Later", later);
  footer(`${trust()}<span>· ${ev.length} deadlines from your letters</span><span class="grow"></span><a href="#" data-go="What do I have to do this month?">Plan in dashboard ↗</a>`);
}

/* ---------------- ingest ---------------- */
const FINAL = (s) => !["processing", "reading", "card", "queued", "uploading"].includes(s);
function ingestRow(it) {
  const done = it.status && FINAL(it.status);
  const failed = it.status === "needs_review";
  const line = failed ? "Couldn't read it fully. It's in the inbox for review."
    : done ? `Filed to ${it.path ? it.path.replace(/^data\/brain\//, "").split("/").slice(0, 2).join(" / ") : it.category || "brain"}`
    : it.status === "card" ? "Answering the 20 questions…" : it.status === "reading" ? `Reading it ${where()}…` : "Received";
  return `<div class="ing ${done && !failed ? "done" : ""}">
    <div class="thumb">${esc((it.name || "").split(".").pop().slice(0, 4))}</div>
    <div class="txt" style="flex:1;min-width:0"><div class="title">${esc(it.title || it.name)}</div><div class="meta">${esc(line)}</div><div class="bar"><i></i></div></div>
    <span class="stamp">EINGEGANGEN</span></div>`;
}
function renderIngest() {
  if (card.dataset.kind !== "ingest") return;
  body.innerHTML = `<div class="rows">${S.ingest.map(ingestRow).join("")}</div>`;
  const left = S.ingest.filter((i) => !i.status || !FINAL(i.status)).length;
  footer(`${trust()}<span>· ${left ? `${left} reading` : "all filed"}</span><span class="grow"></span><a href="#" data-go="">Open dashboard ↗</a>`);
  if (!left) {
    mood("happy", 900);
    clearTimeout(closeT);
    closeT = setTimeout(() => { if (card.dataset.kind === "ingest" && !app.matches(":hover")) close(); }, 6500);
  } else mood("reading");
}
pk.on("ingest:start", (list) => {
  S.ingest = list.map((x) => ({ ...x }));
  openCard("ingest", { readonly: true, placeholder: list.length > 1 ? `Filing ${list.length} files` : "Filing it for you" });
  renderIngest();
});
pk.on("ingest:accepted", (rows) => {
  rows.forEach((r, i) => { if (S.ingest[i]) Object.assign(S.ingest[i], { id: r.id, status: r.duplicate ? "ready" : r.status, title: r.title || S.ingest[i].name, duplicate: r.duplicate }); });
  renderIngest();
});
pk.on("ingest:error", (msg) => { body.append(h(`<div class="note warn">${esc(msg)}. Is the brain running?</div>`)); mood("idle"); });
pk.on("brain:event", (ev) => {
  const it = S.ingest.find((x) => x.id === ev.id);
  if (!it) return;
  Object.assign(it, { status: ev.status, title: ev.title || it.title, category: ev.category || it.category, path: ev.path || it.path });
  renderIngest();
});
pk.on("inbox:noticed", () => mood("happy", 900));

/* ---------------- drop ---------------- */
let dragDepth = 0;
document.addEventListener("dragenter", (e) => { e.preventDefault(); dragDepth++; mood("drop"); });
document.addEventListener("dragover", (e) => e.preventDefault());
document.addEventListener("dragleave", () => { if (--dragDepth <= 0) { dragDepth = 0; mood("idle"); } });
document.addEventListener("drop", (e) => {
  e.preventDefault();
  dragDepth = 0;
  mood("idle");
  if (e.dataTransfer.files.length) pk.files(e.dataTransfer.files);
});

/* ---------------- PDF form ---------------- */
function fieldEl(f, v) {
  if (f.type === "check") {
    const el = h(`<div class="field check"><label>${esc(f.label)}</label><span class="toggle"></span></div>`);
    const t = el.querySelector(".toggle");
    t.addEventListener("click", () => t.classList.toggle("on"));
    el.value = () => (t.classList.contains("on") ? "ja" : "");
    return el;
  }
  const el = h(`<div class="field"><label>${esc(f.label)}</label><input type="text" /><div class="under"></div></div>`);
  el.value = () => el.querySelector("input").value;
  return el;
}

async function typeInto(input, text) {
  input.value = "";
  const step = Math.max(1, Math.ceil(text.length / 18));
  for (let i = 0; i < text.length; i += step) {
    input.value = text.slice(0, i + step);
    await new Promise((r) => setTimeout(r, 14));
  }
  input.value = text;
}

async function revealValues(fields, els, values) {
  let filled = 0;
  const srcs = new Set();
  for (let i = 0; i < fields.length; i++) {
    const f = fields[i];
    const el = els[i];
    const v = values[f.name];
    el.classList.add("on");
    const under = el.querySelector(".under");
    if (f.type === "check") continue;
    if (v && v.value) {
      filled++;
      if (v.source && v.source.title) srcs.add(v.source.title);
      await typeInto(el.querySelector("input"), v.value);
      under.innerHTML = `<span class="chip src">${esc(v.source ? v.source.title : "your files")}</span>`;
    } else {
      el.classList.add("need");
      under.innerHTML = `<span class="chip src need">${v && v.masked ? "kept masked in your brain · type it yourself" : "not in your files · needs you"}</span>`;
    }
    await new Promise((r) => setTimeout(r, 70));
  }
  return { filled, sources: srcs.size };
}

pk.on("form:start", async (form) => {
  openCard("form", { readonly: true, value: "", placeholder: form.name });
  mood("reading");
  body.append(h(`<div class="formhead"><div class="t">${esc(form.title)}</div><div class="meta">${form.fields.length} fields · reading your brain…</div></div>`));
  const els = form.fields.map((f) => fieldEl(f));
  els.forEach((e) => body.append(e));
  footer(`${trust()}<span class="grow"></span><span class="muted">filling from your files…</span>`);
  let res = { values: {} };
  try { res = await pk.fillForm(form); } catch (e) { body.prepend(h(`<div class="note warn">${esc(String(e.message || e))}. Fill it by hand and save.</div>`)); }
  if (res.note) body.prepend(h(`<div class="note">${esc(res.note)}</div>`));
  const { filled, sources } = await revealValues(form.fields, els, res.values || {});
  body.querySelector(".formhead .meta").textContent = `${filled} of ${form.fields.filter((f) => f.type !== "check").length} filled from ${sources} file${sources === 1 ? "" : "s"} · check before you send it`;
  mood("happy", 900);
  footer(`${trust()}<span class="grow"></span><button class="btn primary" id="saveform">Save filled PDF</button>`);
  $("#saveform").addEventListener("click", async () => {
    const values = Object.fromEntries(form.fields.map((f, i) => [f.name, els[i].value()]));
    const out = await pk.saveForm(form.file, values);
    footer(`<span><span class="dot ok"></span>saved ${esc(out.split(/[\\/]/).pop())}</span><span class="grow"></span><button class="btn" id="reveal">${S.mac ? "Show in Finder" : "Show in folder"}</button>`);
    $("#reveal").addEventListener("click", () => pk.reveal(out));
  });
});

/* ---------------- fill anywhere ---------------- */
const FILL_SUGGEST = ["My tax number", "My address", "My IBAN", "My Aktenzeichen"];
async function openFill() {
  const target = await pk.fillTarget();
  openCard("fill", { focus: true, placeholder: "What goes in this field? e.g. my tax number" });
  const app_ = target ? target.name : S.mac ? "the app behind" : "the app behind (macOS only)";
  body.append(h(`<div class="note">Click into a field in <b>${esc(app_)}</b> first. I'll find the value in your files, you check it, then I put it in.</div>`));
  const sug = h(`<div class="suggest">${FILL_SUGGEST.map((s) => `<button class="chip">${esc(s)}</button>`).join("")}</div>`);
  sug.querySelectorAll("button").forEach((b) => b.addEventListener("click", () => fillField(b.textContent)));
  body.append(sug);
  footer(`${trust()}<span class="grow"></span><button class="btn" id="scan">Fill the whole form</button>`);
  $("#scan").addEventListener("click", scanForm);
}

async function fillField(text) {
  S.busy = true;
  mood("thinking");
  body.innerHTML = "";
  body.append(h(`<div class="toolline"><span class="spin"></span><span>looking for “${esc(text)}” in your files…</span></div>`));
  let r;
  try { r = await pk.fillField(text); } catch (e) { r = { error: String(e.message || e) }; }
  S.busy = false;
  mood("idle");
  body.innerHTML = "";
  const where = r.app || "the field";
  if (r.error) body.append(h(`<div class="note warn">${esc(r.error)}</div>`));
  else if (r.masked) body.append(h(`<div class="note warn">Your brain only keeps the last 4 characters of IBANs and passwords, on purpose. Type this one yourself.</div>`));
  else if (!r.value) body.append(h(`<div class="note">${esc(r.note || `I couldn't find “${text}” in your files.`)}</div>`));
  else {
    const el = h(`<div class="field on"><label>${esc(text)}</label><input type="text" /><div class="under"><span class="chip src">${esc(r.source ? r.source.title : "your files")}</span></div></div>`);
    body.append(el);
    const input = el.querySelector("input");
    await typeInto(input, r.value);
    footer(`${trust()}<span class="grow"></span><button class="btn" id="copy">Copy</button><button class="btn primary" id="insert">Put it in ${esc(where)}</button>`);
    $("#copy").addEventListener("click", () => { navigator.clipboard.writeText(input.value); $("#copy").textContent = "Copied"; });
    $("#insert").addEventListener("click", async () => {
      try {
        await pk.fillType([input.value], false);
        footer(`<span><span class="dot ok"></span>put in ${esc(where)} · check it before you submit</span>`);
        mood("happy", 900);
        closeT = setTimeout(close, 2600);
      } catch (e) { body.append(h(`<div class="note warn">${esc(String(e.message || e))}</div>`)); }
    });
    return;
  }
  footer(`${trust()}<span class="grow"></span><button class="btn" id="scan">Fill the whole form</button>`);
  $("#scan").addEventListener("click", scanForm);
}

async function scanForm() {
  card.dataset.kind = "fill";
  S.busy = true;
  mood("reading");
  body.innerHTML = "";
  body.append(h(`<div class="toolline"><span class="spin"></span><span>${S.shared ? "sending a screenshot of the form to the shared test brain…" : "reading the form on your screen, on this Mac…"}</span></div>`));
  footer(`${trust()}<span class="grow"></span><span class="muted">nothing is sent anywhere</span>`);
  let r;
  try { r = await pk.fillScan(); } catch (e) {
    S.busy = false;
    mood("idle");
    body.innerHTML = `<div class="note warn">${esc(String(e.message || e))}</div>`;
    return;
  }
  body.innerHTML = "";
  body.append(h(`<div class="formhead"><div class="t">Form in ${esc(r.app || "this app")}</div><div class="meta">${r.fields.length} fields · in Tab order from the field you're in</div></div>`));
  const els = r.fields.map((f) => fieldEl(f));
  els.forEach((e) => body.append(e));
  const { filled } = await revealValues(r.fields, els, r.values || {});
  S.busy = false;
  mood("happy", 900);
  footer(`${trust()}<span>· ${r.fields.length - filled} need you</span><span class="grow"></span><button class="btn primary" id="typeall">Fill ${filled} fields in ${esc(r.app || "the form")}</button>`);
  $("#typeall").addEventListener("click", async () => {
    try {
      await pk.fillType(els.map((e) => e.value()), true);
      footer(`<span><span class="dot ok"></span>filled · check every field, then submit it yourself</span>`);
    } catch (e) { body.prepend(h(`<div class="note warn">${esc(String(e.message || e))}</div>`)); }
  });
}
