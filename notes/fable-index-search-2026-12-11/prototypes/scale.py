"""Synthetic scale test: clone the 37 scratch files to N files in a separate scratch DB, then time what the API does.
No model server is called (query vector = a stored vector + noise)."""
import os, sys, time, sqlite3, random, statistics, json
import numpy as np
N = int(sys.argv[1]) if len(sys.argv) > 1 else 5000
SRC = "/private/tmp/fable-brain/exp/brain/.index/brain.sqlite"
DST = "/private/tmp/fable-brain/scale/brain/.index/brain.sqlite"
for ext in ("", "-wal", "-shm"):
    if os.path.exists(DST + ext): os.remove(DST + ext)
s = sqlite3.connect(SRC); d = sqlite3.connect(DST); s.backup(d); s.close()
d.row_factory = sqlite3.Row
rng = np.random.default_rng(7); random.seed(7)
files = [dict(r) for r in d.execute("SELECT * FROM files")]
cols = list(files[0].keys())
fts = {r["id"]: dict(r) for r in d.execute("SELECT * FROM files_fts")}
facets = {}
for r in d.execute("SELECT * FROM facets"): facets.setdefault(r["id"], []).append(dict(r))
vecs = {}
for r in d.execute("SELECT * FROM vectors"): vecs.setdefault(r["id"], []).append(dict(r))
dls = {}
for r in d.execute("SELECT * FROM deadlines"): dls.setdefault(r["id"], []).append(dict(r))
t0 = time.time(); nv = 0
d.execute("BEGIN")
for i in range(N - len(files)):
    f = dict(random.choice(files)); old = f["id"]; new = f"syn{i:06d}"
    f["id"] = new; f["sha256"] = f"{i:064x}"; f["name"] = f"{i}_{f['name']}"; f["path"] = f"syn/{i}_" + (f["path"] or "x").replace("/", "_")
    d.execute(f"INSERT INTO files ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})", [f[c] for c in cols])
    x = dict(fts[old]); x["id"] = new
    d.execute(f"INSERT INTO files_fts ({','.join(x)}) VALUES ({','.join('?' * len(x))})", list(x.values()))
    for fa in facets.get(old, []):
        # 1 in 4 facet values stays shared (same org / person), the rest become unique to keep facet fan-out realistic
        norm = fa["norm"] if random.random() < 0.25 else f"{fa['norm']}{i}"
        d.execute("INSERT INTO facets VALUES (?,?,?,?)", (new, fa["facet"], fa["value"], norm))
    for dl in dls.get(old, []):
        d.execute("INSERT INTO deadlines VALUES (?,?,?,?,?)", (new, dl["due"], dl["what"], dl["who"], dl["done"]))
    for v in vecs.get(old, []):
        a = np.frombuffer(v["vec"], dtype=np.float32) + rng.normal(0, 0.03, 768).astype(np.float32)
        a /= np.linalg.norm(a)
        d.execute("INSERT INTO vectors VALUES (?,?,?,?,?,?)", (new, v["modality"], v["chunk"], v["start_s"], v["end_s"], a.astype(np.float32).tobytes())); nv += 1
d.commit(); d.execute("PRAGMA wal_checkpoint(TRUNCATE)"); d.close()
print(f"built {N} files, {nv} new vectors in {time.time() - t0:.1f}s; db size {os.path.getsize(DST) / 1e6:.1f} MB")

os.environ["PAPIERKRAM_BRAIN"] = "/private/tmp/fable-brain/scale/brain"
sys.path.insert(0, ".")
from papierkram import store, search as S, embed, understand
t = time.perf_counter(); n = store.VECS.count(); cold = time.perf_counter() - t
mats = {m: store.VECS.get(m)[0].shape for m in ("text", "chunk", "image", "audio") if store.VECS.get(m)}
print(f"vector cache cold rebuild: {cold * 1000:.0f} ms for {n} vectors {mats}; RAM {sum(a * b * 4 for a, b in mats.values()) / 1e6:.1f} MB float32")
ts = []
for _ in range(5):
    store.VECS.mark_dirty(); t = time.perf_counter(); store.VECS.count(); ts.append(time.perf_counter() - t)
print(f"rebuild after every mark_dirty (each ingest stage calls it): median {statistics.median(ts) * 1000:.0f} ms")
base = store.VECS.get("text")[0]
def fake_query(q):
    v = base[hash(q) % len(base)] + rng.normal(0, 0.05, 768).astype(np.float32); return (v / np.linalg.norm(v)).astype(np.float32)
embed.query = fake_query
QS = ["What do I have to pay in the next two weeks?", "Did I pay the Rundfunkbeitrag?", "payslip", "12 O 345/26", "Which contracts can we cancel, and by when?",
      "Beitragsnummer 492 718 305", "What's my tax ID?", "Miete", "health insurer", "Ramipril", "invoice from Meyer", "letters from November"]
lat = []; parts = {}
for q in QS * 3:
    t = time.perf_counter(); r = S.search(q); lat.append((time.perf_counter() - t) * 1000)
lat.sort(); print(f"search(): median {statistics.median(lat):.0f} ms, p95 {lat[int(len(lat) * .95) - 1]:.0f} ms, max {lat[-1]:.0f} ms over {len(lat)} calls")
for q in QS[:6]:
    t = time.perf_counter(); r = S.search(q); print(f"   {(time.perf_counter() - t) * 1000:6.0f} ms  mode={r.get('mode'):6s} results={len(r.get('results', []))}  {q}")
# pieces
t = time.perf_counter(); rows = store.q("SELECT id, bm25(files_fts) s FROM files_fts WHERE files_fts MATCH ? ORDER BY s LIMIT 50", ('"rechnung" OR "invoice" OR "pay"',)); print(f"FTS top-50: {(time.perf_counter() - t) * 1000:.1f} ms")
qv = fake_query("x"); t = time.perf_counter()
for m in mats: _ = store.VECS.get(m)[0] @ qv
print(f"4 matrix products: {(time.perf_counter() - t) * 1000:.2f} ms")
t = time.perf_counter(); rows = store.q("SELECT * FROM files"); print(f"SELECT * FROM files (what /browse and /items load): {(time.perf_counter() - t) * 1000:.0f} ms, {sum(len(r['full_text'] or '') for r in rows) / 1e6:.1f} MB of text")
t = time.perf_counter(); x = understand._related(files[0]["id"]); print(f"_related(): {(time.perf_counter() - t) * 1000:.1f} ms -> {len(x)} rows")
t = time.perf_counter(); c = store.q1("SELECT count(*) c FROM files_fts WHERE files_fts MATCH ?", ('"rechnung"',)); print(f"one _df-style count: {(time.perf_counter() - t) * 1000:.1f} ms")
