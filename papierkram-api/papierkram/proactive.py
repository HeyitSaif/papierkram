"""Real proactive cards, made by code (V2_PLAN.md §3 steps 3-6). No model: the dates and amounts come from the rules
pass, the connections from memory.py, and every number on a card is one the files contain.

    after_ingest(id)  build or refresh the cards of the new file, of the files linked to it, and every open card
                      (a bank statement arriving updates the payment card; a payslip arriving ticks the checklist)
    rebuild_all()     the same for the whole brain (start-up, POST /drafts/rebuild)

Cards (DraftCard, API_GUIDE.md §4d):
  pay-invoice            amount due + date + a payment request in the text, not paid -> payee, IBAN, amount, reference;
                         checks: IBAN checksum, parts add up, no booking in a linked bank statement, due in the future
  appointment-checklist  "Termin: <date>, <time>" + a list of documents to bring -> each document: have (the file),
                         partial ("1 of 3"), bring (originals such as a passport) or missing
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import logging
import re
import threading

from . import drafts, memory, rules, store

log = logging.getLogger("papierkram.proactive")
_lock = threading.Lock()
UML = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss", "Ä": "ae", "Ö": "oe", "Ü": "ue"})
PAY_WORDS = re.compile(r"(?i)überweisen|zahlen sie|zahlung|zahlbar|offener betrag|rechnungsbetrag|bitte (?:zahlen|begleichen)|"
                       r"mahnung|zahlungserinnerung|amount due|please pay|payment due")
STATEMENT = re.compile(r"(?i)kontoauszug|account statement|umsatzübersicht")
WEEKDAYS = ["montag", "dienstag", "mittwoch", "donnerstag", "freitag", "samstag", "sonntag"]


def _eur(a: float) -> str:
    return f"{a:,.2f}".replace(",", " ").replace(".", ",").replace(" ", ".")


def _plain(s: str) -> str:
    return re.sub(r"[^a-z0-9 ]+", " ", (s or "").translate(UML).lower())


def _open_due(item_id: str, today: dt.date) -> list[dict]:
    return [dict(r) for r in store.q("SELECT due, what FROM deadlines WHERE id=? AND done=0 AND due>=? ORDER BY due",
                                     (item_id, (today - dt.timedelta(days=60)).isoformat()))]


def _sources(item_id: str, title: str, quote: str | None, why: str, n_linked: int = 2) -> list[dict]:
    out = [{"item_id": item_id, "title": title, "why": why, **({"quote": quote} if quote else {})}]
    for lk in memory.linked(item_id, n_linked):
        out.append({"item_id": lk["id"], "title": lk["title"], "why": lk["why"], **({"quote": lk["passage"]} if lk["passage"] else {})})
    return out


# ---------------------------------------------------------------- pay-invoice
def _pay_card(f: dict, v: dict, today: dt.date) -> dict | None:
    text = f["full_text"] or ""
    rule_amt = next((m for m in v.get("money", []) if m.get("source") == "rule"), None)
    if not rule_amt or not PAY_WORDS.search(text) or v.get("paid") or STATEMENT.search(text[:300]):
        return None
    if memory.superseded(f["id"], f["doc_date"], today):
        return None  # a newer letter about the same reference number carries the open amount
    due_rows = _open_due(f["id"], today)
    if not due_rows:
        return None
    pay_row = next((d for d in due_rows if re.search(r"(?i)pay|zahl|überweis|betrag|payment", d["what"] or "")), due_rows[0])
    due = dt.date.fromisoformat(pay_row["due"])
    amount = float(rule_amt["amount"])
    p = rules.payment(text)
    payee = re.sub(r"(?i)\s*\((?:fiktive?\s+)?demo\)|\s*\(fiktiv\)", "", p.get("payee") or v.get("sender") or "the sender").strip()
    payee = re.split(r"\s+IBAN\b", payee)[0].strip()
    iban = p.get("iban")
    reference = p.get("purpose") or next(iter(v.get("reference_ids") or []), None)
    checks = []
    if iban:
        checks.append({"name": "iban_mod97", "ok": drafts.iban_ok(iban), **({} if drafts.iban_ok(iban) else {"note": "the IBAN fails its checksum: check it before paying"})})
    else:
        checks.append({"name": "iban_present", "ok": False, "note": "no IBAN in the letter: look up the payee's account"})
    # parts that add up to the amount due ("55,08 + 8,00 = 63,08")
    parts = sorted({float(rules._val(a or b)) for a, b in rules._CUR.findall(text)} - {amount})
    for i, a in enumerate(parts):
        for b in parts[i + 1:]:
            if abs(a + b - amount) < 0.005:
                checks.append({"name": "sum_matches", "ok": True, "note": f"{_eur(a)} + {_eur(b)} = {_eur(amount)}"})
                break
        else:
            continue
        break
    # a linked bank statement: is there a booking line with this amount or the payee and an amount?
    statement_note = None
    payee_words = [w for w in _plain(payee).split() if len(w) >= 6]
    for lk in memory.linked(f["id"], 8):
        s = store.get_file(lk["id"])
        if not s or not STATEMENT.search((s["full_text"] or "")[:300]) or (s["doc_date"] or "") < (f["doc_date"] or ""):
            continue
        booking = None
        for ln in (s["full_text"] or "").splitlines():
            has_amount = re.search(r"-?\d{1,3}(?:\.\d{3})*,\d{2}", ln)
            if has_amount and (_eur(amount) in ln or any(w in _plain(ln) for w in payee_words)):
                booking = ln.strip()
                break
        if booking:
            checks.append({"name": "not_paid", "ok": False, "note": f"possible payment in \"{s['title']}\": {booking[:80]}"})
        else:
            statement_note = f"No payment to {payee} in your statement \"{s['title']}\"."
            checks.append({"name": "not_paid", "ok": True, "note": statement_note})
        break
    overdue = due < today
    checks.append({"name": "due_in_future", "ok": not overdue, **({"note": f"overdue since {due:%d.%m.%Y}"} if overdue else {})})
    blocked = any(not c["ok"] for c in checks if c["name"] in ("iban_mod97", "not_paid"))
    strongest = next((lk for lk in memory.linked(f["id"], 3) if lk["why"].startswith("same reference")), None)
    why = f"\"{f['title']}\"" + (f" of {dt.date.fromisoformat(f['doc_date']):%d.%m.%Y}" if f.get("doc_date") else "") + "."
    if strongest:
        why += f" Linked to \"{strongest['title']}\" ({strongest['why'].split(';')[0]})."
    if statement_note:
        why += " " + statement_note
    _, amount_line = rules.main_amount(text)
    return {
        "draft_id": f"d_{f['id']}_pay", "item_id": f["id"], "case_id": None, "skill": "pay-invoice",
        "status": "blocked" if blocked else "ready",
        "title": f"Pay {_eur(amount)} € to {payee}", "why": why, "due": due.isoformat(),
        "urgency": "overdue" if overdue else "high" if (due - today).days <= 7 else "low",
        "slots": {"payee": payee, "iban": " ".join(iban[i:i + 4] for i in range(0, len(iban), 4)) if iban else None,
                  "amount": amount, "currency": "EUR", "reference": reference, "due": due.isoformat()},
        "body": None, "gloss": None, "checklist": None, "checks": checks,
        "sources": _sources(f["id"], f["title"], amount_line, "the payment request"),
        "outputs": ["copy", "ics"] + (["qr"] if iban and drafts.iban_ok(iban) else []),
    }


# ---------------------------------------------------------------- appointment-checklist
DOC_KEYS = {  # a document named in a list -> words that find it among the files' names and titles
    "krankenversicherung": ["mitgliedsbescheinigung", "krankenkasse", "health insurance", "membership"],
    "mietvertrag": ["mietvertrag", "wohnungsgeber", "lease"], "wohnungsgeber": ["wohnungsgeber", "mietvertrag"],
    "gehaltsabrechnung": ["gehaltsabrechnung", "entgeltabrechnung", "payslip", "lohnabrechnung"],
    "arbeitsvertrag": ["arbeitsvertrag", "employment"], "anmelde": ["anmeldebestaetigung", "anmeldung", "registration"],
    "meldebescheinigung": ["anmeldebestaetigung", "meldebescheinigung"], "steuer": ["steuer id", "steuer_id", "tax id"],
}
COUNT = {"zwei": 2, "drei": 3, "vier": 4, "two": 2, "three": 3, "four": 4, "2": 2, "3": 3, "4": 4, "6": 6, "sechs": 6}


def _find_docs(label: str, exclude: str) -> list[dict]:
    lab = _plain(label)
    keys = [w for k, ws in DOC_KEYS.items() if k in lab.replace(" ", "") for w in ws]
    if not keys:
        keys = [w[:9] for w in lab.split() if len(w) >= 8]
    found = []
    for f in store.q("SELECT id, name, title, doc_date FROM files WHERE status IN ('ready','needs_review') AND id<>?", (exclude,)):
        hay = _plain(f["name"].replace("_", " ")) + " " + _plain(f["title"])
        rank = next((i for i, k in enumerate(keys) if k in hay), None)
        if rank is not None:
            found.append({**dict(f), "rank": rank})
    found.sort(key=lambda x: x["doc_date"] or "", reverse=True)
    return sorted(found, key=lambda x: x["rank"])  # the most specific word first, then the newest


def _checklist_card(f: dict, v: dict, today: dt.date) -> dict | None:
    text = f["full_text"] or ""
    m = re.search(r"(?i)termin\s*:?\s*(?:([A-Za-z]+),\s*)?(\d{1,2})\.(\d{1,2})\.(\d{4}),?\s*(\d{1,2}[:.]\d{2})\s*uhr\s*,?\s*([^\n]*)", text)
    head = re.search(r"(?i)(bitte bringen sie[^\n]*|folgende unterlagen[^\n]*|please bring[^\n]*|required documents[^\n]*)\n", text)
    if not m or not head:
        return None
    when = dt.date(int(m.group(4)), int(m.group(3)), int(m.group(2)))
    if when < today:
        return None
    items = []
    for ln in text[head.end():].splitlines():
        mm = re.match(r"^\s*(?:\d{1,2}[.)]|[-•–])\s*(.+)$", ln)
        if not mm:
            if items:
                break
            continue
        items.append(mm.group(1).strip())
    if not items:
        return None
    checklist = []
    for label in items:
        lab = _plain(label)
        if re.search(r"\b(reisepass|passport|personalausweis)\b", lab):
            checklist.append({"label": label, "state": "bring", "note": "bring the original"})
            continue
        if re.search(r"(passfoto|passbild|lichtbild|photo)", lab):
            other = store.q1("""SELECT f.id, f.title, d.due FROM files f LEFT JOIN deadlines d ON d.id=f.id AND d.done=0
                                WHERE f.id<>? AND (f.full_text LIKE '%Passfoto%' OR f.full_text LIKE '%passport photo%')
                                ORDER BY d.due IS NULL, d.due LIMIT 1""", (f["id"],))
            note = "not in your brain"
            if other:
                note += f"; \"{other['title']}\" asks for one too" + (f" by {dt.date.fromisoformat(other['due']):%d.%m.}" if other["due"] else "")
            checklist.append({"label": label, "state": "missing", "note": note})
            continue
        docs = _find_docs(label, f["id"])
        need = next((COUNT[w] for w in lab.split() if w in COUNT), 1)
        if docs and len(docs) >= need:
            checklist.append({"label": label, "state": "have", "item_id": docs[0]["id"],
                              "note": docs[0]["title"] if need == 1 else f"{len(docs)} in your brain"})
        elif docs:
            checklist.append({"label": label, "state": "partial", "item_id": docs[0]["id"],
                              "note": f"{len(docs)} of {need} in your brain"})
        else:
            checklist.append({"label": label, "state": "missing", "note": "not in your brain"})
    have = sum(c["state"] == "have" for c in checklist)
    checks = [{"name": "due_in_future", "ok": True}]
    if m.group(1) and m.group(1).lower() in WEEKDAYS:
        ok = WEEKDAYS.index(m.group(1).lower()) == when.weekday()
        checks.append({"name": "weekday_matches", "ok": ok, **({} if ok else {"note": f"{m.group(1)} does not fit {when:%d.%m.%Y}"})})
    place = m.group(6).strip(" ,.")
    nxt = text[m.end():].lstrip("\n").split("\n", 1)[0].strip()
    if re.search(r"\d", nxt) and re.search(r"(?i)stra(ss|ß)e|str\.|ufer|platz|weg|allee|damm|\b\d{5}\b", nxt):
        place = f"{place}, {nxt}" if place else nxt
    fee = re.search(r"(?i)gebühr\s*:?\s*([\d.,]+\s*(?:euro|eur|€))", text)
    org = re.sub(r"\s*\((?:fiktive?\s+)?demo\)", "", v.get("sender") or "").strip() or "the office"
    missing = [c["label"] for c in checklist if c["state"] in ("missing", "partial")]
    why = (f"{org}: {when:%a %d.%m.%Y}, {m.group(5)}{', ' + place if place else ''}. "
           + (f"Still to get: {', '.join(missing)}. " if missing else "Everything is ready. ")
           + "Bring the originals." + (f" Fee {fee.group(1)}." if fee else ""))
    return {
        "draft_id": f"d_{f['id']}_checklist", "item_id": f["id"], "case_id": None, "skill": "appointment-checklist",
        "status": "ready", "title": f"Appointment {when:%d.%m.%Y}: {have} of {len(checklist)} documents ready",
        "why": why, "due": when.isoformat(),
        "urgency": "high" if (when - today).days <= 7 else "low",
        "slots": {"date": when.isoformat(), "time": m.group(5), "place": place or None, "organisation": org,
                  "fee": fee.group(1) if fee else None},
        "body": None, "gloss": None, "checklist": checklist, "checks": checks,
        "sources": [{"item_id": f["id"], "title": f["title"], "why": "the invitation", "quote": m.group(0).strip()[:160]}],
        "outputs": ["ics", "pdf"],
    }


# ---------------------------------------------------------------- driver
BUILDERS = (_pay_card, _checklist_card)


def _build(item_id: str, today: dt.date) -> int:
    f = store.get_file(item_id)
    if not f or f["status"] not in ("ready", "needs_review"):
        return 0
    f = dict(f)
    v = store.verticals(f)
    n = 0
    for b in BUILDERS:
        try:
            card = b(f, v, today)
        except Exception:
            log.exception("card %s for %s failed", b.__name__, item_id)
            continue
        if not card:
            continue
        h = hashlib.sha1(json.dumps(card, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        old = store.q1("SELECT inputs_hash FROM drafts WHERE draft_id=?", (card["draft_id"],))
        if old and old["inputs_hash"] == h:
            continue  # unchanged: no event
        drafts.save(card, inputs_hash=h)
        n += 1
    return n


def after_ingest(item_id: str, today: dt.date | None = None) -> int:
    today = today or dt.date.today()
    with _lock:
        ids = {item_id} | {lk["id"] for lk in memory.linked(item_id, 10)} | \
            {r["item_id"] for r in store.q("SELECT item_id FROM drafts WHERE status IN ('ready','blocked','stale')")}
        return sum(_build(i, today) for i in ids if i)


def rebuild_all(today: dt.date | None = None) -> int:
    today = today or dt.date.today()
    with _lock:
        return sum(_build(r["id"], today) for r in store.q("SELECT id FROM files WHERE status IN ('ready','needs_review')"))


def after_ingest_quietly(item_id: str) -> None:
    try:
        n = after_ingest(item_id)
        if n:
            log.info("cards: %d new or changed after %s", n, item_id)
    except Exception:  # cards are a bonus: never fail an ingest over them
        log.exception("cards after %s failed", item_id)


def startup() -> None:
    memory.rebuild_quietly()
    try:
        log.info("cards: %d built at start", rebuild_all())
    except Exception:
        log.exception("cards at start failed")
