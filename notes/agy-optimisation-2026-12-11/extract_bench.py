"""Extraction & ingest speed benchmark (read-only against demo-ready brain.sqlite).
Writes results strictly inside notes/agy-optimisation-2026-12-11/.

Usage:
  python3 notes/agy-optimisation-2026-12-11/extract_bench.py <name> <base-url> <mode> [concurrency]
Modes:
  two_call       - exact current extract.py (card then details, json_schema)
  two_call_par   - card + details concurrently per file (json_schema)
  one_call       - single call for all 20 fields (json_schema)
  one_call_short - single call for all 20 fields with tighter system prompt (json_schema)
  one_call_obj   - single call for all 20 fields with response_format=json_object (no strict grammar)
  two_call_short - two calls with tighter system prompt (json_schema)
  one_call_2step_prompt - one call with compact schema description + json_object
"""
from __future__ import annotations

import concurrent.futures
import datetime as dt
import json
import pathlib
import re
import sqlite3
import statistics
import sys
import time
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "papierkram-api"))

from papierkram import extract as ext  # read-only import

OUT_DIR = pathlib.Path(__file__).resolve().parent
DB_PATH = ROOT / "data" / "snapshots" / "demo-ready" / ".index" / "brain.sqlite"

SHORT_SYSTEM = (
    "Extract fields from one private document as JSON. Today is {today}. Dates: ISO YYYY-MM-DD "
    "(date without year = next occurrence after doc_date).\n"
    "category: one of letters, bills, contracts, ids, health, tax, work, meetings, food, travel, home, receipts, photos, notes, other "
    "(Finanzamt=tax; menu/Speisekarte=food; meeting notes/recordings=meetings; invoice=bills; landlord/Hausverwaltung/Nebenkosten=home; "
    "Behörde/Amt/Landesamt/Bürgeramt=letters; voice memo/idea=notes unless clearer).\n"
    "urgency: none|low|high|overdue. sensitivity: public|personal|sensitive (tax ids/IBAN/passwords/health=sensitive).\n"
    "Keep names/ids/amounts verbatim; never invent (use null or []).\n"
    "title: <=8 words English, start with sender/org if any. summary: 2 sentences English. sender: org else person.\n"
    "keywords: 8-15 DE+EN search terms. reference_ids: only IDs (Steuernummer, Aktenzeichen, invoice/customer #; IBAN last 4 digits; no dates/names).\n"
    "money: numeric amounts (1.680,00 -> 1680.00), [] if none.\n"
    "items: every menu dish/invoice line with exact printed name incl. (vegan)/(vegetarisch)/(scharf) and numeric price (null if none); no headings.\n"
    "deadlines: each due date + plain action; Fristverlängerung as own entry noting extended deadline.\n"
    "questions: 5 questions this document answers."
)

OBJ_SCHEMA_HINT = (
    '\nReturn ONLY a JSON object with exact keys: '
    '{"title":str,"summary":str,"category":str,"doc_type":str,"doc_date":str|null,"sender":str|null,'
    '"deadlines":[{"date":str,"what":str}],"money":[{"amount":num,"currency":str,"what":str}],'
    '"urgency":str,"sensitivity":str,"people":[str],"orgs":[str],"places":[str],"reference_ids":[str],'
    '"actions":[str],"decisions":[str],"items":[{"name":str,"price":num|null}],"keywords":[str],'
    '"language":[str],"questions":[str]}.'
)


def load_docs() -> list[dict]:
    con = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    rows = con.execute(
        "SELECT id, name, kind, category, full_text, verticals_json FROM files ORDER BY id"
    ).fetchall()
    con.close()
    out = []
    for r in rows:
        plain = re.sub(r"^\[\d+\.\d+s\] ", "", r["full_text"] or "", flags=re.M)
        out.append({
            "id": r["id"],
            "name": r["name"],
            "kind": r["kind"],
            "text": plain,
            "ref": json.loads(r["verticals_json"]),
        })
    return out


def post_chat(base: str, messages: list, max_tokens: int, schema: dict | None = None, json_obj: bool = False) -> tuple[str, str, dict]:
    body: dict = {
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": 0,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    if schema is not None:
        body["response_format"] = {
            "type": "json_schema",
            "json_schema": {"name": "verticals", "schema": schema, "strict": True},
        }
    elif json_obj:
        body["response_format"] = {"type": "json_object"}
    req = urllib.request.Request(
        f"{base}/v1/chat/completions",
        data=json.dumps(body).encode(),
        headers={"content-type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=180) as r:
        o = json.loads(r.read().decode())
    ch = o["choices"][0]
    return ch["message"].get("content") or "", ch.get("finish_reason") or "", o.get("timings", {})


def call_once(base: str, sys_msg: str, doc_blk: str, keys: list[str], max_tokens: int,
              use_schema: bool = True, json_obj: bool = False) -> tuple[dict | None, dict]:
    schema = ext.schema_for(keys) if use_schema else None
    task = "Fill in these fields as JSON: " + ", ".join(keys) + "."
    if json_obj:
        task += OBJ_SCHEMA_HINT
    msgs = [{"role": "system", "content": sys_msg}, {"role": "user", "content": doc_blk + task}]
    for attempt in range(2):
        t0 = time.time()
        try:
            content, finish, timings = post_chat(base, msgs, max_tokens + attempt * 600, schema=schema, json_obj=json_obj)
        except Exception as e:
            info = {"error": str(e), "s": round(time.time() - t0, 3), "attempt": attempt + 1}
            continue
        dt_s = round(time.time() - t0, 3)
        info = {
            "s": dt_s,
            "finish": finish,
            "attempt": attempt + 1,
            "prompt_n": timings.get("prompt_n", 0),
            "cache_n": timings.get("cache_n", 0),
            "prompt_ms": round(timings.get("prompt_ms", 0), 1),
            "pred_n": timings.get("predicted_n", 0),
            "pred_ms": round(timings.get("predicted_ms", 0), 1),
            "gen_tps": round(timings.get("predicted_per_second", 0), 1),
        }
        if finish == "length":
            continue
        try:
            parsed = json.loads(content)
            if isinstance(parsed, dict):
                return parsed, info
        except json.JSONDecodeError:
            # try extracting JSON object if json_obj had stray text
            m = re.search(r"\{.*\}", content, re.S)
            if m:
                try:
                    parsed = json.loads(m.group(0))
                    if isinstance(parsed, dict):
                        return parsed, info
                except json.JSONDecodeError:
                    pass
    return None, info


def run_doc(base: str, doc: dict, mode: str) -> dict:
    today = dt.date.today().isoformat()
    sys_msg = SHORT_SYSTEM.format(today=today) if "short" in mode else ext.system_prompt(today)
    doc_blk = ext._doc_block(doc["kind"], doc["name"], doc["text"])
    t0 = time.time()
    calls = []
    if mode in ("two_call", "two_call_short"):
        card, ci = call_once(base, sys_msg, doc_blk, ext.CARD_KEYS, 700, use_schema=True)
        details, di = call_once(base, sys_msg, doc_blk, ext.DETAIL_KEYS, 1500, use_schema=True)
        merged = {**(card or {}), **(details or {})}
        ok = bool(card and details)
        calls = [ci, di]
    elif mode == "two_call_par":
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
            f1 = ex.submit(call_once, base, sys_msg, doc_blk, ext.CARD_KEYS, 700, True, False)
            f2 = ex.submit(call_once, base, sys_msg, doc_blk, ext.DETAIL_KEYS, 1500, True, False)
            card, ci = f1.result()
            details, di = f2.result()
        merged = {**(card or {}), **(details or {})}
        ok = bool(card and details)
        calls = [ci, di]
    elif mode in ("one_call", "one_call_short"):
        res, ci = call_once(base, sys_msg, doc_blk, ext.ALL_KEYS, 2000, use_schema=True)
        merged = dict(res or {})
        ok = bool(res)
        calls = [ci]
    elif mode == "one_call_obj":
        res, ci = call_once(base, sys_msg, doc_blk, ext.ALL_KEYS, 2000, use_schema=False, json_obj=True)
        merged = dict(res or {})
        ok = bool(res)
        calls = [ci]
    else:
        raise ValueError(f"Unknown mode: {mode}")

    total_s = round(time.time() - t0, 3)
    norm = ext.normalize(merged)
    score = score_doc(norm, doc["ref"], ok)
    return {
        "id": doc["id"],
        "name": doc["name"],
        "mode": mode,
        "total_s": total_s,
        "ok": ok,
        "calls": calls,
        "score": score,
        "extracted": norm,
    }


def score_doc(got: dict, ref: dict, ok: bool) -> dict:
    cat_ok = got["category"] == ref["category"]
    date_ok = (not ref.get("doc_date")) or (got.get("doc_date") == ref.get("doc_date"))
    ref_dls = {d["date"] for d in ref.get("deadlines", [])}
    got_dls = {d["date"] for d in got.get("deadlines", [])}
    dl_ok = ref_dls.issubset(got_dls)
    ref_mon = {round(float(m["amount"]), 2) for m in ref.get("money", [])}
    got_mon = {round(float(m["amount"]), 2) for m in got.get("money", [])}
    mon_ok = ref_mon.issubset(got_mon)
    ref_items = len(ref.get("items", []))
    got_items = len(got.get("items", []))
    items_ok = (ref_items == 0) or (got_items >= int(ref_items * 0.85))
    # Check vegan dishes specifically on menu files
    vegan_ref = [i["name"].lower() for i in ref.get("items", []) if "vegan" in i["name"].lower()]
    vegan_got = [i["name"].lower() for i in got.get("items", []) if "vegan" in i["name"].lower()]
    vegan_ok = len(vegan_got) >= len(vegan_ref)
    kw_ok = len(got.get("keywords", [])) >= 5
    q_ok = len(got.get("questions", [])) >= 3
    title_ok = bool(got.get("title")) and bool(got.get("summary"))
    checks = [ok, cat_ok, date_ok, dl_ok, mon_ok, items_ok, vegan_ok, kw_ok, q_ok, title_ok]
    return {
        "passed": sum(checks),
        "total": len(checks),
        "cat_ok": cat_ok,
        "cat": f"{got['category']} (ref {ref['category']})",
        "date_ok": date_ok,
        "dl_ok": dl_ok,
        "mon_ok": mon_ok,
        "items": f"{got_items}/{ref_items}",
        "vegan": f"{len(vegan_got)}/{len(vegan_ref)}",
    }


def main():
    name = sys.argv[1]
    base = sys.argv[2].rstrip("/")
    mode = sys.argv[3]
    conc = int(sys.argv[4]) if len(sys.argv) > 4 else 1
    docs = load_docs()
    out_file = OUT_DIR / f"extract_{name}.jsonl"
    out_file.write_text("")

    t_wall0 = time.time()
    results = []
    if conc <= 1:
        for d in docs:
            r = run_doc(base, d, mode)
            results.append(r)
    else:
        with concurrent.futures.ThreadPoolExecutor(max_workers=conc) as ex:
            futs = [ex.submit(run_doc, base, d, mode) for d in docs]
            for f in concurrent.futures.as_completed(futs):
                results.append(f.result())
        results.sort(key=lambda x: x["id"])
    wall_s = round(time.time() - t_wall0, 2)

    times = [r["total_s"] for r in results]
    tot_pass = sum(r["score"]["passed"] for r in results)
    tot_checks = sum(r["score"]["total"] for r in results)
    cats_ok = sum(1 for r in results if r["score"]["cat_ok"])
    dls_ok = sum(1 for r in results if r["score"]["dl_ok"])
    mon_ok = sum(1 for r in results if r["score"]["mon_ok"])
    tps_list = [c["gen_tps"] for r in results for c in r["calls"] if c.get("gen_tps", 0) > 0]
    cache_hits = sum(c.get("cache_n", 0) for r in results for c in r["calls"])
    prompt_tot = sum(c.get("prompt_n", 0) for r in results for c in r["calls"])
    pred_tot = sum(c.get("pred_n", 0) for r in results for c in r["calls"])

    with out_file.open("a") as f:
        for r in results:
            row = {k: v for k, v in r.items() if k != "extracted"}
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            s = r["score"]
            print(f"  [{r['id']}] {r['total_s']:5.2f}s score={s['passed']}/{s['total']} cat={s['cat']} dl={s['dl_ok']} mon={s['mon_ok']} items={s['items']} vegan={s['vegan']}", flush=True)

    summary = {
        "name": name, "mode": mode, "conc": conc, "docs": len(docs),
        "wall_s": wall_s,
        "eff_s_per_file": round(wall_s / len(docs), 2),
        "median_file_s": round(statistics.median(times), 2),
        "mean_file_s": round(statistics.mean(times), 2),
        "max_file_s": round(max(times), 2),
        "min_file_s": round(min(times), 2),
        "avg_gen_tps": round(statistics.mean(tps_list), 1) if tps_list else 0,
        "score": f"{tot_pass}/{tot_checks}",
        "cats_ok": f"{cats_ok}/{len(docs)}",
        "dls_ok": f"{dls_ok}/{len(docs)}",
        "mon_ok": f"{mon_ok}/{len(docs)}",
        "prompt_tokens_eval": prompt_tot,
        "cache_tokens_reused": cache_hits,
        "pred_tokens": pred_tot,
    }
    with out_file.open("a") as f:
        f.write(json.dumps(summary, ensure_ascii=False) + "\n")
    print("SUMMARY:", json.dumps(summary), flush=True)


if __name__ == "__main__":
    main()
