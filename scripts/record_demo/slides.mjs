// In-page overlay for the recording: caption bar, spotlight ring and the four slides (hook, title, local, close).
// Injected with addInitScript, so it is part of every frame; the app itself is not changed.

export const CAPTION_H = 92; // CSS px reserved at the bottom of the viewport for the caption bar

export const OVERLAY_CSS = `
.dk-root { height: calc(100vh - ${CAPTION_H}px) !important; bottom: auto !important; }
#rec-cap { position: fixed; left: 0; right: 0; bottom: 0; height: ${CAPTION_H}px; z-index: 2147483000;
  background: #16150f; color: #fbf8f1; display: flex; align-items: center; justify-content: center; padding: 0 72px;
  font: 600 27px/1.25 var(--font-sans, -apple-system, system-ui, sans-serif); letter-spacing: -0.005em; text-align: center; }
#rec-cap span { transition: opacity .25s ease; }
#rec-cap .tag { position: absolute; left: 26px; top: 50%; transform: translateY(-50%); font: 600 15px/1 var(--font-mono, ui-monospace, monospace);
  letter-spacing: .08em; text-transform: uppercase; color: #16150f; background: #f2c14e; padding: 8px 12px; border-radius: 8px; }
#rec-cap .tag:empty { display: none; }
.rec-spot { outline: 4px solid #ff7a1a !important; outline-offset: 5px !important; border-radius: 12px;
  box-shadow: 0 0 0 10px rgba(255,122,26,.18), 0 18px 48px rgba(255,122,26,.22) !important; transition: outline-color .3s, box-shadow .3s; }
#rec-slide { position: fixed; left: 0; top: 0; right: 0; bottom: ${CAPTION_H}px; z-index: 2147482000; background: #f6f1e6;
  color: #1b1a17; opacity: 0; pointer-events: none; transition: opacity .45s ease; display: flex; align-items: center; justify-content: center;
  font-family: var(--font-sans, -apple-system, system-ui, sans-serif); }
#rec-slide.on { opacity: 1; }
#rec-slide .s { display: none; width: 100%; height: 100%; padding: 64px 96px; box-sizing: border-box; }
#rec-slide .s.on { display: flex; }
#rec-slide h1 { font-family: var(--font-serif, Georgia, serif); font-weight: 600; font-size: 76px; line-height: 1.02; margin: 0; letter-spacing: -0.02em; }
#rec-slide h2 { font-family: var(--font-serif, Georgia, serif); font-weight: 600; font-size: 44px; line-height: 1.1; margin: 0; }
#rec-slide p { margin: 0; }
#rec-slide .kick { font: 600 17px/1 var(--font-mono, ui-monospace, monospace); text-transform: uppercase; letter-spacing: .14em; color: #8a5a1e; }
#rec-slide .muted { color: #5c574c; }
#rec-slide .pile { position: relative; flex: 1; height: 100%; }
#rec-slide .pile img { position: absolute; width: 200px; height: 260px; object-fit: cover; background: #fff; border: 1px solid #d9d1bf;
  border-radius: 6px; box-shadow: 0 10px 30px rgba(40,30,10,.18); }
#rec-slide .pile .memo { position: absolute; width: 200px; height: 120px; background: #1b1a17; color: #f6f1e6; border-radius: 10px;
  display: flex; align-items: center; justify-content: center; font: 600 18px/1.2 var(--font-mono, monospace); box-shadow: 0 10px 30px rgba(40,30,10,.25); }
#rec-slide .cols { display: grid; grid-template-columns: 1fr 1fr; gap: 28px; margin-top: 40px; }
#rec-slide .box { background: #fffdf8; border: 1.5px solid #d9d1bf; border-radius: 16px; padding: 22px 26px; }
#rec-slide .box b { display: block; font-size: 25px; margin-bottom: 8px; }
#rec-slide .box span { font-size: 21px; line-height: 1.35; color: #3f3b33; }
#rec-slide .arch { display: grid; grid-template-columns: 1fr 1.05fr 1.25fr; gap: 22px; margin-top: 30px; align-items: stretch; }
#rec-slide .arch .col { display: flex; flex-direction: column; gap: 14px; }
#rec-slide .node { background: #fffdf8; border: 1.5px solid #cfc6b2; border-radius: 14px; padding: 14px 18px; }
#rec-slide .node .port { font: 600 15px/1 var(--font-mono, monospace); color: #8a5a1e; }
#rec-slide .node b { display: block; font-size: 22px; margin: 6px 0 4px; }
#rec-slide .node span { font-size: 17.5px; line-height: 1.35; color: #4a463d; }
#rec-slide .node.model { border-color: #1b1a17; }
#rec-slide .bar { margin-top: 26px; padding: 16px 22px; border-radius: 14px; background: #1b1a17; color: #f6f1e6; font-size: 21px; line-height: 1.35; }
#rec-slide .lives { display: grid; grid-template-columns: repeat(3, 1fr); gap: 22px; margin-top: 44px; }
`;

export const SLIDES_HTML = `
<div class="s" data-s="hook" style="gap:56px;align-items:center">
  <div style="width:640px;flex-shrink:0">
    <p class="kick">Tom Mathew · software engineer from Bengaluru · Berlin since 1 Sept</p>
    <h1 style="margin-top:22px">16 German letters.<br>3 months.</h1>
    <p style="font-size:30px;line-height:1.35;margin-top:26px" class="muted">Tax ID, salary, health insurance number, IBAN: all inside.
    Exactly the files you would never upload to a cloud AI.</p>
    <p style="font-size:17px;margin-top:30px" class="muted">Invented test data. Every person, firm and number is made up.</p>
  </div>
  <div class="pile" id="rec-pile"></div>
</div>
<div class="s" data-s="title" style="flex-direction:column;justify-content:center">
  <p class="kick">Local Hack · Copernicus Berlin × AMD · 11 Dec 2026</p>
  <h1 style="font-size:112px;margin-top:20px">Papierkram</h1>
  <p style="font-size:34px;margin-top:16px">A private paperwork agent. Runs on this laptop. Never uploads.</p>
  <div class="cols">
    <div class="box"><b>Proactive</b><span>A letter arrives: it reads it, links it to your other files, and prepares the work (payment, checklist, reply letter) before you ask.</span></div>
    <div class="box"><b>Reactive</b><span>You ask, in English or German: it answers from your own files, with the source for each fact.</span></div>
  </div>
</div>
<div class="s" data-s="local" style="flex-direction:column;justify-content:center">
  <p class="kick">How it runs locally</p>
  <h2 style="margin-top:12px">Four small open models. One laptop. Zero uploads.</h2>
  <div class="arch">
    <div class="col">
      <div class="node"><span class="port">:3000 · Next.js</span><b>Dashboard + chat agent</b><span>Tools: search, read files, due list, linked files, case memory, prepared cards. Fills PDF forms too.</span></div>
      <div class="node"><span class="port">:8765 · FastAPI</span><b>The brain</b><span>SQLite FTS5 + vectors, hybrid search. Proactive cards: code reads dates and amounts, checks the IBAN, links the files.</span></div>
    </div>
    <div class="col">
      <div class="node model"><span class="port">:8080</span><b>Qwen3.5-4B</b><span>chat, tool calls, vision</span></div>
      <div class="node model"><span class="port">:8081</span><b>Qwen3.5-2B</b><span>extracts the facts as strict JSON</span></div>
    </div>
    <div class="col">
      <div class="node model"><span class="port">:8090</span><b>EmbeddingGemma</b><span>text, image and audio in one search space</span></div>
      <div class="node model"><span class="port">:8091</span><b>Moonshine</b><span>speech to text, German and English</span></div>
    </div>
  </div>
  <div class="bar">All on 127.0.0.1 · OpenAI-compatible endpoints · no API keys · one MacBook M4 Pro.<br>
  The model only reads and writes; code decides dates and amounts. Built to move to AMD Lemonade Server on Ryzen AI (NPU + iGPU).</div>
</div>
<div class="s" data-s="slogan" style="flex-direction:column;justify-content:center;align-items:center;text-align:center;background:#fbf9f3">
  <div style="border:5px solid #c8321e;color:#c8321e;border-radius:14px;padding:10px 26px;transform:rotate(-6deg);font:700 30px/1 var(--font-mono, monospace);letter-spacing:.16em;margin-bottom:46px">ERLEDIGT · DONE</div>
  <h1 style="font-size:92px">Ready before you ask.</h1>
  <h1 style="font-size:92px;margin-top:10px">Never uploaded.</h1>
  <p style="font-size:30px;margin-top:30px" class="muted">Papierkram · on your own laptop</p>
</div>
<div class="s" data-s="close" style="flex-direction:column;justify-content:center">
  <h1 style="font-size:104px">Papierkram</h1>
  <p style="font-size:40px;margin-top:18px">Your paperwork, understood. Simply yours.</p>
  <p style="font-size:24px;margin-top:14px" class="muted">Prepares the work before you ask · answers when you do · never uploads.</p>
  <div class="lives" style="margin-top:36px">
    <div class="box"><b>Household</b><span>4 payment cards; a duplicate scan of a bill caught on upload.</span></div>
    <div class="box"><b>GP practice</b><span>Discharge letter, lab report, dictation; letter to the insurer prepared.</span></div>
    <div class="box"><b>Law firm</b><span>Court order, opposing counsel, client call: one case file, never in a cloud.</span></div>
  </div>
  <p style="font-size:19px;margin-top:36px" class="muted">Same engine, one test brain per story. Runs offline on one MacBook.</p>
</div>
`;

// Runs in the page (addInitScript): builds the overlay once the body exists and exposes window.__rec.
export function overlayInit({ css, html }) {
  const boot = () => {
    if (document.getElementById("rec-cap")) return;
    const st = document.createElement("style"); st.textContent = css; document.head.appendChild(st);
    const cap = document.createElement("div"); cap.id = "rec-cap"; cap.innerHTML = "<span></span>"; document.body.appendChild(cap);
    const sl = document.createElement("div"); sl.id = "rec-slide"; sl.innerHTML = html; document.body.appendChild(sl);
    const tagEl = document.createElement("b"); tagEl.className = "tag"; cap.appendChild(tagEl);
    const find = (spec) => {
      const list = Array.isArray(spec) ? spec : [spec];
      for (const one of list) {
        const [q, txt] = typeof one === "string" ? [one, null] : [one.sel, one.text];
        for (const part of q.split(",")) {
          const els = [...document.querySelectorAll(part.trim())];
          const el = txt ? els.find((e) => e.innerText.toLowerCase().includes(txt.toLowerCase())) : els[0];
          if (el) return el;
        }
      }
      return null;
    };
    window.__rec = {
      caption(t) { const s = cap.querySelector("span"); s.style.opacity = 0; setTimeout(() => { s.textContent = t || ""; s.style.opacity = 1; }, 180); },
      tag(t) { tagEl.textContent = t || ""; },
      slide(name) {
        sl.classList.toggle("on", !!name);
        sl.querySelectorAll(".s").forEach((e) => e.classList.toggle("on", e.dataset.s === name));
      },
      spot(sel, instant) {
        document.querySelectorAll(".rec-spot").forEach((e) => e.classList.remove("rec-spot"));
        if (!sel) return false;
        const el = find(sel);
        if (!el) return false;
        el.scrollIntoView({ block: "center", behavior: instant ? "instant" : "smooth" });
        el.classList.add("rec-spot");
        return true;
      },
      // union box (CSS px, viewport) of the given elements, for the editor's zoom
      rect(specs) {
        const rs = specs.map(find).filter(Boolean).map((e) => e.getBoundingClientRect());
        if (!rs.length) return null;
        const x0 = Math.min(...rs.map((r) => r.left)), y0 = Math.min(...rs.map((r) => r.top));
        const x1 = Math.max(...rs.map((r) => r.right)), y1 = Math.max(...rs.map((r) => r.bottom));
        return { x: x0, y: y0, w: x1 - x0, h: y1 - y0 };
      },
      async pile() {
        const box = document.getElementById("rec-pile"); if (!box || box.dataset.done) return 0;
        const r = await fetch("/api/brain/items?limit=60").then((x) => x.json()).catch(() => ({ items: [] }));
        const items = (r.items || []).slice().sort((a, b) => String(a.doc_date).localeCompare(String(b.doc_date)));
        let i = 0;
        for (const it of items) {
          const x = 30 + (i % 5) * 150 + (i % 2) * 20, y = 20 + Math.floor(i / 5) * 190 + (i % 3) * 14, rot = ((i * 37) % 15) - 7;
          let el;
          if (it.kind === "audio") { el = document.createElement("div"); el.className = "memo"; el.textContent = "▶ voice memo"; }
          else { el = document.createElement("img"); el.src = "/api/brain/items/" + it.id + "/thumb"; }
          el.style.left = x + "px"; el.style.top = y + "px"; el.style.transform = "rotate(" + rot + "deg)";
          box.appendChild(el); i++;
        }
        box.dataset.done = "1";
        await Promise.all([...box.querySelectorAll("img")].map((im) => im.complete ? 0 : new Promise((ok) => { im.onload = im.onerror = ok; })));
        return i;
      },
    };
  };
  if (document.body) boot(); else document.addEventListener("DOMContentLoaded", boot);
}
