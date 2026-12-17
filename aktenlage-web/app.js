/* Aktenlage web: plain JS, no build, nothing loaded from outside this server. */
"use strict";
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const S = { org: localStorage.org || "kanzlei-hartmann", as: localStorage.as || "", trace: null, target: null, users: [], health: null };
const ORGS = { "kanzlei-hartmann": { name: "Kanzlei Hartmann", ws: "Matters", wsOne: "Matter", kind: "law" },
  "praxis-dr-krueger": { name: "Praxis Dr. Krüger", ws: "Patients", wsOne: "Patient", kind: "practice" } };
const view = $("#view");

/* ---------------- api ---------------- */
async function api(path, opts = {}) {
  const headers = { "X-Org": S.org, ...(S.as ? { "X-Acting-As": S.as } : {}), ...(opts.body && !(opts.body instanceof FormData) ? { "Content-Type": "application/json" } : {}) };
  const r = await fetch("/api" + path, { ...opts, headers: { ...headers, ...(opts.headers || {}) },
    body: opts.body && !(opts.body instanceof FormData) ? JSON.stringify(opts.body) : opts.body });
  let data = null;
  try { data = await r.json(); } catch { data = {}; }
  if (data && data._trace) { setTarget(data._trace.db); if (!opts.quiet) { S.trace = { path, ...data._trace }; renderHood(); } }
  if (!r.ok) throw new Error(data?.detail || `${r.status}`);
  return data;
}
const fmtDate = (iso) => { if (!iso) return "—"; const d = String(iso).slice(0, 10).split("-"); return d.length === 3 ? `${d[2]}.${d[1]}.${d[0]}` : iso; };
const fmtTs = (iso) => { if (!iso) return ""; const d = new Date(iso); return d.toLocaleString("de-DE", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" }); };
const daysTo = (iso) => Math.round((new Date(iso + "T00:00:00") - new Date(new Date().toDateString())) / 864e5);
const eur = (v) => v.toLocaleString("de-DE", { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + " €";
const bytes = (n) => n > 1e6 ? (n / 1e6).toFixed(1) + " MB" : n > 1e3 ? Math.round(n / 1e3) + " KB" : n + " B";
function toast(msg) { const t = document.createElement("div"); t.className = "toast"; t.textContent = msg; document.body.append(t); setTimeout(() => t.remove(), 3200); }
function hl(text, q) {
  let out = esc(text);
  const words = (q || "").toLowerCase().match(/[\wäöüß]{4,}/g) || [];
  for (const w of words) { const stem = w.slice(0, Math.max(4, w.length - 3)); out = out.replace(new RegExp(`(${stem.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}[\\wäöüß]*)`, "gi"), "<mark>$1</mark>"); }
  return out;
}
const wsWord = () => ORGS[S.org].ws;
const md = (s) => esc(s).replace(/\*\*(.+?)\*\*/g, "<b>$1</b>").replace(/^#+\s*(.+)$/gm, "<b>$1</b>");
const docLink = (id, title) => `<a href="#/d/${esc(id)}">${esc(title)}</a>`;

/* ---------------- top bar: database target, acting as, org ---------------- */
function setTarget(db) {
  if (!db) return;
  S.target = db;
  const b = $("#dbbadge");
  b.classList.toggle("cloud", !!db.cloud);
  b.querySelector("span").textContent = db.cloud ? "MONGODB ATLAS · EU" : "SELF-HOSTED · 127.0.0.1:27018";
  b.title = db.where;
  $("#spine").innerHTML = db.cloud
    ? `Data: <b>MongoDB Atlas</b>, ${esc(db.where)}.<br>Models: this machine.`
    : `Data: <b>this server</b> (${esc(db.where)}).<br>Models: this machine.<br><b>0 B</b> sent out.`;
}
$("#dbbadge").addEventListener("click", (e) => {
  e.stopPropagation();
  $(".menu")?.remove();
  const m = document.createElement("div");
  m.className = "menu"; m.setAttribute("role", "menu");
  const r = e.currentTarget.getBoundingClientRect();
  m.style.top = r.bottom + 6 + "px"; m.style.right = Math.max(8, innerWidth - r.right) + "px";
  const opt = (t, title, sub) => `<button role="menuitemradio" aria-checked="${S.target?.target === t}" data-t="${t}"><b>${title}</b><small>${sub}</small></button>`;
  m.innerHTML = opt("local", "Self-hosted MongoDB", "127.0.0.1:27018 · the firm's own server") + opt("atlas", "MongoDB Atlas", "AWS Frankfurt · EU · same code, same indexes");
  document.body.append(m);
  m.addEventListener("click", async (ev) => {
    const btn = ev.target.closest("button"); if (!btn) return;
    m.remove();
    try { const r = await api("/target", { method: "POST", body: { target: btn.dataset.t } }); toast(`Now on ${r.label} · MongoDB ${r.server.version}`); $("#dbver").textContent = r.server.version.split("-")[0]; boot(); }
    catch (err) { toast("Could not switch: " + err.message); }
  });
  setTimeout(() => document.addEventListener("click", () => m.remove(), { once: true }));
});
$("#org").addEventListener("change", (e) => { S.org = localStorage.org = e.target.value; S.as = localStorage.as = ""; boot(); location.hash = "#/"; });
$("#actas").addEventListener("change", (e) => { S.as = localStorage.as = e.target.value; toast("Acting as " + e.target.selectedOptions[0].text); route(); counts(); });
$("#topsearch").addEventListener("submit", (e) => { e.preventDefault(); location.hash = "#/search?q=" + encodeURIComponent($("#q").value); });
document.addEventListener("keydown", (e) => {
  if (e.key === "/" && !/INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName)) { e.preventDefault(); $("#q").focus(); }
  if (e.altKey && e.code === "Space") { e.preventDefault(); bird.toggle(); }
  if (e.key === "Escape") { bird.close(); hood(false); }
});

/* ---------------- under the hood ---------------- */
function hood(open) {
  const d = $("#hood"); d.classList.toggle("open", open); d.setAttribute("aria-hidden", String(!open)); $("#hoodbtn").setAttribute("aria-expanded", String(open));
  if (open) renderHood();
}
$("#hoodbtn").addEventListener("click", () => hood(!$("#hood").classList.contains("open")));
$("#hoodbtn").addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); $("#hoodbtn").click(); } });
function renderHood() {
  const d = $("#hood"); if (!d.classList.contains("open") || !S.trace) return;
  const t = S.trace;
  d.innerHTML = `<div style="display:flex;align-items:center;gap:8px"><h2 style="margin:0">Under the hood</h2><button class="btn ghost" style="margin-left:auto" onclick="hood(false)">Close</button></div>
    <p class="muted" style="margin:6px 0 12px">The last screen came from these MongoDB queries. <span class="mono">GET /api${esc(t.path)}</span> · ${t.ms} ms · acting as <b>${esc(t.acting_as)}</b> · ${esc(t.db?.label)} (${esc(t.db?.where)})</p>
    ${(t.queries || []).map((q) => `<div class="q"><h3><span class="tag ink">${esc(q.kind)}</span> db.${esc(q.collection)}<span>${q.ms} ms · ${q.n} rows</span></h3><p class="muted" style="margin:0 0 8px">${esc(q.label)}</p><pre class="code">${esc(JSON.stringify(q.pipeline, null, 2))}</pre></div>`).join("") || `<p class="empty">No aggregation on this screen.</p>`}`;
}

/* ---------------- router ---------------- */
const routes = {};
async function route() {
  const [path, qs] = (location.hash.slice(1) || "/").split("?");
  const params = new URLSearchParams(qs || "");
  const parts = path.split("/").filter(Boolean);
  const name = parts[0] || "today";
  $$(".rail a").forEach((a) => a.toggleAttribute("aria-current", false));
  const navKey = { w: "workspaces", d: "register", conflict: "graph" }[name] || name;
  $(`.rail a[data-r="${navKey}"]`)?.setAttribute("aria-current", "page");
  const fn = routes[name] || routes.today;
  view.innerHTML = `<p class="muted">Loading…</p>`;
  try { await fn(parts.slice(1), params); }
  catch (err) { view.innerHTML = `<div class="err">${esc(err.message)}</div>`; }
  view.focus({ preventScroll: true });
}
addEventListener("hashchange", route);

/* ---------------- Today ---------------- */
routes.today = async () => {
  const d = await api("/today");
  const t = d.counts.totals?.[0] || {};
  const me = S.users.find((u) => u.id === (S.as || S.users[0]?.id));
  const hour = new Date().getHours();
  view.innerHTML = `
  <h1>${hour < 12 ? "Guten Morgen" : hour < 18 ? "Guten Tag" : "Guten Abend"}, ${esc(me?.name || "")}</h1>
  <p class="lede">${d.needs_you.length ? `${d.needs_you.length} things need you. ` : ""}${d.due.length ? `The next deadline is <b>${fmtDate(d.due[0].due)}</b>. ` : ""}Everything below comes from the files on this server, read and filed by the clerk.</p>
  <div class="kpis"><div><b>${t.docs ?? 0}</b><span>documents</span></div><div><b>${t.pages ?? 0}</b><span>pages read</span></div><div><b>${t.ocr ?? 0}</b><span>scans and photos (OCR)</span></div><div><b>${bytes(t.bytes || 0)}</b><span>originals in GridFS</span></div><div><b>${S.target?.cloud ? "EU" : "0 B"}</b><span>${S.target?.cloud ? "Atlas region" : "sent to any cloud"}</span></div></div>
  <div class="grid g2">
    <div class="grid">
      <section class="sheet"><header><h2>Needs you</h2><span class="aside">found by the agent</span></header>
        <ul class="list">${d.needs_you.map(needItem).join("") || `<li class="empty">Nothing waiting.</li>`}</ul></section>
      <section class="sheet"><header><h2>Due</h2><span class="aside">days left, Berlin time</span></header>
        <ul class="list">${d.due.map((x) => { const n = daysTo(x.due); return `<li class="binder ${n <= 7 ? "red" : ""}"><span class="days ${n <= 7 ? "hot" : ""}">${n}<small>${n === 1 ? "day" : "days"}</small></span><a class="row" href="#/w/${esc(x.workspace_id)}"><span><span class="t">${esc(x.title)}</span><br><span class="s">${esc(x.ws?.ref || "")} · ${esc(x.ws?.title || "")}</span><br><span class="s mono">${esc(x.detail)}</span></span></a></li>`; }).join("") || `<li class="empty">No open deadlines.</li>`}</ul></section>
    </div>
    <section class="sheet"><header><h2>Just filed</h2><span class="aside">live</span></header>
      <ul class="list">${d.filed.map((x) => `<li><a class="row" href="#/d/${esc(x._id)}"><span><span class="t">${esc(x.title)}</span><br><span class="s">${esc(x.doc_label || "")} · ${fmtDate(x.doc_date)} → ${esc(x.ws?.ref || "Posteingang")} ${esc(x.ws?.title || "")}</span>${x.filed_by === "agent" ? `<br><span class="tag ok">filed by the agent · ${esc(x.filed_why)}</span>` : ""}</span></a></li>`).join("")}</ul></section>
  </div>`;
};
function needItem(x) {
  const p = x.proof || {};
  const kind = x.kind === "conflict" ? `<span class="tag red">conflict check</span>` : `<span class="tag red">contradiction</span>`;
  const link = x.kind === "conflict" ? `#/conflict?name=${encodeURIComponent(x.title.replace("Possible conflict: ", ""))}` : `#/d/${esc(p.doc_id)}`;
  return `<li class="binder red"><a class="row" href="${link}"><span>${kind}<br><span class="t">${esc(x.title)}</span><br><span class="s">${esc(x.detail)}</span>${x.ws ? `<br><span class="s mono">${esc(x.ws.ref)} · ${esc(x.ws.title)}</span>` : ""}</span></a></li>`;
}

/* ---------------- Search ---------------- */
routes.search = async (_, params) => {
  const q = params.get("q") || "";
  $("#q").value = q;
  view.innerHTML = `<h1>Search every file</h1><p class="lede">Words and meaning at once, typos and German word forms included. You only see files you are allowed to see.</p>
    <form id="sf" class="field" style="margin-bottom:18px"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg><input id="sq" value="${esc(q)}" placeholder="z. B. Welche Zeugin hat den Wasserschaden gesehen?" aria-label="Search"><button class="btn">Search</button></form>
    <div class="chips" style="margin-bottom:18px">${(S.org === "kanzlei-hartmann" ? ["Welche Zeugin hat den Wasserschaden gesehen?", "12 O 345/26 Ladung", "Waschmaschinenschlauch", "Kündigung Frist Klage", "Jens Kramer"] : ["HbA1c Verlauf", "MRT Befund Knie", "Unterlagen Krankenkasse Frist", "Medikationsplan Metformin"]).map((s) => `<button class="chip" data-q="${esc(s)}">${esc(s)}</button>`).join("")}</div>
    <div id="res"></div>`;
  $("#sf").addEventListener("submit", (e) => { e.preventDefault(); location.hash = "#/search?q=" + encodeURIComponent($("#sq").value); });
  $$(".chip[data-q]").forEach((c) => c.addEventListener("click", () => location.hash = "#/search?q=" + encodeURIComponent(c.dataset.q)));
  if (!q) { $("#res").innerHTML = ""; return; }
  const d = await api("/search?q=" + encodeURIComponent(q) + "&limit=12");
  $("#res").innerHTML = `<section class="sheet"><header><h2>${d.results.length} documents</h2><span class="aside">${S.trace.ms} ms · ranks: words / meaning / reference</span></header>
    <ul class="list">${d.results.map((r) => `<li><a class="row" href="#/d/${esc(r.doc_id)}${r.page ? "?page=" + r.page + "&q=" + encodeURIComponent(q) : ""}"><span style="flex:1;min-width:0"><span class="t">${esc(r.title)}</span> <span class="s">· ${fmtDate(r.doc_date)}${r.page ? " · page " + r.page : ""} · ${esc(r.ws_label)}</span><div class="quote">${hl(r.snippet, q)}</div></span>
      <span class="why" style="flex:none;flex-direction:column;align-items:flex-end">${whyTags(r.why)}</span></a></li>`).join("") || `<li class="empty">Nothing in the files you can see.</li>`}</ul></section>`;
};
function whyTags(why = {}) {
  const lab = { lexical: "words", semantic: "meaning", exact: "Az.", agent: "agent" };
  return Object.entries(why).filter(([, v]) => v && v !== "NA").map(([k, v]) => `<span class="tag ${k === "exact" ? "ink" : ""}">${lab[k] || k} #${esc(v)}</span>`).join("");
}

/* ---------------- Ask ---------------- */
routes.ask = async (_, params) => {
  const ws = await api("/workspaces");
  const scope = params.get("ws") || "";
  const qs = S.org === "kanzlei-hartmann"
    ? ["Bereite mich auf die Verhandlung am 3. Februar vor.", "Was sagt Baufix zur Ursache des Wasserschadens?", "Wer ist Geschäftsführer der Baufix GmbH?", "Bis wann muss Herr Brandt Klage erheben?"]
    : ["Wie haben sich HbA1c und LDL bei Max Mustermann entwickelt?", "Was will die Krankenkasse bis wann?", "Was steht im MRT-Befund?"];
  view.innerHTML = `<h1>Ask the files</h1><p class="lede">Answers come only from documents you may open, each sentence with its source. The model runs on this machine. It organises what the files say; it gives no legal or medical advice.</p>
  <div class="grid g2"><div>
    <form id="af" class="sheet body" style="display:grid;gap:12px">
      <label>Scope <select id="ascope" aria-label="Which files to ask" style="height:36px;margin-left:8px;border:1px solid var(--rule-strong);border-radius:4px;background:var(--sheet);padding:0 8px"><option value="">All ${wsWord().toLowerCase()} I may see</option>${ws.items.map((w) => `<option value="${esc(w._id)}" ${w._id === scope ? "selected" : ""}>${esc(w.ref)} · ${esc(w.title)}</option>`).join("")}</select></label>
      <div class="field"><input id="aq" placeholder="Frage an die Akten…" aria-label="Question"><button class="btn">Ask</button></div>
      <div class="chips">${qs.map((s) => `<button type="button" class="chip" data-q="${esc(s)}">${esc(s)}</button>`).join("")}</div>
    </form>
    <section class="sheet" style="margin-top:20px"><header><h2>Answer</h2><span class="aside" id="amodel"></span></header><div class="body" id="ans"><p class="muted">Ask something.</p></div></section>
  </div><section class="sheet"><header><h2>Sources used</h2></header><ol class="list" id="asrc"></ol></section></div>`;
  const go = async (q) => {
    if (!q) return;
    $("#aq").value = q; $("#ans").innerHTML = `<p class="muted">Reading the files…</p>`; $("#asrc").innerHTML = "";
    const d = await api("/ask", { method: "POST", body: { q, workspace_id: $("#ascope").value || null } });
    $("#amodel").textContent = d.model;
    $("#ans").innerHTML = `<div class="answer">${md(d.answer).replace(/\[(\d+)\]/g, (_, n) => `<a class="src" href="#src${n}">${n}</a>`)}</div><p class="muted" style="margin:14px 0 0;font-size:12px">${esc(d.disclaimer)}</p>`;
    $("#asrc").innerHTML = d.sources.map((s) => `<li id="src${s.n}"><span class="src">${s.n}</span><span><a href="#/d/${esc(s.doc_id)}${s.page ? "?page=" + s.page : ""}" class="t">${esc(s.title)}</a> <span class="s">${fmtDate(s.date)}${s.page ? " · p. " + s.page : ""}</span><div class="quote">${esc(s.quote)}</div><span class="why">${whyTags(s.why)}</span></span></li>`).join("");
  };
  $("#af").addEventListener("submit", (e) => { e.preventDefault(); go($("#aq").value); });
  $$("#af .chip").forEach((c) => c.addEventListener("click", () => go(c.dataset.q)));
  if (params.get("q")) go(params.get("q"));
};

/* ---------------- Workspaces ---------------- */
routes.workspaces = async () => {
  const d = await api("/workspaces");
  const law = S.org === "kanzlei-hartmann";
  view.innerHTML = `<h1>${wsWord()}</h1><p class="lede">${law ? "Every matter is one paper file: its documents, deadlines, people and graph live in MongoDB with their own encryption key." : "Every patient has a dedicated profile: letters, labs, imaging and deadlines, each with their own encryption key."}</p>
  <section class="sheet"><table><thead><tr><th>${law ? "Az." : "Nr."}</th><th>${law ? "Matter" : "Patient"}</th><th>${law ? "Court / area" : "Insurer"}</th><th>Docs</th><th>Open</th><th>Next due</th></tr></thead><tbody>
  ${d.items.map((w) => `<tr class="click" data-href="#/w/${esc(w._id)}"><td class="mono">${esc(w.ref)}</td><td><a href="#/w/${esc(w._id)}"><b>${esc(w.title)}</b></a>${w.flags ? ` <span class="tag red">${w.flags} flag${w.flags > 1 ? "s" : ""}</span>` : ""}</td><td class="muted">${esc(law ? [w.court, w.area].filter(Boolean).join(" · ") : w.insurer || "")}</td><td class="mono">${w.docs}</td><td class="mono">${w.open}</td><td class="mono ${w.next_due && daysTo(w.next_due) <= 7 ? "" : "muted"}" style="${w.next_due && daysTo(w.next_due) <= 7 ? "color:var(--stamp-ink);font-weight:600" : ""}">${w.next_due ? fmtDate(w.next_due) : "—"}</td></tr>`).join("")}
  </tbody></table></section>`;
  rowLinks();
};
function rowLinks() { $$("tr.click").forEach((tr) => tr.addEventListener("click", (e) => { if (!e.target.closest("a")) location.hash = tr.dataset.href; })); }

routes.w = async ([id], params) => {
  const d = await api("/workspaces/" + encodeURIComponent(id));
  const w = d.workspace; const tab = params.get("tab") || "docs";
  const law = w.type === "matter";
  const open = d.tasks.filter((t) => t.status === "open" && t.kind !== "filed");
  view.innerHTML = `<p class="mono muted" style="margin:0 0 4px">${esc(w.ref)} ${law ? "· " + esc(w.court || "") : "· " + esc(w.insurer || "")}</p>
  <h1>${esc(w.title)}</h1>
  <p class="lede">${law ? esc(w.area || "") : "geb. " + fmtDate(w.dob)} · ${(w.parties || []).filter((p) => p.role !== "court").map((p) => `${esc(p.name)} <span class="muted">(${esc(p.role)})</span>`).join(", ")}${law && w.amount ? " · Streitwert " + eur(w.amount) : ""}</p>
  <div class="tabs" role="tablist">${[["docs", `Documents (${d.documents.length})`], ["tasks", `Found by the agent (${open.length})`], ["people", "People"], ["graph", "Graph"]].map(([k, l]) => `<button role="tab" aria-selected="${tab === k}" data-tab="${k}">${l}</button>`).join("")}
    <a class="btn ghost" style="margin-left:auto;align-self:center" href="#/ask?ws=${esc(w._id)}">Ask this file</a></div>
  <div id="wbody"></div>`;
  $$(".tabs button").forEach((b) => b.addEventListener("click", () => location.hash = `#/w/${id}?tab=${b.dataset.tab}`));
  const body = $("#wbody");
  if (tab === "docs") {
    body.innerHTML = `<section class="sheet"><table><thead><tr><th>Date</th><th>Document</th><th>From</th><th>Type</th><th>Pages</th></tr></thead><tbody>${d.documents.map((x) => `<tr class="click" data-href="#/d/${esc(x._id)}"><td class="mono">${fmtDate(x.doc_date)}</td><td><a href="#/d/${esc(x._id)}"><b>${esc(x.title)}</b></a>${x.ocr ? ' <span class="tag">OCR</span>' : ""}${(x.deadlines || []).length ? ' <span class="tag red">deadline</span>' : ""}<br><span class="s muted">${esc((x.summary || "").slice(0, 150))}</span></td><td class="muted">${esc((x.sender || "").slice(0, 40))}</td><td>${esc(x.doc_label || "")}</td><td class="mono">${x.pages ?? ""}</td></tr>`).join("")}</tbody></table></section>`;
    rowLinks();
  } else if (tab === "tasks") {
    body.innerHTML = `<section class="sheet"><ul class="list">${d.tasks.map((t) => `<li class="binder ${t.status === "open" && t.kind !== "deadline" ? "red" : ""}"><span style="flex:1"><span class="tag ${t.kind === "contradiction" || t.kind === "conflict" ? "red" : t.kind === "filed" ? "ok" : ""}">${esc(t.kind)}</span> <span class="t">${esc(t.title)}</span><br><span class="s">${esc(t.detail)}</span>${t.proof?.quote ? `<div class="quote">${esc(t.proof.quote)}</div>` : ""}${t.proof?.doc_id ? `<br><a class="s" href="#/d/${esc(t.proof.doc_id)}">${esc(t.proof.title || "open document")}</a>${t.proof.other_id ? ` ↔ <a class="s" href="#/d/${esc(t.proof.other_id)}">${esc(t.proof.other_title)}</a>` : ""}` : ""}</span>${t.status === "open" ? `<button class="btn ghost" data-done="${esc(t._id)}">Done</button>` : `<span class="tag ok">done</span>`}</li>`).join("") || `<li class="empty">Nothing yet.</li>`}</ul></section>`;
    $$("[data-done]").forEach((b) => b.addEventListener("click", async () => { await api(`/tasks/${b.dataset.done}/done`, { method: "POST", body: {} }); route(); }));
  } else if (tab === "people") {
    body.innerHTML = `<section class="sheet"><table><thead><tr><th>Name</th><th>Type</th><th>Role in the text</th><th>Documents</th></tr></thead><tbody>${d.people.map((p) => `<tr><td><b>${esc(p.name)}</b></td><td class="muted">${esc(p.type)}</td><td>${(p.roles || []).filter(Boolean).map((r) => `<span class="tag">${esc(r)}</span>`).join(" ")}</td><td class="mono">${p.n}</td></tr>`).join("")}</tbody></table></section>`;
  } else {
    body.innerHTML = `<div id="gwrap" class="graph"></div>`;
    drawGraph($("#gwrap"), await api("/graph/" + encodeURIComponent(id)));
  }
};

/* ---------------- Document ---------------- */
routes.d = async ([id], params) => {
  const d = await api("/documents/" + encodeURIComponent(id));
  const doc = d.document; const q = params.get("q") || "";
  let page = Math.max(1, Math.min(doc.pages || 1, +(params.get("page") || 1)));
  const isPdf = doc.kind === "pdf", isImg = doc.kind === "image";
  const tab = params.get("tab") || "facts";
  const pagesText = (doc.full_text || "").split("\f");
  view.innerHTML = `<p class="mono muted" style="margin:0 0 4px"><a href="#/w/${esc(doc.workspace_id)}">${esc(d.workspace?.ref || "Posteingang")} · ${esc(d.workspace?.title || "")}</a></p>
  <h1>${esc(doc.title)}</h1><p class="lede">${esc(doc.doc_label || "")} · ${fmtDate(doc.doc_date)} · from ${esc(doc.sender || "—")} · ${doc.pages || 1} page${doc.pages > 1 ? "s" : ""}${doc.ocr ? " · read by OCR on this machine" : ""}</p>
  <div class="grid g2">
    <div class="viewer">${isPdf ? `<div class="nav"><button id="pp" ${page <= 1 ? "disabled" : ""}>‹ Prev</button><span>page ${page} of ${doc.pages}</span><button id="pn" ${page >= doc.pages ? "disabled" : ""}>Next ›</button><a class="btn ghost" style="color:var(--paper);border-color:var(--ink-2);min-height:30px" href="/api/documents/${esc(id)}/file?org=${S.org}&as=${S.as}" target="_blank" rel="noopener">Original</a></div><img alt="Page ${page} of ${esc(doc.title)}" src="/api/documents/${esc(id)}/page/${page}.png?org=${S.org}&as=${S.as}">`
      : isImg ? `<img alt="${esc(doc.title)}" src="/api/documents/${esc(id)}/file?org=${S.org}&as=${S.as}">`
      : `<div class="textpage">${hl(doc.full_text || "", q)}</div>`}</div>
    <div>
      <div class="tabs" role="tablist">${[["facts", "Facts"], ["text", "Text"], ["access", "Access log"], ["stored", "Stored as"]].map(([k, l]) => `<button role="tab" aria-selected="${tab === k}" data-tab="${k}">${l}</button>`).join("")}</div>
      <div id="dbody"></div>
    </div>
  </div>`;
  const nav = (p, t = tab) => location.hash = `#/d/${id}?page=${p}&tab=${t}${q ? "&q=" + encodeURIComponent(q) : ""}`;
  $("#pp")?.addEventListener("click", () => nav(page - 1)); $("#pn")?.addEventListener("click", () => nav(page + 1));
  $$(".tabs button").forEach((b) => b.addEventListener("click", () => nav(page, b.dataset.tab)));
  const body = $("#dbody");
  if (tab === "facts") {
    const sens = Object.entries(doc.sensitive || {});
    body.innerHTML = `${d.flags.map((f) => `<div class="sheet binder red" style="margin-bottom:12px;padding:12px 14px"><span class="tag red">${esc(f.kind)}</span> <b>${esc(f.title)}</b><br><span class="s muted">${esc(f.detail)}</span>${f.proof?.other_id && f.proof.other_id !== id ? `<br><a href="#/d/${esc(f.proof.other_id)}">→ ${esc(f.proof.other_title)}</a>` : f.proof?.doc_id && f.proof.doc_id !== id ? `<br><a href="#/d/${esc(f.proof.doc_id)}">→ ${esc(f.proof.title)}</a>` : ""}${f.proof?.quote ? `<div class="quote">${esc(f.proof.quote)}</div>` : ""}</div>`).join("")}
    <section class="sheet"><table><tbody>
      <tr><th>Summary</th><td>${esc(doc.summary)}</td></tr>
      <tr><th>References</th><td class="mono">${(doc.refs || []).map(esc).join(", ") || "—"}</td></tr>
      <tr><th>People</th><td>${(doc.people || []).map((p) => `${esc(p.name)} <span class="tag">${esc(p.role)}</span>`).join("<br>") || "—"}</td></tr>
      <tr><th>Organisations</th><td>${(doc.orgs || []).map(esc).join(", ") || "—"}</td></tr>
      <tr><th>Amounts</th><td class="mono">${(doc.money || []).map(eur).join(" · ") || "—"}</td></tr>
      <tr><th>Deadlines</th><td>${(doc.deadlines || []).map((x) => `<b>${fmtDate(x.due)}</b> ${esc(x.what)}<br><span class="s muted mono">${esc(x.basis)}</span>`).join("<br>") || "—"}</td></tr>
      ${sens.length ? `<tr><th>Encrypted</th><td>${sens.map(([k, v]) => `<div style="margin-bottom:6px"><span class="tag ink">${esc(k)}</span> <span class="mono">${esc(v.value || v.masked || "")}</span> <span class="s muted">· stored as ${esc(v.stored_as)}</span></div>`).join("")}${doc.key_alive ? `<button class="btn ghost" id="reveal">Reveal (logged)</button>` : `<span class="tag red">key destroyed · unreadable</span>`}</td></tr>` : ""}
      <tr><th>Filed</th><td>${doc.filed_by === "agent" ? `by the agent · ${esc(doc.filed_why)}` : "from its folder"} · <span class="mono muted">${esc(doc.sha256?.slice(0, 16))}…</span></td></tr>
    </tbody></table></section>
    ${d.similar.length ? `<h3 style="margin-top:16px">Similar documents</h3><ul class="list sheet">${d.similar.map((s) => `<li><a class="row" href="#/d/${esc(s.doc_id)}"><span><span class="t">${esc(s.title)}</span> <span class="s">${fmtDate(s.doc_date)} · ${(s.score * 100).toFixed(0)}%</span></span></a></li>`).join("")}</ul>` : ""}`;
    $("#reveal")?.addEventListener("click", async () => { const r = await api(`/documents/${id}?reveal=true`); Object.entries(r.document.sensitive).forEach(([k, v]) => toast(`${k}: ${v.value}`)); });
  } else if (tab === "text") {
    body.innerHTML = `<section class="sheet body"><p class="muted mono" style="margin-top:0">${doc.ocr ? "OCR text (Tesseract, deu+eng)" : "Text layer"} · page ${page}</p><div style="white-space:pre-wrap;font:13px/20px var(--mono)">${hl(pagesText[page - 1] ?? doc.full_text ?? "", q)}</div></section>`;
  } else if (tab === "access") {
    body.innerHTML = `<section class="sheet"><table><thead><tr><th>When</th><th>Who</th><th>What</th></tr></thead><tbody>${d.access.map((a) => `<tr><td class="mono">${fmtTs(a.ts)}</td><td>${esc(a.actor)}</td><td>${esc(a.action)}</td></tr>`).join("")}</tbody></table><p class="muted body" style="margin:0">Every read lands in <span class="mono">db.audit</span>, a time-series collection kept six years. It stores ids, never contents.</p></section>`;
  } else {
    const r = await api(`/documents/${id}/raw`);
    body.innerHTML = `<p class="muted" style="margin-top:0">What anyone with database access sees, without the firm's key. Sensitive fields are ciphertext (BSON subtype 6), encrypted on this server before they reach MongoDB.</p><pre class="code">${esc(JSON.stringify(r.record, null, 2))}</pre>`;
  }
};

/* ---------------- Register ---------------- */
routes.register = async (_, params) => {
  const qs = new URLSearchParams(params); qs.set("limit", "60");
  const d = await api("/documents?" + qs);
  const set = (k, v) => { const p = new URLSearchParams(params); if (p.get(k) === v) p.delete(k); else p.set(k, v); location.hash = "#/register?" + p; };
  const sortBy = (f) => { const p = new URLSearchParams(params); const cur = p.get("sort") || "doc_date"; p.set("sort", f); p.set("order", cur === f && p.get("order") !== "1" ? "1" : "-1"); location.hash = "#/register?" + p; };
  view.innerHTML = `<h1>Register</h1><p class="lede">Every file in one list, with filters and counts.</p>
  <div class="grid" style="grid-template-columns:240px minmax(0,1fr)">
    <aside class="facets sheet body">
      <h3>Type</h3>${d.facets.doc_type.map((f) => `<button aria-pressed="${params.get("doc_type") === f._id}" data-k="doc_type" data-v="${esc(f._id)}"><span>${esc(f.label)}</span><span class="mono">${f.n}</span></button>`).join("")}
      <h3>${ORGS[S.org].wsOne}</h3>${d.facets.workspace.map((f) => `<button aria-pressed="${params.get("workspace_id") === f._id}" data-k="workspace_id" data-v="${esc(f._id)}"><span>${esc(f.label)}</span><span class="mono">${f.n}</span></button>`).join("")}
      <h3>Year</h3>${d.facets.year.map((f) => `<button aria-pressed="${params.get("year") === f._id}" data-k="year" data-v="${esc(f._id)}"><span>${esc(f._id)}</span><span class="mono">${f.n}</span></button>`).join("")}
    </aside>
    <section class="sheet"><header><h2>${d.total} documents</h2><span class="aside">showing ${d.rows.length}</span></header>
      <table><thead><tr>${[["doc_date", "Date"], ["title", "Document"], ["sender", "From"], ["doc_type", "Type"]].map(([f, l]) => `<th><button data-sort="${f}">${l}${(params.get("sort") || "doc_date") === f ? (params.get("order") === "1" ? " ↑" : " ↓") : ""}</button></th>`).join("")}<th>${ORGS[S.org].wsOne}</th><th>Due</th></tr></thead>
      <tbody>${d.rows.map((x) => { const due = (x.deadlines || []).map((y) => y.due).sort()[0]; return `<tr class="click" data-href="#/d/${esc(x._id)}"><td class="mono">${fmtDate(x.doc_date)}</td><td><a href="#/d/${esc(x._id)}"><b>${esc(x.title)}</b></a></td><td class="muted">${esc((x.sender || "").slice(0, 36))}</td><td>${esc(x.doc_label)}</td><td class="muted" style="font-size:12px">${esc(x.ws_label)}</td><td class="mono" style="${due && daysTo(due) >= 0 && daysTo(due) <= 14 ? "color:var(--stamp-ink);font-weight:600" : ""}">${due ? fmtDate(due) : ""}</td></tr>`; }).join("")}</tbody></table></section>
  </div>`;
  $$(".facets button").forEach((b) => b.addEventListener("click", () => set(b.dataset.k, b.dataset.v)));
  $$("th button[data-sort]").forEach((b) => b.addEventListener("click", () => sortBy(b.dataset.sort)));
  rowLinks();
};

/* ---------------- Graph & conflict check ---------------- */
routes.graph = async (_, params) => {
  const ws = await api("/workspaces");
  const id = params.get("ws") || ws.items.find((w) => w._id === "m_2026-0417")?._id || ws.items[0]?._id;
  view.innerHTML = `<h1>Graph &amp; conflict check</h1><p class="lede">Who is connected to whom across the files, and the sentence that proves each link.</p>
  <div class="grid g2"><div>
    <label>${ORGS[S.org].wsOne} <select id="gws" aria-label="Matter" style="height:36px;margin:0 0 12px 8px;border:1px solid var(--rule-strong);border-radius:4px;background:var(--sheet);padding:0 8px">${ws.items.map((w) => `<option value="${esc(w._id)}" ${w._id === id ? "selected" : ""}>${esc(w.ref)} · ${esc(w.title)}</option>`).join("")}</select></label>
    <div id="gwrap" class="graph"></div></div>
    <div><section class="sheet"><header><h2>Conflict check</h2><span class="aside">two links deep</span></header>
      <form id="cf" class="body"><div class="field"><input id="cn" aria-label="Name to check for conflicts" placeholder="Name of a new client or opponent" value="${esc(params.get("name") || "")}"><button class="btn">Check</button></div><p class="muted" style="margin:8px 0 0;font-size:12px">Typos and umlauts are fine: Krämer, J. Kramer.</p></form>
      <div id="cres"></div></section></div></div>`;
  $("#gws").addEventListener("change", (e) => location.hash = "#/graph?ws=" + e.target.value);
  $("#cf").addEventListener("submit", (e) => { e.preventDefault(); check($("#cn").value); });
  drawGraph($("#gwrap"), await api("/graph/" + encodeURIComponent(id)));
  if (params.get("name")) check(params.get("name"));
  async function check(name) {
    const r = await api("/conflict?name=" + encodeURIComponent(name));
    $("#cres").innerHTML = r.matches.length ? `<ul class="list">${r.matches.map((m) => `<li class="binder red"><span><span class="tag red">${esc(m.role)} in ${esc(m.matter.ref)}</span> <span class="s">${m.hops} hop${m.hops > 1 ? "s" : ""}</span><div style="margin-top:8px">${m.chain.map((c) => c.node ? `<b>${esc(c.node)}</b>` : `<span class="muted"> —${esc(c.edge)}→ </span>`).join("")}</div>${m.chain.filter((c) => c.proof).map((c) => `<div class="quote">${esc(c.proof)}</div>`).join("")}<a class="s" href="#/w/${esc(m.matter.id)}">Open ${esc(m.matter.title)}</a></span></li>`).join("")}</ul>`
      : `<p class="body"><span class="tag ok">no conflict found</span> for “${esc(name)}” in ${esc(ORGS[S.org].name)}'s files.</p>`;
  }
};
routes.conflict = async (_, params) => { location.replace("#/graph?name=" + encodeURIComponent(params.get("name") || "")); };

function drawGraph(el, g) {
  const W = 760, H = 560;
  if (!g.nodes.length) { el.innerHTML = `<p class="empty">No graph yet.</p>`; return; }
  const N = g.nodes.map((n, i) => ({ ...n, x: W / 2 + Math.cos(i * 2.4) * (n.type === "matter" ? 0 : 160 + (i % 3) * 50), y: H / 2 + Math.sin(i * 2.4) * (n.type === "matter" ? 0 : 150 + (i % 3) * 40), vx: 0, vy: 0 }));
  const idx = Object.fromEntries(N.map((n, i) => [n.id, i]));
  const L = g.links.filter((l) => l.a in idx && l.b in idx);
  for (let it = 0; it < 260; it++) {
    for (let i = 0; i < N.length; i++) for (let j = i + 1; j < N.length; j++) {
      const a = N[i], b = N[j]; let dx = a.x - b.x, dy = a.y - b.y; const d2 = dx * dx + dy * dy + 0.01, f = 5200 / d2;
      const d = Math.sqrt(d2); dx /= d; dy /= d; a.vx += dx * f; a.vy += dy * f; b.vx -= dx * f; b.vy -= dy * f;
    }
    for (const l of L) { const a = N[idx[l.a]], b = N[idx[l.b]]; const dx = b.x - a.x, dy = b.y - a.y; const d = Math.hypot(dx, dy) || 1; const f = (d - 150) * 0.02; a.vx += dx / d * f; a.vy += dy / d * f; b.vx -= dx / d * f; b.vy -= dy / d * f; }
    for (const n of N) { if (n.type === "matter") { n.x = W / 2; n.y = H / 2; continue; } n.vx += (W / 2 - n.x) * 0.002; n.vy += (H / 2 - n.y) * 0.002; n.x += Math.max(-12, Math.min(12, n.vx)); n.y += Math.max(-12, Math.min(12, n.vy)); n.vx *= 0.55; n.vy *= 0.55; n.x = Math.max(70, Math.min(W - 70, n.x)); n.y = Math.max(30, Math.min(H - 30, n.y)); }
  }
  // Labels as boxes: nudge apart the nodes whose labels collide, and keep every label inside the frame.
  const box = (n) => { const w = Math.min(n.label.length, n.type === "doc" ? 28 : 34) * 6.6 + (n.type === "matter" ? 26 : 15); return { x0: n.x - 12, x1: n.x + w, y0: n.y - 13, y1: n.y + (n.sub && n.type !== "doc" ? 22 : 9) }; };
  for (let it = 0; it < 120; it++) {
    let moved = false;
    for (let i = 0; i < N.length; i++) for (let j = i + 1; j < N.length; j++) {
      const a = box(N[i]), b = box(N[j]);
      if (a.x0 < b.x1 && b.x0 < a.x1 && a.y0 < b.y1 && b.y0 < a.y1) {
        const up = N[i].y <= N[j].y ? N[i] : N[j], down = up === N[i] ? N[j] : N[i], push = Math.min(a.y1, b.y1) - Math.max(a.y0, b.y0) + 2;
        if (up.type !== "matter") up.y -= push / 2; if (down.type !== "matter") down.y += push / 2; moved = true;
      }
    }
    for (const n of N) { if (n.type === "matter") continue; const b = box(n); n.x = Math.max(24, Math.min(W - (b.x1 - n.x) - 8, n.x)); n.y = Math.max(20, Math.min(H - 24, n.y)); }
    if (!moved) break;
  }
  const col = { matter: "#1A1714", person: "#FFFDF8", org: "#D8CCB6", court: "#E9E2D5", doc: "#F7F4EE" };
  el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Graph of the file">
    ${L.map((l) => { const a = N[idx[l.a]], b = N[idx[l.b]]; const red = l.kind === "officer_of" || l.role === "opponent"; return `<line x1="${a.x}" y1="${a.y}" x2="${b.x}" y2="${b.y}" stroke="${red ? "#ED1C24" : "#BDB3A2"}" stroke-width="${red ? 2 : 1.2}"><title>${esc(l.why || l.role || l.kind)}: ${esc(l.passage)}</title></line>`; }).join("")}
    ${N.map((n) => `<g transform="translate(${n.x},${n.y})">${n.type === "doc" ? `<rect x="-9" y="-11" width="18" height="22" fill="${col.doc}" stroke="#6B6258"/>` : `<circle r="${n.type === "matter" ? 20 : 11}" fill="${col[n.type] || "#fff"}" stroke="#1A1714" stroke-width="1.4"/>`}${n.type === "matter" ? `<circle r="4" fill="#ED1C24"/>` : ""}<text x="${n.type === "matter" ? 26 : 15}" y="4">${esc(n.label.length > (n.type === "doc" ? 28 : 34) ? n.label.slice(0, n.type === "doc" ? 27 : 33) + "…" : n.label)}</text>${n.sub && n.type !== "doc" ? `<text x="${n.type === "matter" ? 26 : 15}" y="18" style="fill:#6B6258;font-size:11px">${esc(n.sub.slice(0, 40))}</text>` : ""}<title>${esc(n.label)}</title></g>`).join("")}
  </svg><p class="muted" style="font-size:12px">Red: managing-director and opponent links, the path a conflict check walks. Hover a line for the sentence that proves it.</p>`;
}

/* ---------------- Bulk import ---------------- */
routes.batch = async () => {
  const d = await api("/batches");
  view.innerHTML = `<h1>Bulk import</h1><p class="lede">Point the clerk at an archive. Each file is stored in GridFS, read (OCR for scans), split, embedded on this machine and written in one transaction. The agent then files and checks it from the change stream.</p>
  <div class="sheet body" style="display:flex;gap:12px;align-items:center;flex-wrap:wrap;margin-bottom:20px"><b>Archive:</b> <span class="mono">corpus/${esc(S.org)}</span><button class="btn" id="go">Import again</button><span class="muted">Duplicates are skipped by SHA-256 (unique index).</span></div>
  <div id="blist"></div>`;
  $("#go").addEventListener("click", async () => { const r = await api("/batches", { method: "POST", body: { label: "Archiv" } }); toast(`Batch ${r.batch_id}: ${r.total} files`); poll(); });
  const paint = (items) => {
    $("#blist").innerHTML = items.map((b) => { const c = b.counts || {}; const tot = b.total || 1; const pct = (n) => (100 * (n || 0) / tot).toFixed(1) + "%";
      const tp = b.throughput || []; const max = Math.max(1, ...tp.map((t) => t.per_min || 0));
      return `<section class="sheet" style="margin-bottom:16px"><header><h2>${esc(b.label)}</h2><span class="aside">${esc(b._id)} · ${b.finished_at ? "finished" : "running"} · ${bytes(b.bytes || 0)}</span></header><div class="body">
      <div class="bar" aria-label="progress"><i style="width:${pct(c.ready)};background:var(--ink)"></i><i style="width:${pct((c.indexed || 0) - (c.ready || 0))};background:var(--ink-3)"></i><i style="width:${pct((c.received || 0) - (c.indexed || 0))};background:var(--kraft)"></i></div>
      <div class="kpis" style="margin:12px 0 0"><div><b>${tot}</b><span>files</span></div><div><b>${c.received || 0}</b><span>received · in GridFS</span></div><div><b>${c.indexed || 0}</b><span>searchable · text + vectors</span></div><div><b>${c.ready || 0}</b><span>understood · filed, linked</span></div><div><b>${c.duplicate || 0}</b><span>duplicates skipped</span></div><div><b>${c.failed || 0}</b><span>failed</span></div></div>
      ${tp.length ? `<svg viewBox="0 0 600 80" style="width:100%;height:80px;margin-top:12px" aria-label="throughput"><polyline fill="none" stroke="#1A1714" stroke-width="2" points="${tp.map((t, i) => `${(i / Math.max(1, tp.length - 1)) * 600},${78 - (t.per_min / max) * 70}`).join(" ")}"/></svg><p class="muted mono" style="margin:0;font-size:12px">peak ${Math.round(max)} files/min · moving average</p>` : ""}
      </div></section>`; }).join("") || `<p class="empty">No batch yet.</p>`;
  };
  paint(d.items);
  let timer;
  const poll = async () => { clearTimeout(timer); if (!location.hash.startsWith("#/batch")) return; const r = await api("/batches"); paint(r.items); if (r.items[0] && !r.items[0].finished_at) timer = setTimeout(poll, 1500); };
  poll();
};

/* ---------------- What the agent did ---------------- */
routes.agent = async () => {
  const [sys, today] = await Promise.all([api("/system"), api("/today")]);
  view.innerHTML = `<h1>What the clerk did</h1><p class="lede">The agent listens to a MongoDB change stream on <span class="mono">documents</span>. When a file becomes searchable it files it, links it in the graph, turns deadlines into tasks, checks names for conflicts and compares the file with the rest of its matter. Code decides the facts; no language model is asked. It resumes from its token after a restart.</p>
  <div class="kpis"><div><b>${sys.agent.running ? "running" : "stopped"}</b><span>agent · ${esc(sys.agent.target || "")}</span></div><div><b>${sys.agent.processed}</b><span>understood since start</span></div><div><b>${today.needs_you.length}</b><span>need you</span></div><div><b>${today.due.length}</b><span>open deadlines</span></div></div>
  <div class="grid g2"><section class="sheet"><header><h2>Live</h2><span class="aside">live</span></header><ul class="list" id="live"><li class="empty">Waiting for the next file… drop one on the bird.</li></ul></section>
  <section class="sheet"><header><h2>Needs you</h2></header><ul class="list">${today.needs_you.map(needItem).join("") || `<li class="empty">Nothing.</li>`}</ul></section></div>`;
};

/* ---------------- System & privacy ---------------- */
routes.system = async () => {
  const d = await api("/system");
  const s = d.server;
  view.innerHTML = `<h1>${s.cloud ? "Same code, on MongoDB Atlas" : "Everything runs on one server in this office"}</h1>
  <p class="lede">${s.cloud ? `Right now the data sits in <b>MongoDB Atlas</b> (${esc(s.where)}). The models still run on this machine. Switch to self-hosted in the top bar: same collections, same search and vector indexes, same queries.` : `MongoDB, the models and the clerk run on the firm's own server. <span class="stamp">0 bytes left this server today</span>`}</p>
  <div class="grid g2">
    <section class="sheet"><header><h2>Where each part runs</h2></header><ul class="list">
      <li><span class="tag ${s.cloud ? "" : "ink"}">${s.cloud ? "Atlas" : "local"}</span><span><b>MongoDB ${esc(s.version)}</b> · replica set ${esc(s.replica_set)}<br><span class="s mono">${esc(s.where)} · db ${esc(s.db)}</span></span></li>
      ${d.models.map((m) => `<li><span class="tag ${m.local ? "ink" : "red"}">${m.local ? "local" : "remote"}</span><span><b>${esc(m.name)}</b> · ${esc(m.model)} ${m.up ? `<span class="tag ok">up</span>` : `<span class="tag">off</span>`}<br><span class="s mono">${esc(m.url)}</span></span></li>`).join("")}
      <li><span class="tag ink">local</span><span><b>Agent</b> · change stream on documents · ${d.agent.running ? "running" : "stopped"}</span></li></ul></section>
    <section class="sheet"><header><h2>What this means for the firm</h2></header><ul class="list">
      <li><span><b>§ 203 StGB, § 43e BRAO</b><br><span class="s">Client secrets never go to a third party's AI. Models run on the firm's hardware.</span></span></li>
      <li><span><b>Art. 9 GDPR</b><br><span class="s">Health data stays in the practice. Each patient has their own key.</span></span></li>
      <li><span><b>Ethical walls</b><br><span class="s">Every query filters by the files you are on. Try “Acting as” in the top bar.</span></span></li>
      <li><span><b>Every read logged</b><br><span class="s">db.audit is a time-series collection, kept six years, ids only.</span></span></li>
      <li><span><b>Delete means gone</b><br><span class="s">Destroy a file's key and its encrypted fields are unreadable everywhere, backups included.</span></span></li></ul></section>
  </div>
  <div class="grid g2" style="margin-top:20px">
    <section class="sheet"><header><h2>Collections</h2><span class="aside">one database: ${esc(s.db)}</span></header><table><thead><tr><th>Collection</th><th>Docs</th><th>Indexes</th></tr></thead><tbody>
      ${d.collections.map((c) => `<tr><td class="mono">${esc(c.name)}</td><td class="mono">${c.count}</td><td class="mono muted" style="font-size:12px">${c.indexes.map(esc).join(", ")}</td></tr>`).join("")}
      ${d.search_indexes.map((i) => `<tr><td class="mono">${esc(i.collection)} · ${esc(i.name)}</td><td><span class="tag ${i.queryable ? "ok" : ""}">${esc(i.status)}</span></td><td class="mono muted" style="font-size:12px">${esc(i.type)}${i.name === "vec" ? " · 768-d cosine" : i.name === "text" ? " · lucene.german" : " · autocomplete"}</td></tr>`).join("")}
    </tbody></table></section>
    <section class="sheet"><header><h2>Keys and access</h2><span class="aside">client-side field encryption · one key per file</span></header>
      <table><thead><tr><th>${ORGS[S.org].wsOne}</th><th>Key created</th><th></th></tr></thead><tbody>${d.keys.filter((k) => !k.workspace_id.startsWith("inbox_")).map((k) => `<tr><td>${esc(k.label)}</td><td class="mono">${fmtTs(k.created)}</td><td><button class="btn ghost" data-destroy="${esc(k.workspace_id)}">Destroy key</button></td></tr>`).join("")}</tbody></table>
      <h3 class="body" style="margin:0;padding-bottom:0">Access log</h3><table><tbody>${d.log.slice(0, 12).map((a) => `<tr><td class="mono">${fmtTs(a.ts)}</td><td>${esc(a.actor)}</td><td>${esc(a.action)}</td><td class="mono muted">${esc(a.workspace_id || "")}</td></tr>`).join("")}</tbody></table></section>
  </div>`;
  $$("[data-destroy]").forEach((b) => b.addEventListener("click", async () => {
    const id = b.dataset.destroy;
    if (!confirm(`Destroy the key of ${id}? Its encrypted fields (IBAN, date of birth, insurance number) become unreadable for good, in every backup. Test data only.`)) return;
    await api(`/workspaces/${id}/destroy-key`, { method: "POST", body: { confirm: id } }); toast("Key destroyed."); route();
  }));
};

/* ---------------- floating bird ---------------- */
const bird = (() => {
  const el = $("#bird"), pill = $("#birdpill"), panel = $("#birdpanel");
  let pos = JSON.parse(localStorage.bird || "null") || { x: innerWidth - 72, y: innerHeight - 96 };
  let drag = null, moved = false;
  const place = () => {
    pos.x = Math.max(8, Math.min(innerWidth - 56, pos.x)); pos.y = Math.max(64, Math.min(innerHeight - 56, pos.y));
    el.style.left = pos.x + "px"; el.style.top = pos.y + "px";
    const right = pos.x > innerWidth / 2;
    el.classList.toggle("docked-right", pos.x >= innerWidth - 60); el.classList.toggle("docked-left", pos.x <= 12);
    pill.style.flexDirection = right ? "row-reverse" : "row";
    $(".txt", pill).style.padding = right ? "0 0 0 18px" : "0 18px 0 0";
    el.style.transform = right ? `translateX(calc(-100% + 48px))` : "";
    panel.style[right ? "right" : "left"] = "0"; panel.style[right ? "left" : "right"] = "auto";
    const below = pos.y < innerHeight / 2;
    panel.style[below ? "top" : "bottom"] = "56px"; panel.style[below ? "bottom" : "top"] = "auto";
  };
  pill.addEventListener("pointerdown", (e) => { drag = { dx: e.clientX - pos.x, dy: e.clientY - pos.y, sx: e.clientX, sy: e.clientY }; moved = false; pill.setPointerCapture(e.pointerId); });
  pill.addEventListener("pointermove", (e) => {
    if (!drag) return;
    if (!moved && Math.hypot(e.clientX - drag.sx, e.clientY - drag.sy) < 5) return;
    moved = true; el.classList.add("dragging"); pos.x = e.clientX - drag.dx; pos.y = e.clientY - drag.dy; el.style.transform = ""; el.style.left = pos.x + "px"; el.style.top = pos.y + "px";
  });
  pill.addEventListener("pointerup", () => {
    if (!drag) return; drag = null; el.classList.remove("dragging");
    if (moved) { if (pos.x > innerWidth - 120) pos.x = innerWidth - 52; if (pos.x < 80) pos.x = 4; localStorage.bird = JSON.stringify(pos); place(); }
    else toggle();
  });
  pill.addEventListener("keydown", (e) => { const k = { ArrowLeft: [-24, 0], ArrowRight: [24, 0], ArrowUp: [0, -24], ArrowDown: [0, 24] }[e.key]; if (k && e.shiftKey) { e.preventDefault(); pos.x += k[0]; pos.y += k[1]; place(); localStorage.bird = JSON.stringify(pos); } });
  addEventListener("resize", place);
  function toggle() { el.classList.contains("open") ? close() : open(); }
  function close() { el.classList.remove("open"); pill.setAttribute("aria-expanded", "false"); }
  async function open() {
    el.classList.add("open"); pill.setAttribute("aria-expanded", "true");
    panel.innerHTML = `<header><span><b>${esc(ORGS[S.org].name)}</b><small>${S.target?.cloud ? "MONGODB ATLAS · EU" : "SELF-HOSTED · 0 B SENT"}</small></span><button type="button" id="bfull" aria-label="Open full screen" title="Open Ask">↗</button><button type="button" id="bclose" aria-label="Close">✕</button></header>
      <section><form id="bask" class="field" style="height:40px"><input id="bq" placeholder="Ask the files…" aria-label="Ask the files"></form><div id="bans"></div></section>
      <section><h4>Needs you</h4><ul class="list" id="bneeds"><li class="muted">…</li></ul></section>
      <section><h4>Just filed</h4><ul class="list" id="bfiled"></ul></section>
      <section><div class="drop" id="bdrop">Drop a file here. It is read on this machine and filed in seconds.<br><input type="file" id="bfile" style="margin-top:8px"></div></section>`;
    $("#bclose").onclick = close; $("#bfull").onclick = () => { close(); location.hash = "#/ask"; };
    $("#bq").focus();
    $("#bask").onsubmit = async (e) => { e.preventDefault(); const q = $("#bq").value; if (!q) return; $("#bans").innerHTML = `<p class="muted">Reading…</p>`;
      const d = await api("/ask", { method: "POST", body: { q } });
      $("#bans").innerHTML = `<div class="answer" style="margin-top:10px;font-size:13px">${md(d.answer).replace(/\[(\d+)\]/g, (_, n) => { const s = d.sources[n - 1]; return s ? `<a class="src" href="#/d/${esc(s.doc_id)}" title="${esc(s.title)}">${n}</a>` : n; })}</div>`; };
    const t = await api("/today", { quiet: true });
    $("#bneeds").innerHTML = t.needs_you.slice(0, 3).map((x) => `<li style="padding:8px 0">${needItem(x).replace(/^<li[^>]*>|<\/li>$/g, "")}</li>`).join("") || `<li class="muted" style="padding:6px 0">Nothing.</li>`;
    $("#bfiled").innerHTML = t.filed.slice(0, 4).map((x) => `<li style="padding:6px 0"><a href="#/d/${esc(x._id)}"><b>${esc(x.title)}</b></a><br><span class="s">→ ${esc(x.ws?.ref || "Posteingang")}</span></li>`).join("");
    const drop = $("#bdrop");
    const send = async (f) => { drop.textContent = `Reading ${f.name}…`; el.classList.add("busy"); const fd = new FormData(); fd.append("file", f);
      try { const r = await api("/upload", { method: "POST", body: fd }); drop.innerHTML = r.duplicate ? "Already in the files." : `<b>${esc(r.title)}</b> read in ${r.ms} ms. The agent is filing it…`; }
      catch (err) { drop.textContent = "Could not read: " + err.message; } el.classList.remove("busy"); };
    ["dragenter", "dragover"].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.add("over"); }));
    drop.addEventListener("dragleave", () => drop.classList.remove("over"));
    drop.addEventListener("drop", (e) => { e.preventDefault(); drop.classList.remove("over"); if (e.dataTransfer.files[0]) send(e.dataTransfer.files[0]); });
    $("#bfile").onchange = (e) => e.target.files[0] && send(e.target.files[0]);
  }
  document.addEventListener("pointerdown", (e) => { if (el.classList.contains("open") && !el.contains(e.target)) close(); });
  place();
  return { toggle, close, open, status(txt, busy) { $("#birdtxt").innerHTML = txt; el.classList.toggle("busy", !!busy); } };
})();

/* ---------------- live: change streams via SSE ---------------- */
let es;
function live() {
  es?.close();
  es = new EventSource(`/api/events?org=${S.org}`);
  let pending = 0;
  es.onmessage = (m) => {
    const ev = JSON.parse(m.data);
    if (ev.coll === "documents" && ev.op === "insert") { pending++; }
    if (ev.coll === "documents" && ev.status === "ready") { pending = Math.max(0, pending - 1); }
    $("#busy").hidden = !pending; $("#busy").textContent = pending ? `reading ${pending} file${pending > 1 ? "s" : ""}` : "";
    const ul = $("#live");
    if (ul) {
      ul.querySelector(".empty")?.remove();
      const what = ev.coll === "tasks" ? `<span class="tag ${ev.kind === "conflict" || ev.kind === "contradiction" ? "red" : ev.kind === "filed" ? "ok" : ""}">${esc(ev.kind)}</span> ${esc(ev.title)}`
        : ev.coll === "documents" ? `<span class="tag">${esc(ev.op === "insert" ? "received" : ev.status || "updated")}</span> ${esc(ev.title || ev.id)}` : `<span class="tag">batch</span> ${esc(ev.id)}`;
      if (!(ev.coll === "documents" && !ev.status && ev.op === "update")) ul.insertAdjacentHTML("afterbegin", `<li><span class="mono muted" style="flex:none">${new Date().toLocaleTimeString("de-DE")}</span><span>${what}</span></li>`);
    }
    if (ev.coll === "tasks" && (ev.kind === "conflict" || ev.kind === "contradiction")) { toast("The clerk found something: " + ev.title); counts(); }
    if (ev.coll === "documents" && ev.status === "ready") counts();
  };
}

/* ---------------- boot ---------------- */
async function counts() {
  try {
    const t = await api("/today", { quiet: true });
    const n = t.counts.totals?.[0]?.docs ?? 0; $("#doccount").textContent = n;
    $("#flagcount").textContent = t.needs_you.length || "";
    const next = t.due[0];
    $("#birddot").style.display = t.needs_you.length ? "" : "none";
    bird.status(`<b>${n}</b> files · ${t.needs_you.length ? `<b>${t.needs_you.length}</b> need you · ` : ""}${next ? `due <b>${fmtDate(next.due).slice(0, 6)}</b> ${esc(next.ws?.ref || "")} · ` : ""}${S.target?.cloud ? "Atlas EU" : "<b>0 B</b> sent"}`);
  } catch { /* keep the old status */ }
}
async function boot() {
  $("#org").value = S.org;
  $("#wslabel").textContent = wsWord();
  const [h, u, ws] = await Promise.all([api("/health", { quiet: true }), api("/users", { quiet: true }), api("/workspaces", { quiet: true })]);
  S.health = h; S.users = u.users;
  $("#dbver").textContent = (h.db.version || "").split("-")[0];
  $("#actas").innerHTML = S.users.map((x) => `<option value="${esc(x.id)}">${esc(x.name)}</option>`).join("");
  if (!S.users.some((x) => x.id === S.as)) S.as = localStorage.as = S.users[0]?.id || "";
  $("#actas").value = S.as;
  $("#wscount").textContent = ws.items.length;
  live(); counts(); route();
}
boot().catch((e) => { view.innerHTML = `<div class="err">The server did not answer: ${esc(e.message)}</div>`; });
