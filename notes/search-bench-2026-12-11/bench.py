"""Search library bench for Papierkram, 11 Dec 2026. Read-only on the live brain.

Part 1, quality: 30 labelled queries (ids, cross-language, German compounds, typos, meaning) against the real
brain, for our /search and for candidate libraries. Part 2, speed: a synthetic 20k-document corpus.

Run (needs the API :8765 and embeddings :8090 up):
  <benchvenv>/bin/python -I notes/search-bench-2026-12-11/bench.py
"""
from __future__ import annotations

import json
import random
import re
import sqlite3
import statistics
import sys
import tempfile
import time
from pathlib import Path

import httpx
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DB = ROOT / "data/brain/.index/brain.sqlite"
API, EMB = "http://127.0.0.1:8765", "http://127.0.0.1:8090"
COLS = ["title", "refs", "entities", "keywords", "questions", "summary", "items", "full_text"]
W = "8.0, 10.0, 5.0, 4.0, 3.0, 3.0, 2.0, 1.0"  # our BM25 column weights (search.py BM25_W without id)
STOP = set("""a an the and or of to in on for with from at by is are was were be it this that what which who when where how do did
can my me i we our you your show find bring give get all any about there here der die das den dem des ein eine und oder zu im in am
an auf aus bei mit von vom zum zur für ist sind war hat ich mich mir mein meine wir du er sie es was wer wie wo wann bitte""".split())

TAX = ["f_dcpsg", "f_puksp"]
MENUS = ["f_gf4bf", "f_sqmr6", "f_zexng"]
QUERIES = [  # (query, relevant ids, type)
    ("27/123/45678", TAX, "id"),
    ("RE-2026-11-0042", ["f_8ud5e"], "id"),
    ("LEA-2026-77341", ["f_3mhnp"], "id"),
    ("4711-0815-22", ["f_m4e2z"], "id"),
    ("electricity bill", ["f_8ud5e"], "cross-language"),
    ("food menus", MENUS, "cross-language"),
    ("tax office reminder", TAX, "cross-language"),
    ("immigration office appointment", ["f_3mhnp"], "cross-language"),
    ("operating costs statement", ["f_m4e2z"], "cross-language"),
    ("phone call with the tax office", ["f_a32wm"], "cross-language"),
    ("Stromrechnung", ["f_8ud5e"], "compound"),
    ("Nebenkosten", ["f_m4e2z"], "compound"),
    ("Zuschlag", TAX, "compound"),
    ("Steuererklärung", TAX + ["f_a32wm"], "compound"),
    ("Verlängerung", ["f_3mhnp", "f_a32wm"], "compound"),
    ("Heizung", ["f_fcc23", "f_m4e2z", "f_26cy9"], "compound"),
    ("Fahrrad", ["f_fcc23"], "compound"),
    ("Finanzamd Erinerung", TAX, "typo"),
    ("Trattoria Lnua", ["f_gf4bf"], "typo"),
    ("Stromwek Rechnug", ["f_8ud5e"], "typo"),
    ("Hausverwaltnug", ["f_fcc23", "f_m4e2z"], "typo"),
    ("Blaue Krate", ["f_3mhnp"], "typo"),
    ("where can I eat vegan food", MENUS + ["f_26cy9"], "meaning"),
    ("what did the tax office say on the phone", ["f_a32wm"], "meaning"),
    ("train tickets to Hamburg", ["f_26cy9"], "meaning"),
    ("broken heating at night", ["f_26cy9", "f_fcc23"], "meaning"),
    ("renew my residence permit", ["f_3mhnp"], "meaning"),
    ("Italian restaurant", ["f_gf4bf"], "meaning"),
    ("Vietnamese noodle soup", ["f_sqmr6"], "meaning"),
    ("pizza", ["f_gf4bf"], "meaning"),
]


def words(q: str) -> list[str]:
    return [w for w in re.findall(r"\w+", q.lower()) if w not in STOP and len(w) > 1]


def rrf(*lists: list[str], k: int = 60) -> list[str]:
    s: dict[str, float] = {}
    for lst in lists:
        for r, i in enumerate(lst):
            s[i] = s.get(i, 0) + 1 / (k + r + 1)
    return sorted(s, key=lambda i: -s[i])


def embed_queries(qs: list[str]) -> dict[str, np.ndarray]:
    r = httpx.post(f"{EMB}/v1/embeddings", json={"input": [f"task: search result | query: {q}" for q in qs]}, timeout=60)
    out = {}
    for q, d in zip(qs, r.json()["data"]):
        v = np.asarray(d["embedding"], dtype=np.float32)
        out[q] = v / np.linalg.norm(v)
    return out


# ---------------------------------------------------------------- load the live brain (read-only)
con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
DOCS = {r[0]: dict(zip(COLS, r[1:])) for r in con.execute(f"SELECT id, {', '.join(COLS)} FROM files_fts")}
IDS = sorted(DOCS)
FLAT = {i: " ".join(d[c] or "" for c in COLS) for i, d in DOCS.items()}
VECS: dict[str, list[np.ndarray]] = {}
DOCVEC: dict[str, np.ndarray] = {}
for i, mod, blob in con.execute("SELECT id, modality, vec FROM vectors"):
    v = np.frombuffer(blob, dtype=np.float32)
    v = v / np.linalg.norm(v)
    VECS.setdefault(i, []).append(v)
    if mod == "text":
        DOCVEC[i] = v
QV = embed_queries([q for q, _, _ in QUERIES])


# ---------------------------------------------------------------- candidates
def build_fts(tokenize: str) -> sqlite3.Connection:
    c = sqlite3.connect(":memory:")
    c.execute(f"CREATE VIRTUAL TABLE t USING fts5(id UNINDEXED, {', '.join(COLS)}, tokenize=\"{tokenize}\")")
    c.executemany(f"INSERT INTO t VALUES ({','.join('?' * (len(COLS) + 1))})",
                  [(i, *[d[c] or "" for c in COLS]) for i, d in DOCS.items()])
    return c


FTS_U = build_fts("unicode61 remove_diacritics 2")
FTS_T = build_fts("trigram remove_diacritics 1")


def fts(c: sqlite3.Connection, q: str, trigram: bool = False) -> list[str]:
    toks = [w for w in words(q) if len(w) >= (3 if trigram else 2)]
    if not toks:
        return []
    m = " OR ".join(f'"{w}"' + ("" if trigram else "*") for w in toks)
    try:
        return [r[0] for r in c.execute(f"SELECT id FROM t WHERE t MATCH ? ORDER BY bm25(t, 0.0, {W}) LIMIT 10", (m,))]
    except sqlite3.OperationalError:
        return []


import bm25s  # noqa: E402
import Stemmer  # noqa: E402

STEM = Stemmer.Stemmer("german")
BM = bm25s.BM25()
BM.index(bm25s.tokenize([FLAT[i] for i in IDS], stopwords=list(STOP), stemmer=STEM, show_progress=False), show_progress=False)


def bm25s_search(q: str) -> list[str]:
    qt = bm25s.tokenize([q], stopwords=list(STOP), stemmer=STEM, show_progress=False)
    if not qt.vocab:
        return []
    res, sc = BM.retrieve(qt, k=len(IDS), show_progress=False)
    return [IDS[j] for j, s in zip(res[0], sc[0]) if s > 0][:10]


def dense(q: str) -> list[str]:
    qv = QV[q]
    s = {i: max(float(v @ qv) for v in vs) for i, vs in VECS.items()}
    return sorted(s, key=lambda i: -s[i])[:10]


from rapidfuzz import process as rf_process  # noqa: E402
from rapidfuzz.distance import Levenshtein  # noqa: E402

VOCAB = sorted({w for t in FLAT.values() for w in re.findall(r"\w+", t.lower()) if len(w) > 3})
VSET = set(VOCAB)


def fix_typos(q: str) -> str:
    out = []
    for w in re.findall(r"\S+", q):
        lw = w.lower()
        if len(lw) > 4 and lw.isalpha() and lw not in VSET and lw not in STOP:
            m = rf_process.extractOne(lw, VOCAB, scorer=Levenshtein.normalized_similarity, score_cutoff=0.75)
            if m:
                out.append(m[0])
                continue
        out.append(w)
    return " ".join(out)


def ours(q: str) -> list[str]:
    r = httpx.get(f"{API}/search", params={"q": q, "limit": 10}, timeout=30).json()
    return [x["id"] for x in r.get("results", [])]


import lancedb  # noqa: E402
from lancedb.rerankers import RRFReranker  # noqa: E402

LDIR = tempfile.mkdtemp(prefix="lance-")
LDB = lancedb.connect(LDIR)
LT = LDB.create_table("docs", data=[{"id": i, "text": FLAT[i], "vector": DOCVEC.get(i, np.zeros(768, np.float32)).tolist()} for i in IDS])
LT.create_fts_index("text", replace=True)


def lance_hybrid(q: str) -> list[str]:
    try:
        rows = LT.search(query_type="hybrid").vector(QV[q].tolist()).text(q).rerank(RRFReranker()).limit(10).to_list()
    except Exception:
        return []
    return [r["id"] for r in rows]


def lance_fts(q: str) -> list[str]:
    try:
        return [r["id"] for r in LT.search(q, query_type="fts").limit(10).to_list()]
    except Exception:
        return []


CANDS = {
    "ours (API /search)": ours,
    "ours + typo fix (rapidfuzz)": lambda q: ours(fix_typos(q)),
    "FTS5 unicode61 (BM25 only)": lambda q: fts(FTS_U, q),
    "FTS5 trigram (BM25 only)": lambda q: fts(FTS_T, q, True),
    "bm25s + German stemmer": bm25s_search,
    "LanceDB FTS only": lance_fts,
    "dense only (EmbeddingGemma)": dense,
    "FTS5 unicode61 + dense (RRF)": lambda q: rrf(fts(FTS_U, q), dense(q)),
    "FTS5 trigram + dense (RRF)": lambda q: rrf(fts(FTS_T, q, True), dense(q)),
    "bm25s + dense (RRF)": lambda q: rrf(bm25s_search(q), dense(q)),
    "LanceDB hybrid (RRF)": lance_hybrid,
    "trigram + unicode61 + dense (RRF)": lambda q: rrf(fts(FTS_T, q, True), fts(FTS_U, q), dense(q)),
}


def score(ranked: list[str], rel: list[str]) -> tuple[int, int, float]:
    top1 = int(bool(ranked) and ranked[0] in rel)
    r3 = int(any(i in rel for i in ranked[:3]))
    rr = next((1 / (k + 1) for k, i in enumerate(ranked[:10]) if i in rel), 0.0)
    return top1, r3, rr


def part1() -> dict:
    out = {}
    types = sorted({t for _, _, t in QUERIES})
    for name, fn in CANDS.items():
        rows, lat = [], []
        for q, rel, t in QUERIES:
            t0 = time.perf_counter()
            ranked = fn(q)
            lat.append((time.perf_counter() - t0) * 1000)
            rows.append((t, *score(ranked, rel), ranked[:3]))
        res = {"hit@1": sum(r[1] for r in rows), "found@3": sum(r[2] for r in rows),
               "MRR": round(sum(r[3] for r in rows) / len(rows), 3), "ms_median": round(statistics.median(lat), 2),
               "by_type_found@3": {t: f"{sum(r[2] for r in rows if r[0] == t)}/{sum(1 for r in rows if r[0] == t)}" for t in types},
               "misses": [q for (q, _, _), r in zip(QUERIES, rows) if not r[2]]}
        out[name] = res
        print(f"{name:36s} hit@1 {res['hit@1']:2d}/30  found@3 {res['found@3']:2d}/30  MRR {res['MRR']:.3f}  "
              f"{res['ms_median']:7.2f} ms  {res['by_type_found@3']}", flush=True)
    return out


# ---------------------------------------------------------------- part 2: speed on a synthetic corpus
def part2(n: int = 20000) -> dict:
    rnd = random.Random(7)
    vocab = list({w for t in FLAT.values() for w in re.findall(r"\w+", t) if len(w) > 2}) + \
        [f"wort{i}" for i in range(20000)]  # long tail so postings look like a real archive
    docs = [" ".join(rnd.choices(vocab, k=rnd.randint(80, 400))) for _ in range(n)]
    qs = [" ".join(rnd.sample(vocab[:800], 2)) for _ in range(50)]
    out: dict = {"docs": n}

    def timed(label: str, build, query) -> None:
        t0 = time.perf_counter()
        obj = build()
        b = time.perf_counter() - t0
        lat = []
        for q in qs:
            t1 = time.perf_counter()
            query(obj, q)
            lat.append((time.perf_counter() - t1) * 1000)
        out[label] = {"build_s": round(b, 2), "query_ms_median": round(statistics.median(lat), 2),
                      "query_ms_p95": round(sorted(lat)[int(len(lat) * 0.95) - 1], 2)}
        print(f"  {label:34s} build {b:6.2f} s   query median {statistics.median(lat):7.2f} ms", flush=True)

    def b_fts(tok):
        def b():
            c = sqlite3.connect(":memory:")
            c.execute(f"CREATE VIRTUAL TABLE t USING fts5(body, tokenize=\"{tok}\")")
            c.executemany("INSERT INTO t VALUES (?)", [(d,) for d in docs])
            return c
        return b

    def q_fts(c, q):
        m = " OR ".join(f'"{w}"' for w in q.split())
        return c.execute("SELECT rowid FROM t WHERE t MATCH ? ORDER BY bm25(t) LIMIT 10", (m,)).fetchall()

    timed("FTS5 unicode61", b_fts("unicode61 remove_diacritics 2"), q_fts)
    timed("FTS5 trigram", b_fts("trigram remove_diacritics 1"), q_fts)

    def b_bm25s():
        m = bm25s.BM25()
        m.index(bm25s.tokenize(docs, stemmer=STEM, show_progress=False), show_progress=False)
        return m

    timed("bm25s + stemmer", b_bm25s, lambda m, q: m.retrieve(bm25s.tokenize([q], stemmer=STEM, show_progress=False), k=10,
                                                                show_progress=False))

    rng = np.random.default_rng(7)
    vecs = rng.standard_normal((n, 768), dtype=np.float32)
    vecs /= np.linalg.norm(vecs, axis=1, keepdims=True)
    qvs = rng.standard_normal((len(qs), 768), dtype=np.float32)
    qmap = dict(zip(qs, qvs / np.linalg.norm(qvs, axis=1, keepdims=True)))

    def b_lance():
        d = lancedb.connect(tempfile.mkdtemp(prefix="lance2-"))
        t = d.create_table("d", data=[{"id": i, "text": docs[i], "vector": vecs[i].tolist()} for i in range(n)])
        t.create_fts_index("text", replace=True)
        return t

    timed("LanceDB FTS", b_lance, lambda t, q: t.search(q, query_type="fts").limit(10).to_list())
    timed("numpy cosine (768-d, flat)", lambda: vecs, lambda v, q: np.argpartition(-(v @ qmap[q]), 10)[:10])

    import sqlite_vec

    def b_vec():
        c = sqlite3.connect(":memory:")
        c.enable_load_extension(True)
        sqlite_vec.load(c)
        c.execute("CREATE VIRTUAL TABLE v USING vec0(embedding float[768] distance_metric=cosine)")
        c.executemany("INSERT INTO v(rowid, embedding) VALUES (?, ?)", [(i, vecs[i].tobytes()) for i in range(n)])
        return c

    timed("sqlite-vec vec0 (flat)", b_vec, lambda c, q: c.execute(
        "SELECT rowid FROM v WHERE embedding MATCH ? AND k = 10", (qmap[q].tobytes(),)).fetchall())
    timed("LanceDB vector (flat)", b_lance, lambda t, q: t.search(qmap[q].tolist()).limit(10).to_list())
    return out


if __name__ == "__main__":
    print(f"brain: {len(DOCS)} files, {sum(len(v) for v in VECS.values())} vectors; {len(QUERIES)} queries\n")
    r1 = part1()
    print("\nspeed, synthetic corpus:")
    r2 = part2(int(sys.argv[1]) if len(sys.argv) > 1 else 20000)
    (HERE / "results.json").write_text(json.dumps({"quality": r1, "speed": r2}, indent=1, ensure_ascii=False))
    print(f"\nwrote {HERE / 'results.json'}")
