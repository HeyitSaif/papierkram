"""Re-score the analysis runs of understand.py (fixed money check, rule ids need a digit) and test a prompt fix for
the 2B: money = every amount named, deadlines include appointments, doc_date = the printed date. extract.py is not
edited: system_prompt is patched in memory for this run only.
Run from papierkram-api: uv run python ../notes/search-bench-2026-12-11/prompt_fix.py
"""
from __future__ import annotations

import json
import re
import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from papierkram import extract

HERE = Path(__file__).resolve().parent
src = (HERE / "understand.py").read_text()
ns: dict = {"re": re}
exec(src[src.index("TRUTH = {"):src.index("MONTHS = ")], ns)
TRUTH, OPT_IDS, nid = ns["TRUTH"], ns["OPT_IDS"], ns["nid"]
con = sqlite3.connect(f"file:{HERE.parents[1] / 'data/brain/.index/brain.sqlite'}?mode=ro", uri=True)
FILES = {r[0]: {"kind": r[1], "name": r[2], "text": r[3] or ""} for r in con.execute("SELECT id, kind, name, full_text FROM files")}


def in_text(m: float, txt: str) -> bool:
    flat = txt.replace(".", "")  # 1.680,00 -> 1680,00
    return any(s in t for s in (f"{m:.2f}".replace(".", ","), f"{m:.2f}", f"{m:g}") for t in (txt, flat))


def score(pred: dict) -> dict:
    agg = {k: [0, 0, 0] for k in ("dates", "money", "ids")}
    doc_ok = doc_n = 0
    for fid, t in TRUTH.items():
        p = {k: set(v) if isinstance(v, list) else v for k, v in pred[fid].items()}
        p["money"] = {float(x) for x in p["money"]}
        p["ids"] = {i for i in p["ids"] if re.search(r"\d", i)}  # an id has a digit (rules matched "auf")
        for k in agg:
            key = t[k]
            agg[k][0] += len(key & p[k])
            agg[k][1] += len(key)
            if k == "dates":
                extra = p[k] - key - t["opt"] - {t["doc"]}
            elif k == "ids":
                extra = p[k] - key - OPT_IDS
            else:
                extra = {m for m in p[k] - key if not in_text(m, FILES[fid]["text"])}
            agg[k][2] += len(extra)
        if t["doc"]:
            doc_n += 1
            doc_ok += p.get("doc") == t["doc"]
    out = {k: f"{v[0]}/{v[1]} found, {v[2]} wrong" for k, v in agg.items()}
    out["doc_date"] = f"{doc_ok}/{doc_n}" if any(pred[f].get("doc") for f in pred) else "n/a"
    out["s_per_file"] = round(sum(pred[f]["s"] for f in pred) / len(pred), 2)
    return out


orig = extract.system_prompt
OLD_MONEY = "money: amounts as numbers; German format 1.680,00 means 1680.00. Leave money empty if no amount is named.\n"
NEW_MONEY = ("money: every amount of money the document names that someone pays or is charged (total, fee, surcharge, "
             "back payment, price quoted in a note), e.g. Rechnungsbetrag 89,90 EUR -> 89.9, Gebühr 100,00 Euro -> 100; "
             "German format 1.680,00 means 1680.00. Menu dishes go in items, not money. [] only if no amount is named.\n"
             "doc_date: the date printed on the document (Datum, Rechnungsdatum, the date in the letterhead or heading); "
             "null if none is printed. Never use today's date as doc_date.\n")
OLD_DL = "deadlines: each date by which something must be done; what = the action due by then in plain words."
NEW_DL = ("deadlines: each date by which something must be done AND each appointment (Termin) the person must attend; "
          "what = the action or appointment in plain words.")
assert OLD_MONEY in orig("2026-12-11") and OLD_DL in orig("2026-12-11")
extract.system_prompt = lambda today: orig(today).replace(OLD_MONEY, NEW_MONEY).replace(OLD_DL, NEW_DL)


def run(fid: str) -> dict:
    f = FILES[fid]
    t0 = time.perf_counter()
    v, _ = extract.verticals(f["kind"], f["name"], f["text"], "http://127.0.0.1:8081")
    return {"dates": sorted({d["date"] for d in v["deadlines"]}), "money": sorted({round(float(m["amount"]), 2) for m in v["money"]}),
            "ids": sorted({nid(x) for x in v["reference_ids"]}), "doc": v["doc_date"], "s": time.perf_counter() - t0,
            "category": v["category"]}


if __name__ == "__main__":
    res = json.loads((HERE / "understand_results.json").read_text())
    detail = res["analysis"]["_detail"]
    with ThreadPoolExecutor(2) as ex:  # the 2B server has 2 slots
        detail["Qwen3.5-2B, fixed prompt"] = dict(zip(sorted(FILES), ex.map(run, sorted(FILES))))
    rules = detail["rules (regex + dateparser + stdnum)"]
    fixed = detail["Qwen3.5-2B, fixed prompt"]
    detail["2B fixed prompt + rules"] = {fid: {
        "dates": sorted(set(fixed[fid]["dates"]) | {d for d in rules[fid]["dates"] if d > "2026-12-10"}),
        "money": fixed[fid]["money"],  # the model decides which amounts matter; rules add dates and ids only
        "ids": sorted({i for i in fixed[fid]["ids"] if i in re.sub(r"[\W_]+", "", FILES[fid]["text"]).lower()}
                      | {i for i in rules[fid]["ids"] if re.search(r"\d", i)}),
        "doc": fixed[fid]["doc"], "s": fixed[fid]["s"] + rules[fid]["s"]} for fid in fixed}
    scores = {}
    for name, pred in detail.items():
        scores[name] = score(pred)
        print(f"{name:40s} {scores[name]}")
    print("\nfixed-prompt 2B per file:")
    for fid, p in fixed.items():
        print(f"  {fid} dates {p['dates']} money {p['money']} ids {p['ids']} doc {p['doc']} cat {p['category']} {p['s']:.1f}s")
    res["analysis"] = {**scores, "_detail": detail}
    (HERE / "understand_results.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
