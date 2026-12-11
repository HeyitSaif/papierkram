// Node (node:http + built-in node:sqlite) / Bun (same code, bun:sqlite). Plain Float32Array loop, no native addons.
import http from "node:http";
import fs from "node:fs";
const isBun = typeof Bun !== "undefined";
const DIM = 768, port = Number(process.argv[2]), novec = process.argv.includes("--novec");
const buf = novec ? new ArrayBuffer(0) : fs.readFileSync("vectors.f32").buffer;
const M = new Float32Array(buf), N = M.length / DIM;
const Q = new Float32Array(fs.readFileSync("query.f32").buffer.slice(0, DIM * 4));
let stmt;
if (isBun) { const { Database } = await import("bun:sqlite"); stmt = new Database("brain.sqlite", { readonly: true }).query("SELECT id, bm25(files_fts) b FROM files_fts WHERE files_fts MATCH ? ORDER BY 2 LIMIT 20"); }
else { const { DatabaseSync } = await import("node:sqlite"); stmt = new DatabaseSync("brain.sqlite", { readOnly: true }).prepare("SELECT id, bm25(files_fts) b FROM files_fts WHERE files_fts MATCH ? ORDER BY 2 LIMIT 20"); }
function dense() {
  const best = []; // [score, idx] sorted desc, length <= 10
  for (let i = 0; i < N; i++) {
    let s = 0, o = i * DIM;
    for (let d = 0; d < DIM; d++) s += M[o + d] * Q[d];
    if (best.length < 10 || s > best[best.length - 1][0]) {
      best.push([s, i]); best.sort((a, b) => b[0] - a[0]); if (best.length > 10) best.pop();
    }
  }
  return best.map(([s, i]) => [i, s]);
}
http.createServer((req, res) => {
  const u = new URL(req.url, "http://x");
  let body;
  if (u.pathname === "/health") body = { ok: true };
  else { const q = u.searchParams.get("q") ?? "menu"; body = { fts: stmt.all(q).map((r) => [r.id, r.b]), dense: N ? dense() : [] }; }
  const s = JSON.stringify(body);
  res.writeHead(200, { "content-type": "application/json", "content-length": Buffer.byteLength(s) }); res.end(s);
}).listen(port, "127.0.0.1");
