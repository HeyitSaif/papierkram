"""More routes for the UI: list and filter, edit, trash and restore, categories and facets, due-soon,
calendar feed, one-shot answers, image description without filing, export. Guide: Papierkram/plan/API_GUIDE.md §4b.

    GET    /items?category&kind&status&q&from&to&sort&limit&offset   list with filters and paging
    PATCH  /items/{id}                     fix title, summary, category, date, urgency, deadlines
    DELETE /items/{id}                     move to the trash (never deleted for good)
    GET    /trash                          what is in the trash
    POST   /trash/{id}/restore             put it back (re-reads the file)
    POST   /items/{id}/deadlines/done      tick a deadline off (or back on)
    GET    /items/{id}/text                the plain text of a file
    GET    /categories                     every category with counts and date range
    GET    /facets?facet=orgs              senders, people, orgs, places, reference ids with counts
    GET    /due-soon?days=14&advice=1      open deadlines grouped (overdue, today, week, later), optional advice
    GET    /deadlines.ics                  the deadlines as a calendar feed (Apple Calendar, Google, Outlook)
    POST   /ask                            question -> answer + sources (search, read, answer; optional stream)
    POST   /describe                       image -> what the model sees, nothing filed
    GET    /export?ids=a,b                 ZIP of the originals and their digests
"""
from __future__ import annotations

import asyncio
import datetime as dt
import io
import json
import re
import shutil
import zipfile
from pathlib import Path

import httpx
from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from fastapi.responses import PlainTextResponse, Response, StreamingResponse
from pydantic import BaseModel, Field

from . import config, events, extract, ingest, media, memory, search, store, understand

router = APIRouter(tags=["manage"])
TRASH = config.BRAIN / ".trash"
SORTS = {"date": "doc_date DESC", "date_asc": "doc_date ASC", "added": "created_at DESC", "title": "title COLLATE NOCASE"}


def _row(item_id: str) -> dict:
    r = store.get_file(item_id)
    if not r:
        raise HTTPException(404, f"no item {item_id}")
    return r


# ---------------------------------------------------------------- list, edit, trash
@router.get("/items")
def list_items(category: str | None = None, kind: str | None = None, status: str | None = None, q: str | None = None,
               from_: str | None = Query(None, alias="from"), to: str | None = None, sort: str = "date",
               limit: int = 50, offset: int = 0) -> dict:
    """Plain list for tables and grids. `q` is a simple title/summary/name filter; use /search for real search."""
    where, args = ["1=1"], []
    for col, val in (("category", category), ("kind", kind), ("status", status)):
        if val:
            where.append(f"{col}=?")
            args.append(val)
    if from_:
        where.append("doc_date >= ?")
        args.append(from_)
    if to:
        where.append("doc_date <= ?")
        args.append(to)
    if q:
        where.append("(title LIKE ? OR summary LIKE ? OR name LIKE ?)")
        args += [f"%{q}%"] * 3
    w = " AND ".join(where)
    total = store.q1(f"SELECT count(*) n FROM files WHERE {w}", args)["n"]
    limit, offset = max(1, min(limit, 200)), max(0, offset)
    rows = store.q(f"SELECT * FROM files WHERE {w} ORDER BY {SORTS.get(sort, SORTS['date'])}, rowid DESC LIMIT ? OFFSET ?",
                   [*args, limit, offset])
    return {"total": total, "limit": limit, "offset": offset, "items": [search.card(dict(r)) for r in rows]}


class Deadline(BaseModel):
    date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    what: str = ""


class ItemPatch(BaseModel):
    title: str | None = None
    summary: str | None = None
    category: str | None = None
    doc_date: str | None = Field(None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    urgency: str | None = Field(None, pattern="^(low|medium|high)$")
    deadlines: list[Deadline] | None = None


@router.patch("/items/{item_id}")
def patch_item(item_id: str, body: ItemPatch) -> dict:
    """Fix what the model got wrong. Changing the category moves the file (and its digest) to that folder."""
    r = _row(item_id)
    v = store.verticals(r)
    ch = body.model_dump(exclude_none=True)
    if not ch:
        raise HTTPException(422, "nothing to change")
    if "category" in ch and ch["category"] not in config.CATEGORIES:
        raise HTTPException(422, f"category must be one of {config.CATEGORIES}")
    for k in ("title", "summary", "category", "doc_date", "urgency"):
        if k in ch:
            v[k] = ch[k]
    if "deadlines" in ch:
        v["deadlines"] = ch["deadlines"]
    path, digest = r["path"], r["digest_path"]
    if "category" in ch and ch["category"] != r["category"] and r["path"].startswith("brain/"):
        ym = (ch.get("doc_date") or r["doc_date"] or r["year_month"] or "")[:7] or "undated"
        folder = config.BRAIN / ch["category"] / ym
        folder.mkdir(parents=True, exist_ok=True)
        src = ingest.abspath(r["path"])
        dest = folder / src.name
        n = 2
        while dest.exists():
            dest = folder / f"{src.stem}-{n}{src.suffix}"
            n += 1
        if src.exists():
            shutil.move(str(src), dest)
        path = ingest.rel(dest)
        if digest and ingest.abspath(digest).exists():
            d_dest = dest.with_name(dest.stem + ".digest.md")
            shutil.move(str(ingest.abspath(digest)), d_dest)
            digest = ingest.rel(d_dest)
    stmts = [("""UPDATE files SET title=?, summary=?, category=?, doc_date=?, year_month=?, path=?, digest_path=?,
                 verticals_json=? WHERE id=?""",
              (v.get("title") or r["title"], v.get("summary") or r["summary"], v.get("category") or r["category"],
               v.get("doc_date") or r["doc_date"], (v.get("doc_date") or r["doc_date"] or "")[:7] or r["year_month"],
               path, digest, json.dumps(v, ensure_ascii=False), item_id))]
    if "deadlines" in ch:
        stmts.append(("DELETE FROM deadlines WHERE id=?", (item_id,)))
        for d in ch["deadlines"]:
            stmts.append(("INSERT INTO deadlines VALUES (?,?,?,?,0)", (item_id, d["date"], d["what"], v.get("sender"))))
    store.tx(stmts)
    if "title" in ch or "summary" in ch:
        fts = store.q1("SELECT * FROM files_fts WHERE id=?", (item_id,))
        f = dict(fts) if fts else {}
        ingest._write_fts(item_id, v.get("title") or "", f.get("refs", ""), f.get("entities", ""), f.get("keywords", ""),
                          f.get("questions", ""), v.get("summary") or "", f.get("items", ""), f.get("full_text", ""))
    out = search.card(store.get_file(item_id))
    events.publish({"id": item_id, "status": "updated", "title": out["title"], "category": out["category"]})
    return {"changed": sorted(ch), "item": out}


@router.delete("/items/{item_id}")
def trash_item(item_id: str) -> dict:
    """Moves the file and its digest to brain/.trash/<id>/ and takes it out of search. Nothing is deleted for good."""
    r = _row(item_id)
    box = TRASH / item_id
    box.mkdir(parents=True, exist_ok=True)
    for rel in (r["path"], r["digest_path"]):
        if rel and ingest.abspath(rel).exists():
            shutil.move(str(ingest.abspath(rel)), box / Path(rel).name)
    meta = {"id": item_id, "name": r["name"], "file": Path(r["path"]).name, "title": r["title"], "category": r["category"],
            "kind": r["kind"], "mime": r["mime"], "doc_date": r["doc_date"], "trashed_at": store.now_iso()}
    (box / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    store.delete_item(item_id)
    events.publish({"id": item_id, "status": "trashed", "title": r["title"]})
    return {"trashed": meta}


@router.get("/trash")
def list_trash() -> dict:
    items = []
    for m in sorted(TRASH.glob("*/meta.json")) if TRASH.exists() else []:
        try:
            items.append(json.loads(m.read_text(encoding="utf-8")))
        except json.JSONDecodeError:
            continue
    items.sort(key=lambda d: d.get("trashed_at", ""), reverse=True)
    return {"items": items}


@router.post("/trash/{item_id}/restore")
async def restore(item_id: str) -> dict:
    """Puts the original back through ingest: it gets a new id and is read and filed again."""
    box = TRASH / item_id
    meta_p = box / "meta.json"
    if not meta_p.exists():
        raise HTTPException(404, f"{item_id} is not in the trash")
    meta = json.loads(meta_p.read_text(encoding="utf-8"))
    src = box / meta["file"]
    if not src.exists():
        raise HTTPException(410, "the file is missing from the trash")
    res, bg = await asyncio.to_thread(ingest.ingest_bytes, meta["name"] or src.name, src.read_bytes(), meta.get("mime"))
    if bg:
        ingest.enqueue(res["id"])
    shutil.rmtree(box)
    return {"restored": res}


class DeadlineDone(BaseModel):
    date: str
    what: str | None = None
    done: bool = True


@router.post("/items/{item_id}/deadlines/done")
def deadline_done(item_id: str, body: DeadlineDone) -> dict:
    _row(item_id)
    sql, args = "UPDATE deadlines SET done=? WHERE id=? AND due=?", [int(body.done), item_id, body.date]
    if body.what:
        sql += " AND what=?"
        args.append(body.what)
    n = store.q1("SELECT count(*) n FROM deadlines WHERE id=? AND due=?" + (" AND what=?" if body.what else ""), args[1:])["n"]
    if not n:
        raise HTTPException(404, "no such deadline on this file")
    store.x(sql, args)
    rows = store.q("SELECT due date, what, done FROM deadlines WHERE id=? ORDER BY due", (item_id,))
    return {"id": item_id, "deadlines": [{**dict(d), "done": bool(d["done"])} for d in rows]}


@router.get("/items/{item_id}/text")
def item_text(item_id: str):
    return PlainTextResponse(_row(item_id)["full_text"] or "", media_type="text/plain; charset=utf-8")


# ---------------------------------------------------------------- overviews
@router.get("/categories")
def categories() -> dict:
    rows = {r["category"]: dict(r) for r in store.q(
        "SELECT category, count(*) n, min(doc_date) first, max(doc_date) last FROM files GROUP BY category")}
    kinds: dict[str, dict] = {}
    for r in store.q("SELECT category, kind, count(*) n FROM files GROUP BY category, kind"):
        kinds.setdefault(r["category"], {})[r["kind"]] = r["n"]
    return {"categories": [{"name": c, "count": rows.get(c, {}).get("n", 0), "from": rows.get(c, {}).get("first"),
                            "to": rows.get(c, {}).get("last"), "kinds": kinds.get(c, {}), "path": f"brain/{c}"}
                           for c in config.CATEGORIES]}


@router.get("/facets")
def facets(facet: str = Query("orgs", pattern="^(sender|people|orgs|places|ref|money)$"), limit: int = 50) -> dict:
    rows = store.q("""SELECT value, count(DISTINCT id) n, group_concat(DISTINCT id) ids FROM facets WHERE facet=?
                      GROUP BY norm ORDER BY n DESC, value LIMIT ?""", (facet, max(1, min(limit, 500))))
    return {"facet": facet, "values": [{"value": r["value"], "count": r["n"], "ids": r["ids"].split(",")} for r in rows]}


def _open_deadlines(today: dt.date, days: int, overdue_days: int) -> list[dict]:
    """Open deadlines, soonest first. Skips files that say they are already paid (rules.paid_marker), and merges the
    same date mentioned by several files of one matter (same reference id or same label) into one row with `also`."""
    lo, hi = (today - dt.timedelta(days=overdue_days)).isoformat(), (today + dt.timedelta(days=days)).isoformat()
    out: list[dict] = []
    seen: dict[tuple, dict] = {}
    for d in store.q("SELECT id, due, what, who FROM deadlines WHERE done=0 AND due BETWEEN ? AND ? ORDER BY due", (lo, hi)):
        r = store.get_file(d["id"])
        if not r:
            continue
        v = store.verticals(r)
        if v.get("paid"):
            continue
        rule_amt = next((m for m in v.get("money", []) if m.get("source") == "rule"), None)
        money = None  # an amount only on a payment date, never the file's first number on every date it mentions
        if rule_amt and PAY_LABEL.search(d["what"] or ""):
            money = f"{rule_amt['amount']:.2f} EUR".replace(".", ",")
        refs = v.get("reference_ids", [])[:3]
        days_left = (dt.date.fromisoformat(d["due"]) - today).days
        if days_left < 0 and memory.superseded(d["id"], r["doc_date"], today):
            continue  # an old due date of a matter that has a newer letter with an open date (reminder after the bill)
        linked_ids = {x["dst"] for x in store.q("SELECT dst FROM links WHERE src=?", (d["id"],))}
        keys = [(d["due"], ingest.norm_id(x)) for x in refs if len(ingest.norm_id(x)) >= 5] + \
               [(d["due"], re.sub(r"\W+", "", (d["what"] or "").lower())[:30])] + [(d["due"], "file:" + d["id"])]
        dup = next((seen[k] for k in keys if k in seen), None) or \
            next((seen[(d["due"], "file:" + x)] for x in linked_ids if (d["due"], "file:" + x) in seen), None)
        if dup:
            if d["id"] != dup["id"] and d["id"] not in [a["id"] for a in dup["also"]]:
                dup["also"].append({"id": d["id"], "title": r["title"]})
            continue
        e = {"date": d["due"], "label": d["what"], "who": d["who"], "id": d["id"], "urgency": v.get("urgency"),
             "money": money or None, "refs": refs, "item": search.card(r), "also": [],
             "days_left": days_left}
        for k in keys:
            seen[k] = e
        out.append(e)
    return out


PAY_LABEL = re.compile(r"(?i)pay|zahl|überweis|betrag|bill\b|fee\b|invoice|balance|amount|rechnung|mahnung|beitrag|miete|rent")

DUE_Q = re.compile(r"(?i)\b(pay|paying|zahlen|bezahlen|überweisen|due|fällig|overdue|überfällig|deadlines?|fristen?|"
                   r"what do i (?:have|need) to do|was muss ich|to-?dos?|before christmas|vor weihnachten|bis weihnachten|"
                   r"this week|next week|diese woche|nächste woche|this month|diesen monat|next \d+ (?:days|weeks)|"
                   r"nächsten \d+ (?:tage|wochen))\b")


SYNTH_Q = re.compile(r"(?i)\b(summar\w*|zusammenfass\w*|everything about|all about|alles (?:über|zu)|what'?s going on|"
                     r"was ist los|explain|erklär\w*|überblick|overview of|status of|wie steht)\b")  # a case question, not a due list
PAST_Q = re.compile(r"(?i)\b(did i|have i|habe ich|hab ich|was it|wurde|already|schon)\b")  # "did I pay X?" is a lookup


def due_window(question: str, today: dt.date) -> int:
    """How many days ahead a due-question looks: 'before Christmas' -> to 24.12, 'this month' -> month end, 'next 2 weeks'."""
    q = question.lower()
    if re.search(r"christmas|weihnachten", q):
        xmas = dt.date(today.year, 12, 24)
        return max(1, (xmas - today).days if xmas >= today else 14)
    if m := re.search(r"next (\d+) (day|week)|nächsten (\d+) (tag|woche)", q):
        n = int(m.group(1) or m.group(3))
        return n * (7 if (m.group(2) or m.group(4)).startswith(("week", "woche")) else 1)
    if re.search(r"this week|diese woche", q):
        return 7 - today.weekday()
    if re.search(r"next week|nächste woche", q):
        return 14 - today.weekday()
    if re.search(r"this month|diesen monat", q):
        nxt = (today.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
        return (nxt - today).days
    return 30


@router.get("/due-soon")
def due_soon(days: int = 14, overdue_days: int = 60, today: str | None = None, advice: bool = False) -> dict:
    """What needs doing: open deadlines grouped. advice=1 adds up to 6 short tips from the chat model (~5 s)."""
    t = dt.date.fromisoformat(today) if today else dt.date.today()
    evs = _open_deadlines(t, max(1, min(days, 365)), max(0, overdue_days))
    groups = {"overdue": [], "today": [], "next_7_days": [], "later": []}
    for e in evs:
        k = "overdue" if e["days_left"] < 0 else "today" if e["days_left"] == 0 else "next_7_days" if e["days_left"] <= 7 else "later"
        groups[k].append(e)
    out = {"today": t.isoformat(), "days": days, "counts": {k: len(v) for k, v in groups.items()}, "groups": groups}
    if advice and evs:
        # money is per file, not per deadline: leave it out, or the model pins a file's amount on every deadline in it
        lines = [f"- {e['date']}: {e['label']} (from: {e['item']['title']})" for e in evs[:20]]
        prompt = (f"Today is {t.isoformat()}. These are my open deadlines from my own files:\n" + "\n".join(lines) +
                  "\nGive me at most 6 short bullet points: what to do first and why. Only use the facts above.")
        try:
            content, _, _ = extract.chat(config.CHAT_URL, [{"role": "user", "content": prompt}], 400)
            out["advice"] = content.strip()
        except Exception as e:  # advice is a bonus: never fail the list over it
            out["advice_error"] = str(e)[:200]
    return out


def _ics_text(s: str) -> str:
    return re.sub(r"([,;\\])", r"\\\1", s or "").replace("\n", "\\n")


@router.get("/deadlines.ics")
def deadlines_ics() -> Response:
    """Subscribe in Calendar: File > New Calendar Subscription > <base>/deadlines.ics. All-day events, open deadlines only."""
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Papierkram//deadlines//DE", "CALSCALE:GREGORIAN",
             "X-WR-CALNAME:Papierkram deadlines"]
    for i, d in enumerate(store.q("SELECT id, due, what, who FROM deadlines WHERE done=0 ORDER BY due")):
        r = store.get_file(d["id"])
        if not r or not re.match(r"^\d{4}-\d{2}-\d{2}$", d["due"] or ""):
            continue
        day = d["due"].replace("-", "")
        nxt = (dt.date.fromisoformat(d["due"]) + dt.timedelta(days=1)).strftime("%Y%m%d")
        lines += ["BEGIN:VEVENT", f"UID:{d['id']}-{day}-{i}@papierkram", f"DTSTAMP:{stamp}",
                  f"DTSTART;VALUE=DATE:{day}", f"DTEND;VALUE=DATE:{nxt}",
                  f"SUMMARY:{_ics_text(d['what'] or 'Deadline')} ({_ics_text(r['title'] or r['name'])})",
                  f"DESCRIPTION:{_ics_text((r['summary'] or '')[:300])}\\nFile: {d['id']}", "END:VEVENT"]
    lines.append("END:VCALENDAR")
    return Response("\r\n".join(lines) + "\r\n", media_type="text/calendar; charset=utf-8",
                    headers={"Content-Disposition": 'inline; filename="papierkram-deadlines.ics"'})


# ---------------------------------------------------------------- answers
# Fable review 11 Dec: dates and sums never worked out by the model, the two sides of a dispute kept apart, and the
# language rule LAST, in the user turn (first, next to German file text, an English question got a German answer).
ASK_SYSTEM = ("You are Papierkram, a private assistant for the user's own files. Answer only from the files below. "
              "Be short and concrete: dates, amounts, names, what to do. Copy dates from the \"Dates to act on\" lines and never work out a date or a sum yourself. "
              "Say who writes, says or wants each thing (the \"from\" of its file) and keep the two sides of a dispute apart. "
              "Name the file you used by its title. If the files don't say it, say you can't find it.")
ASK_TAIL = "\n(Answer in the language of the question, in at most 8 short lines.)"


def _sum_line(evs: list[dict]) -> str:
    """The total of the amounts in a due list, added by code (the 4B wrote 8.928,14 for amounts that add up to 9.028,22)."""
    vals = []
    for e in evs:
        m = re.search(r"\d[\d.]*,\d{2}|\d+(?:\.\d{2})?", e.get("money") or "")
        if m:
            s = m.group(0)
            vals.append(float(s.replace(".", "").replace(",", ".")) if "," in s else float(s))
    if len(vals) < 2:
        return ""
    total = f"{sum(vals):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"\nSum of the {len(vals)} amounts (added by code, copy it): {total} EUR"


class AskIn(BaseModel):
    question: str = Field(..., min_length=1)
    ids: list[str] | None = Field(None, description="answer from these files; omitted = search first")
    stream: bool = False
    max_tokens: int = Field(500, ge=32, le=2000)


@router.post("/ask")
async def ask(body: AskIn):
    """One call from question to answer, without the Next chat route: search (unless ids), read the top files, answer.
    stream=true returns the model's OpenAI-style SSE stream; the sources come first as `event: sources`."""
    ids = body.ids
    found = None
    if not ids and DUE_Q.search(body.question) and not PAST_Q.search(body.question) and not SYNTH_Q.search(body.question):
        # "what do I have to pay / what's due / anything overdue": the answer is the due list, not a search
        # (Fable review §2.2: search handed the model two voice memos instead of the five bills)
        today = dt.date.today()
        evs = await asyncio.to_thread(_open_deadlines, today, due_window(body.question, today), 60)
        lines = [f"- {e['date']} ({'overdue by ' + str(-e['days_left']) + ' days' if e['days_left'] < 0 else 'in ' + str(e['days_left']) + ' days'}): "
                 f"{e['label']}" + (f" | amount: {e['money']}" if e['money'] else "") + f" | file: {e['item']['title']}" +
                 (f" (also in: {', '.join(a['title'] for a in e['also'])})" if e['also'] else "") for e in evs[:20]]
        sources = [e["item"] for e in evs[:8]]
        msgs = [{"role": "system", "content": ASK_SYSTEM},
                {"role": "user", "content": f"Today is {today.isoformat()}. My open deadlines, from my own files "
                 f"(dates and amounts were checked against the text):\n" + ("\n".join(lines) or "(none)") +
                 _sum_line(evs[:20]) + f"\n\nQuestion: {body.question}{ASK_TAIL}"}]
        return await _answer(body, msgs, sources, {"mode": "due", "reason": f"{len(evs)} open deadlines"})
    if not ids:
        found = await asyncio.to_thread(search.search, body.question, None, None, None, None, 5)
        ids = [r["id"] for r in found["results"][:3]]
    ctx = await asyncio.to_thread(understand.context, ids, body.question) if ids else {"files": []}
    sources = [f["card"] for f in ctx["files"]]
    shown = [f["id"] for f in ctx["files"]]

    def doc(f: dict) -> str:  # one file: who it is from, the checked dates, the text, the linked files with their reason
        fa = f["facts"]
        head = f"## \"{f['title']}\": {f['kind']}, {f['category']}, {f.get('doc_date') or 'no date'}" + (f", from {fa['sender']}" if fa.get("sender") else "")
        dates = ("Dates to act on (checked): " + "; ".join(f"{d.get('date')} {d.get('what', '')}" for d in fa["deadlines"])) if fa.get("deadlines") else ""
        label = ("Transcript of a recording (speech recognition, speakers not marked)" if f["kind"] in ("audio", "video")
                 else "Full text" if f["text_is_whole"] else "Most relevant passages")
        rel = [r for r in f.get("related", []) if r.get("why") and r["id"] not in shown][:3]
        linked = ("Linked files:\n" + "\n".join(f"- \"{r['title']}\" ({r['why']})" + (f": \"{r['passage'][:220]}\"" if r.get("passage") else "")
                                               for r in rel)) if rel else ""
        return "\n".join(x for x in (head, dates, f"{label}:\n<<<\n{f['text'][:3000].strip()}\n>>>", linked) if x)
    docs = "\n\n".join(doc(f) for f in ctx["files"])
    msgs = [{"role": "system", "content": ASK_SYSTEM},
            {"role": "user", "content": f"Files:\n{docs or '(no matching files)'}\n\nQuestion: {body.question}{ASK_TAIL}"}]
    return await _answer(body, msgs, sources, {"mode": found["mode"], "reason": found["reason"]} if found else None)


async def _answer(body, msgs: list[dict], sources: list[dict], how: dict | None):
    payload = {"messages": msgs, "max_tokens": body.max_tokens, "temperature": 0.2,
               "chat_template_kwargs": {"enable_thinking": False}}
    if body.stream:
        async def gen():
            yield f"event: sources\ndata: {json.dumps(sources, ensure_ascii=False)}\n\n"
            async with httpx.AsyncClient(timeout=None) as c:
                async with c.stream("POST", f"{config.CHAT_URL}/v1/chat/completions", json={**payload, "stream": True}) as r:
                    async for line in r.aiter_lines():
                        if line:
                            yield line + "\n\n"
        return StreamingResponse(gen(), media_type="text/event-stream")
    async with httpx.AsyncClient(timeout=None) as c:
        r = await c.post(f"{config.CHAT_URL}/v1/chat/completions", json=payload)
    if r.status_code != 200:
        raise HTTPException(502, f"chat model: {r.text[:200]}")
    d = r.json()
    return {"question": body.question, "answer": d["choices"][0]["message"]["content"].strip(), "sources": sources,
            "search": how,
            "tokens_per_s": round(d.get("timings", {}).get("predicted_per_second", 0), 1)}


@router.post("/describe")
async def describe(file: UploadFile = File(...)) -> dict:
    """Image -> the vision model's reading of it (text, layout, what it is). Nothing is filed: use /ingest to keep it."""
    data = await file.read()
    kind, _ = media.detect_kind(file.filename or "image", file.content_type)
    if kind != "image":
        raise HTTPException(415, "describe takes an image; for PDFs use /ocr or /ingest")
    jpeg, w, h = await asyncio.to_thread(media.image_for_model, data)
    text, info = await asyncio.to_thread(extract.vision_transcribe, jpeg)
    return {"text": text, "width": w, "height": h, "info": info}


# ---------------------------------------------------------------- export
@router.get("/export")
def export(ids: str = Query(..., description="comma-separated item ids, at most 200")) -> Response:
    """A ZIP with each original under its filed path, its digest, and index.json (cards)."""
    want = [i.strip() for i in ids.split(",") if i.strip()][:200]
    buf, cards = io.BytesIO(), []
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for i in want:
            r = store.get_file(i)
            if not r:
                continue
            cards.append(search.card(r))
            for rel in (r["path"], r["digest_path"]):
                if rel and ingest.abspath(rel).exists():
                    z.write(ingest.abspath(rel), rel)
        z.writestr("index.json", json.dumps(cards, ensure_ascii=False, indent=1))
    if not cards:
        raise HTTPException(404, "none of these ids exist")
    return Response(buf.getvalue(), media_type="application/zip",
                    headers={"Content-Disposition": f'attachment; filename="papierkram-export-{dt.date.today()}.zip"'})
