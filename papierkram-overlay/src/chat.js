const cardsFrom = (o) => {
  if (!o || typeof o !== "object") return [];
  if (Array.isArray(o.results)) return o.results;
  if (Array.isArray(o.files)) return o.files.map((f) => f.card || f).filter(Boolean);
  if (o.context && o.context.card) return [o.context.card];
  if (Array.isArray(o.events)) return o.events.map((e) => ({ ...e.item, due: e.date, due_label: e.label }));
  if (Array.isArray(o.items)) return o.items;
  return [];
};

let seq = 0;
const id = () => `m${Date.now().toString(36)}${(seq++).toString(36)}`;

async function stream(webUrl, history, send, screen, spoken) {
  const messages = history.map((m) => ({ id: id(), role: m.role, parts: [{ type: "text", text: m.text }] }));
  const r = await fetch(`${webUrl}/api/chat`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    // voice: true asks the agent for 1-2 plain spoken sentences (API_GUIDE §5); the bird reads them aloud
    body: JSON.stringify({ messages, open: null, client: "bubble", ...(spoken ? { voice: true } : {}), ...(screen ? { screen: { screen_id: screen } } : {}) }),
  });
  if (!r.ok || !r.body) throw new Error(`chat ${r.status}`);
  const reader = r.body.getReader();
  const dec = new TextDecoder();
  let buf = "";
  let text = "";
  const names = {};
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buf += dec.decode(value, { stream: true });
    let i;
    while ((i = buf.indexOf("\n")) >= 0) {
      const line = buf.slice(0, i).trim();
      buf = buf.slice(i + 1);
      if (!line.startsWith("data:")) continue;
      const data = line.slice(5).trim();
      if (data === "[DONE]") continue;
      let ev;
      try { ev = JSON.parse(data); } catch { continue; }
      if (ev.type === "text-delta") {
        text += ev.delta ?? ev.textDelta ?? "";
        send("chat:delta", { text });
      } else if (ev.type === "tool-input-available" || ev.type === "tool-input-start") {
        if (ev.toolName) names[ev.toolCallId] = ev.toolName;
        send("chat:tool", { name: names[ev.toolCallId] || ev.toolName, state: "running" });
      } else if (ev.type === "tool-output-available") {
        send("chat:tool", { name: names[ev.toolCallId] || ev.toolName || "", state: "done", cards: cardsFrom(ev.output).slice(0, 6) });
      } else if (ev.type === "error") {
        send("chat:error", ev.errorText || "chat error");
      }
    }
  }
  send("chat:done", { text });
  return text;
}

async function mockStream(q, send, screen) {
  const mock = require("./mock");
  send("chat:tool", { name: screen ? "read_files" : "search_files", state: "running" });
  const s = await mock.get(`/search?q=${encodeURIComponent(screen && /what is this|was ist das|what do i have to do/i.test(q) ? "finanzamt" : q)}`);
  const cards = s.results.length ? s.results : [];
  send("chat:tool", { name: screen ? "read_files" : "search_files", state: "done", cards });
  const answer = screen && cards.length
    ? "This is the Finanzamt reminder for your 2025 income tax return. File it via ELSTER by 15 January 2027, or ask for an extension until end of February (Frau Schneider, voice memo of 8 Dec)."
    : cards.length
    ? cards.length === 1 && cards[0].hit
      ? `Frau Schneider said you can ask for an extension until the end of February, in writing via ELSTER. Otherwise the deadline stays 15 January 2027.`
      : `Found ${cards.length} files: ${cards.map((c) => c.title.split(":")[0]).join(", ")}.`
    : `Nothing in your brain matches "${q}". Try "Finanzamt" or "menus".`;
  let text = "";
  for (const w of answer.split(/(\s+)/)) {
    text += w;
    send("chat:delta", { text });
    await new Promise((r) => setTimeout(r, 18));
  }
  send("chat:done", { text });
}

module.exports = { stream, mockStream };
