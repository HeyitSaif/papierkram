// Push-to-talk for the bird: the renderer sends 16 kHz Int16 frames over IPC, this keeps the WebSocket to the brain's
// /voice/live (API_GUIDE §5: ready -> partial/final -> done | error) and passes its messages back. In the main process,
// so the renderer's strict CSP stays as it is and --api=<ngrok url> works too (https -> wss).
let ws = null;

function start(api, lang, send, mock) {
  stop();
  if (mock) return mockRun(send);
  const url = `${api.replace(/^http/, "ws")}/voice/live?lang=${lang === "de" ? "de" : "en"}`;
  ws = new WebSocket(url);
  ws.binaryType = "arraybuffer";
  const mine = ws;
  ws.onmessage = (ev) => { try { send("voice:msg", JSON.parse(String(ev.data))); } catch {} };
  ws.onerror = () => mine === ws && send("voice:msg", { type: "error", message: "The voice service isn't reachable. Is ./scripts/up.sh running?" });
  ws.onclose = () => { if (mine === ws) ws = null; };
  return true;
}

function pcm(buf) { if (ws && ws.readyState === 1) ws.send(Buffer.from(buf)); }
function end() { if (ws && ws.readyState === 1) ws.send(JSON.stringify({ type: "end" })); }
function stop() { if (ws) { try { ws.close(); } catch {} ws = null; } }

async function mockRun(send) {
  const words = "What do I have to do before Christmas?".split(" ");
  send("voice:msg", { type: "ready" });
  for (let i = 1; i <= words.length; i++) {
    await new Promise((r) => setTimeout(r, 180));
    send("voice:msg", { type: "partial", line: 0, text: words.slice(0, i).join(" ") });
  }
  send("voice:msg", { type: "done", text: words.join(" ") });
  return true;
}

module.exports = { start, pcm, end, stop };
