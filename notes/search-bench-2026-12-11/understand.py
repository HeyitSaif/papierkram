"""Understanding bench, 11 Dec 2026: how well do we *understand* files (analysis) and *embed* them (meaning)?

Part A, embeddings: 48 queries (30 from bench.py + 18 fact questions) against the 11 demo files, dense only.
  Models: EmbeddingGemma 2 UD-Q4_K_XL (:8090, live), EmbeddingGemma 2 Q8_0 (:8092, temporary), potion-multilingual-128M
  (model2vec static, on disk). Views: raw text only / the 2B digest only / both (max). Also: the stored image and audio
  vectors alone (does EmbeddingGemma understand a photo or a voice memo without its transcript?).
Part B, analysis: hand-labelled key dates, amounts and reference ids per file. Systems: 2B (:8081) and 4B (:8080) with
  our own extract.verticals (JSON schema), rules (regex + dateparser + python-stdnum), and 2B + rules.

Read-only on the brain. Run: <benchvenv>/bin/python -I notes/search-bench-2026-12-11/understand.py
"""
from __future__ import annotations

import json
import re
import sqlite3
import sys
import threading
import time
from pathlib import Path

import httpx
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "papierkram-api"))
from papierkram import extract  # noqa: E402

DB = ROOT / "data/brain/.index/brain.sqlite"
con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
FILES = {r[0]: {"kind": r[1], "name": r[2], "text": r[3] or "", "v": json.loads(r[4] or "{}")}
         for r in con.execute("SELECT id, kind, name, full_text, verticals_json FROM files")}
IDS = sorted(FILES)
src = (HERE / "bench.py").read_text()
ns: dict = {}
exec(src[src.index("TAX = "):src.index("def words")], ns)
TAX, MENUS = ns["TAX"], ns["MENUS"]
FACTS = [
    ("when is my Blue Card appointment", ["f_3mhnp"]),
    ("what do I need to bring to the immigration office", ["f_3mhnp"]),
    ("Termin Ausländerbehörde absagen", ["f_3mhnp"]),
    ("how many kWh did I use in November", ["f_8ud5e"]),
    ("Kundennummer Stromwerk", ["f_8ud5e"]),
    ("when is the electricity bill due", ["f_8ud5e"]),
    ("Wie viel kostet die Kilowattstunde", ["f_8ud5e"]),
    ("Nachzahlung Betriebskosten", ["f_m4e2z"]),
    ("how much were my advance payments last year", ["f_m4e2z"]),
    ("can I get more time for my tax return", ["f_a32wm"]),
    ("shopping list milk and coffee", ["f_a32wm"]),
    ("late filing penalty", TAX),
    ("who sends the heating technician", ["f_fcc23"]),
    ("Wann kommt der Heizungsmonteur", ["f_fcc23"]),
    ("new keys for the bike cellar", ["f_fcc23"]),
    ("duck curry", ["f_zexng"]),
    ("chicken baguette", ["f_sqmr6"]),
    ("spaghetti with garlic and chili", ["f_gf4bf"]),
]
QUERIES = [(q, rel, "file") for q, rel, _ in ns["QUERIES"]] + [(q, rel, "fact") for q, rel in FACTS]


# ================================================================ Part A: embeddings
def digest(v: dict) -> str:
    parts = [v.get("title", ""), v.get("summary", ""), v.get("category", ""), v.get("sender", "")]
    for k in ("keywords", "questions", "people", "orgs", "places", "actions", "items"):
        parts.append(", ".join(str(x) for x in (v.get(k) or [])))
    return "\n".join(p for p in parts if p)


def gemma(url: str):
    def emb(texts: list[str]) -> np.ndarray:
        r = httpx.post(f"{url}/v1/embeddings", json={"input": texts}, timeout=120)
        r.raise_for_status()
        a = np.array([d["embedding"] for d in sorted(r.json()["data"], key=lambda d: d["index"])], dtype=np.float32)
        return a / np.linalg.norm(a, axis=1, keepdims=True)
    return emb


from model2vec import StaticModel  # noqa: E402

POTION = StaticModel.from_pretrained(str(Path.home() / "Models/hackathon/akte-models/static/potion-multilingual-128M"))


def potion(texts: list[str]) -> np.ndarray:
    a = np.asarray(POTION.encode([t.removeprefix("task: search result | query: ") for t in texts]), dtype=np.float32)
    return a / np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-9)


MODELS = {"EmbeddingGemma2 Q4 (live)": gemma("http://127.0.0.1:8090"),
          "EmbeddingGemma2 Q8_0": gemma("http://127.0.0.1:8092"),
          "potion-multilingual-128M (static)": potion}


def rank_metrics(S: np.ndarray, qset) -> dict:
    """S: queries x docs cosine."""
    h1 = f3 = 0
    rr, margin = [], []
    for qi, (_, rel, _) in enumerate(qset):
        order = list(np.argsort(-S[qi]))
        ranked = [IDS[j] for j in order]
        h1 += ranked[0] in rel
        f3 += any(i in rel for i in ranked[:3])
        rr.append(next(1 / (k + 1) for k, i in enumerate(ranked) if i in rel))
        best_rel = max(S[qi][IDS.index(i)] for i in rel)
        best_wrong = max(S[qi][j] for j in range(len(IDS)) if IDS[j] not in rel)
        margin.append(best_rel - best_wrong)
    n = len(qset)
    return {"hit@1": f"{h1}/{n}", "found@3": f"{f3}/{n}", "MRR": round(float(np.mean(rr)), 3),
            "margin": round(float(np.mean(margin)), 3)}


def part_a() -> dict:
    out: dict = {}
    raw = [extract_doc("none", FILES[i]["text"][:2000]) for i in IDS]
    dig = [extract_doc(FILES[i]["v"].get("title", ""), digest(FILES[i]["v"])) for i in IDS]
    qtexts = [f"task: search result | query: {q}" for q, _, _ in QUERIES]
    for name, emb in MODELS.items():
        emb(["warm up"])
        t0 = time.perf_counter()
        R, D = emb(raw), emb(dig)
        t_docs = (time.perf_counter() - t0) / (2 * len(IDS)) * 1000
        t0 = time.perf_counter()
        Q = emb(qtexts)
        t_q = (time.perf_counter() - t0) / len(qtexts) * 1000
        views = {"raw text": Q @ R.T, "2B digest": Q @ D.T, "raw + digest (max)": np.maximum(Q @ R.T, Q @ D.T)}
        res = {"ms_per_doc": round(t_docs, 2), "ms_per_query": round(t_q, 2)}
        for vname, S in views.items():
            fi = [k for k, q in enumerate(QUERIES) if q[2] == "file"]
            fa = [k for k, q in enumerate(QUERIES) if q[2] == "fact"]
            res[vname] = {"all": rank_metrics(S, QUERIES),
                          "file queries": rank_metrics(S[fi], [QUERIES[k] for k in fi]),
                          "fact questions": rank_metrics(S[fa], [QUERIES[k] for k in fa])}
            a = res[vname]["all"]
            print(f"  {name:34s} {vname:20s} hit@1 {a['hit@1']:>6}  found@3 {a['found@3']:>6}  MRR {a['MRR']:.3f}  "
                  f"margin {a['margin']:+.3f}   facts hit@1 {res[vname]['fact questions']['hit@1']}", flush=True)
        print(f"  {name:34s} {'speed':20s} {t_docs:.1f} ms/doc, {t_q:.1f} ms/query (batched)", flush=True)
        out[name] = res
    # stored image / audio vectors only (EmbeddingGemma 2 multimodal, same space as the live Q4 text vectors)
    emb = MODELS["EmbeddingGemma2 Q4 (live)"]
    Q = emb(qtexts)
    for mod in ("image", "audio"):
        vec = {}
        for i, blob in con.execute("SELECT id, vec FROM vectors WHERE modality=?", (mod,)):
            v = np.frombuffer(blob, dtype=np.float32)
            vec.setdefault(i, []).append(v / np.linalg.norm(v))
        ids = sorted(vec)
        qs = [(k, q) for k, q in enumerate(QUERIES) if any(i in q[1] for i in ids)]
        h1, rr = 0, []
        for k, (_, rel, _) in qs:
            s = {i: max(float(v @ Q[k]) for v in vec[i]) for i in ids}
            ranked = sorted(s, key=lambda i: -s[i])
            h1 += ranked[0] in rel
            rr.append(next(1 / (n + 1) for n, i in enumerate(ranked) if i in rel))
        out[f"{mod} vectors only"] = {"files": len(ids), "queries": len(qs), "hit@1": f"{h1}/{len(qs)}",
                                      "MRR": round(float(np.mean(rr)), 3) if rr else None}
        print(f"  {mod} vectors alone ({len(ids)} files, {len(qs)} queries): hit@1 {h1}/{len(qs)}  "
              f"MRR {out[f'{mod} vectors only']['MRR']}", flush=True)
    return out


def extract_doc(title: str, text: str) -> str:
    return f"title: {title or 'none'} | text: {text}"


# ================================================================ Part B: analysis
TRUTH = {  # key = must find; opt = also fine; ids normalised to lowercase alnum
    "f_26cy9": dict(dates={"2026-12-20"}, opt=set(), doc=None, money={11.5}, ids=set()),
    "f_3mhnp": dict(dates={"2027-01-08", "2027-01-04"}, opt=set(), doc="2026-12-05", money={100.0}, ids={"lea202677341"}),
    "f_8ud5e": dict(dates={"2026-12-20"}, opt={"2026-11-01", "2026-11-30"}, doc="2026-12-01", money={89.9},
                    ids={"re2026110042", "90044173"}),
    "f_a32wm": dict(dates={"2027-01-15", "2027-02-28"}, opt=set(), doc=None, money=set(), ids={"2712345678"}),
    "f_dcpsg": dict(dates={"2027-01-15"}, opt=set(), doc="2026-11-28", money={25.0}, ids={"2712345678", "est20250815"}),
    "f_fcc23": dict(dates={"2026-12-11", "2026-12-15", "2026-12-20"}, opt={"2026-12-31"}, doc="2026-12-04",
                    money={8.5}, ids=set()),
    "f_gf4bf": dict(dates=set(), opt={"2026-12-01"}, doc=None, money=set(), ids=set()),
    "f_m4e2z": dict(dates={"2026-12-31"}, opt={"2025-01-01", "2025-12-31", "2027-01-01"}, doc="2026-12-02",
                    money={186.4}, ids={"4711081522", "de89370400440532013000"}),
    "f_puksp": dict(dates={"2027-01-15"}, opt=set(), doc="2026-11-28", money={25.0}, ids={"2712345678", "est20250815"}),
    "f_sqmr6": dict(dates=set(), opt=set(), doc=None, money=set(), ids=set()),
    "f_zexng": dict(dates=set(), opt=set(), doc=None, money=set(), ids=set()),
}
OPT_IDS = {"03090241234", "0305550199"}  # phone numbers are fine to list


def nid(s: str) -> str:
    return re.sub(r"[\W_]+", "", str(s).split(":")[-1]).lower()


MONTHS = {m: i + 1 for i, m in enumerate("januar februar märz april mai juni juli august september oktober november dezember".split())}
MONTHS |= {m: i + 1 for i, m in enumerate("january february march april may june july august september october november december".split())}

import dateparser  # noqa: E402
from dateparser.search import search_dates  # noqa: E402
from stdnum import iban as std_iban  # noqa: E402


def rules(text: str) -> dict:
    t0 = time.perf_counter()
    dates = {f"{y}-{int(m):02d}-{int(d):02d}" for d, m, y in re.findall(r"\b(\d{1,2})\.(\d{1,2})\.(20\d\d)\b", text)}
    for d, mon, y in re.findall(r"\b(\d{1,2})\.?\s+([A-Za-zäÄ]+)\s+(20\d\d)\b", text):
        if mon.lower() in MONTHS:
            dates.add(f"{y}-{MONTHS[mon.lower()]:02d}-{int(d):02d}")
    for d, mon in re.findall(r"\b(\d{1,2})\.?\s+([A-Za-zäÄ]+)\b(?!\s+20\d\d)", text):  # "20 December", no year
        if mon.lower() in MONTHS:
            dates.add(f"{2026 if MONTHS[mon.lower()] >= 11 else 2027}-{MONTHS[mon.lower()]:02d}-{int(d):02d}")
    for phrase in re.findall(r"\b(?:Ende|end of)\s+[A-Za-zä]+", text):  # "bis Ende Februar"
        p = dateparser.parse(phrase, languages=["de", "en"], settings={"PREFER_DATES_FROM": "future",
                             "PREFER_DAY_OF_MONTH": "last", "RELATIVE_BASE": __import__("datetime").datetime(2026, 12, 11)})
        if p:
            dates.add(p.date().isoformat())
    money = {float(a.replace(".", "").replace(",", ".")) for a in
             re.findall(r"(\d{1,3}(?:\.\d{3})*,\d{2})\s*(?:EUR|€|Euro)", text)}
    money |= {float(a) for a in re.findall(r"\bfor (\d+\.\d{2})\b", text)}
    ids = set()
    for lab, val in re.findall(r"(Steuernummer|Aktenzeichen|Kundennummer|Rechnungsnummer|Vorgangsnummer|Mieternummer)"
                               r"\s*(?:ist)?:?\s*([A-Za-z0-9][A-Za-z0-9 /\-]{2,24}?)(?=\s{2,}|\n|$|\.\s|,)", text):
        ids.add(nid(val))
    for m in re.findall(r"\b[A-Z]{2}\d{2}(?:\s?\d{4}){4}\s?\d{2}\b", text):
        if std_iban.is_valid(m):
            ids.add(nid(m))
    return {"dates": dates, "money": money, "ids": ids, "doc": None, "s": time.perf_counter() - t0}


def llm(base: str, fid: str) -> dict:
    f = FILES[fid]
    t0 = time.perf_counter()
    try:
        v, _ = extract.verticals(f["kind"], f["name"], f["text"], base)
    except Exception as e:  # noqa: BLE001
        return {"dates": set(), "money": set(), "ids": set(), "doc": None, "s": time.perf_counter() - t0, "error": str(e)}
    return {"dates": {d.get("date") for d in v.get("deadlines") or [] if d.get("date")},
            "money": {round(float(m.get("amount")), 2) for m in v.get("money") or [] if m.get("amount") is not None},
            "ids": {nid(x) for x in v.get("reference_ids") or []}, "doc": v.get("doc_date"),
            "s": time.perf_counter() - t0, "category": v.get("category")}


def merge(a: dict, r: dict, fid: str) -> dict:
    text_ids = re.sub(r"[\W_]+", "", FILES[fid]["text"]).lower()
    return {"dates": a["dates"] | {d for d in r["dates"] if d > "2026-12-10"},  # rules add upcoming dates the model skipped
            "money": a["money"],
            "ids": {i for i in a["ids"] if i in text_ids} | r["ids"],  # drop ungrounded ids, add rule ids
            "doc": a["doc"], "s": a["s"] + r["s"]}


def score(pred: dict[str, dict]) -> dict:
    agg = {k: [0, 0, 0] for k in ("dates", "money", "ids")}  # found, total, wrong extras
    doc_ok = doc_n = 0
    for fid, t in TRUTH.items():
        p = pred[fid]
        for k in agg:
            key = t[k]
            agg[k][0] += len(key & p[k])
            agg[k][1] += len(key)
            if k == "dates":
                extra = p[k] - key - t["opt"] - {t["doc"]}
            elif k == "ids":
                extra = p[k] - key - OPT_IDS
            else:  # money: wrong only if the amount is not in the text at all
                txt = FILES[fid]["text"]
                extra = {m for m in p[k] - key if f"{m:.2f}".replace(".", ",") not in txt and f"{m:.2f}" not in txt}
            agg[k][2] += len(extra)
        if t["doc"]:
            doc_n += 1
            doc_ok += p["doc"] == t["doc"]
    out = {k: f"{v[0]}/{v[1]} found, {v[2]} wrong" for k, v in agg.items()}
    out["doc_date"] = f"{doc_ok}/{doc_n}" if any(pred[f]["doc"] for f in pred) else "n/a"
    out["s_per_file"] = round(float(np.mean([p["s"] for p in pred.values()])), 2)
    return out


def part_b() -> dict:
    preds: dict[str, dict] = {"Qwen3.5-2B (:8081, live extractor)": {}, "Qwen3.5-4B (:8080, chat model)": {}}
    bases = {"Qwen3.5-2B (:8081, live extractor)": "http://127.0.0.1:8081", "Qwen3.5-4B (:8080, chat model)": "http://127.0.0.1:8080"}

    def run(name):
        for fid in IDS:
            preds[name][fid] = llm(bases[name], fid)
            print(f"    {name[:12]} {fid} {preds[name][fid]['s']:.1f}s", flush=True)

    th = [threading.Thread(target=run, args=(n,)) for n in preds]
    [t.start() for t in th]
    [t.join() for t in th]
    preds["rules (regex + dateparser + stdnum)"] = {fid: rules(FILES[fid]["text"]) for fid in IDS}
    preds["2B + rules"] = {fid: merge(preds["Qwen3.5-2B (:8081, live extractor)"][fid],
                                      preds["rules (regex + dateparser + stdnum)"][fid], fid) for fid in IDS}
    out = {}
    for name, p in preds.items():
        out[name] = score(p)
        print(f"  {name:38s} {out[name]}", flush=True)
    out["_detail"] = {name: {fid: {k: sorted(map(str, v)) if isinstance(v, set) else v for k, v in d.items()}
                             for fid, d in p.items()} for name, p in preds.items()}
    return out


if __name__ == "__main__":
    print(f"{len(IDS)} files, {len(QUERIES)} queries\n\nA. embeddings (dense only)")
    a = part_a()
    print("\nB. analysis (key dates / amounts / ids, hand-labelled)")
    b = part_b()
    (HERE / "understand_results.json").write_text(json.dumps({"embeddings": a, "analysis": b}, indent=1, ensure_ascii=False))
    print(f"\nwrote {HERE / 'understand_results.json'}")
