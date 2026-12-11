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

from . import drafts, events, memory, rules, skills, store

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
        "outputs": ["copy", "ics"] + (["epc"] if iban and drafts.iban_ok(iban) else []),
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
        "outputs": ["ics", "print"],
    }


# ---------------------------------------------------------------- reply-letter
REQUEST = re.compile(r"(?i)benötigen wir|bitte senden sie|bitte (?:schicken|übersenden|reichen) sie|reichen sie\b.{0,60}\bein\b|"
                     r"fordern wir\b.{0,40}\ban|please send")
REQ_DOCS = [  # (words in the request, German name for the letter, English name, words that find the file)
    (r"gehaltsabrechnung|arbeitsentgelt|lohnabrechnung|einkommensnachweis|verdienstbescheinigung",
     "aktuelle Gehaltsabrechnung", "your latest payslip", "gehaltsabrechnung"),
    (r"passfoto|passbild|lichtbild", "Passfoto", "a passport photo", "passfoto"),
    (r"mietvertrag|wohnungsgeberbest", "Wohnungsgeberbestätigung", "the landlord's confirmation", "wohnungsgeber"),
    (r"meldebescheinigung|anmeldebest", "Anmeldebestätigung", "your registration certificate", "anmeldebestaetigung"),
    (r"arbeitsvertrag", "Arbeitsvertrag", "your employment contract", "arbeitsvertrag"),
    (r"entlassbrief|entlassungsbericht", "Entlassbrief", "the discharge letter", "entlassbrief"),
    (r"laborbefund|befund", "Laborbefund", "the lab report", "laborbefund"),
    (r"überweisung(?:sschein)?\b(?!.{0,20}euro)", "Überweisungsschein", "the referral", "ueberweisung"),
    (r"kontoauszug", "Kontoauszug", "your bank statement", "kontoauszug"),
]
REF = re.compile(r"(?i)\b(Versichertennummer|Mitgliedsnummer|Beitragsnummer|Kundennummer|Aktenzeichen|Vorgangsnummer|"
                 r"Steuernummer|Vertragsnummer|Az\.|Ihr Zeichen|Unser Zeichen)\s*:?\s*([A-Z0-9][A-Za-z0-9./ -]{3,30}?)(?=\s+Datum\b|\s*$)", re.M)
ADDRESSEE = re.compile(r"^(?:Frau|Herrn?|Mr\.?|Ms\.?)\s+([^,\n]+),\s*([^\n]+\d{5}\s+\S+)", re.M)
LETTER_DEFAULT = ("{from}\n{from_address}\n\n{to}\n{to_address}\n\n{city}, {today}\n\n{reference_label}: {reference}\n"
                  "{subject} – Ihr Schreiben vom {their_date}\n\nSehr geehrte Damen und Herren,\n\nwie in Ihrem Schreiben "
                  "vom {their_date} erbeten, sende ich Ihnen anbei die angeforderten Unterlagen:\n\n{enclosure_list}\n\n"
                  "Mit freundlichen Grüßen\n\n\n{from}\n")


def _clean_org(s: str) -> str:
    return re.sub(r"(?i)\s*\((?:fiktive?\s*)?(?:demo)?\)", "", s or "").strip()


def _letter_card(f: dict, v: dict, today: dt.date) -> dict | None:
    text = f["full_text"] or ""
    req = REQUEST.search(text)
    if not req:
        return None
    due_rows = _open_due(f["id"], today)
    due = next((dt.date.fromisoformat(d["due"]) for d in due_rows if d["due"] >= today.isoformat()), None)
    if not due:
        return None
    asked = text[max(0, req.start() - 40):]
    asked = asked[:asked.find("Bitte senden") + 400 if "Bitte senden" in asked else 600]
    items, seen = [], set()
    for rx, de, en, key in REQ_DOCS:
        if re.search(rx, asked, re.I) and de not in seen:
            seen.add(de)
            docs = _find_docs(key, f["id"])
            items.append({"label": de, "en": en, "state": "have" if docs else "missing",
                          **({"item_id": docs[0]["id"], "note": docs[0]["title"]} if docs else {"note": "not in your brain"})})
    if not items:
        return None
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    org = _clean_org(lines[0]) if lines else (v.get("sender") or "")
    org_addr = next((ln for ln in lines[1:4] if re.search(r"\b\d{5}\b", ln) and not ADDRESSEE.match(ln)), "")
    who = ADDRESSEE.search(text)
    name, addr = (who.group(1).strip(), who.group(2).strip()) if who else ("", "")
    city = (re.search(r"\d{5}\s+(\S+)", addr) or re.search(r"\d{5}\s+(\S+)", org_addr) or [None, ""])[1]
    ref = next((m for m in REF.finditer(text) if re.search(r"\d", m.group(2))), None)  # not "Aktenzeichen sind erfunden"
    ref_label, ref_val = (ref.group(1), ref.group(2).strip()) if ref else ("Ihr Zeichen", "")
    after_ref = text[ref.end():] if ref else text
    subject = next((ln.strip() for ln in after_ref.splitlines()
                    if 3 < len(ln.strip()) < 60 and not re.search(r"[\d:.,]", ln) and not ln.strip().startswith("Für")
                    and not REQUEST.search(ln)),
                   "Ihre Anfrage")
    own = re.search(r"(?m)^\s*[A-ZÄÖÜ][a-zäöüß-]+,\s*(\d{1,2}\.\d{1,2}\.\d{4})\s*$", text)  # "Berlin, 01.12.2026"
    their = own.group(1) if own else dt.date.fromisoformat(f["doc_date"]).strftime("%d.%m.%Y") if f.get("doc_date") else "–"
    # a missing document is promised, not claimed as enclosed ("wird nachgereicht"), so the letter stays true either way
    enclosure_list = "\n".join(f"- {x['label']}" + (" (wird nachgereicht)" if x["state"] == "missing" else "") for x in items)
    slots = {"to": org, "to_address": org_addr, "from": name, "from_address": addr, "city": city or "",
             "reference_label": ref_label, "reference": ref_val, "their_date": their, "subject": subject,
             "today": today.strftime("%d.%m.%Y"), "enclosures": [x["label"] for x in items]}
    tpl = skills.template("reply-letter", LETTER_DEFAULT)
    body = tpl
    for k, val in {**slots, "enclosure_list": enclosure_list}.items():
        body = body.replace("{" + k + "}", val if isinstance(val, str) else ", ".join(val))
    body = re.sub(r"\n{3,}", "\n\n", body.replace("\n\n\n\n", "\n\n\n")).strip() + "\n"
    missing = [x for x in items if x["state"] == "missing"]
    checks = [{"name": "reference_present", "ok": bool(ref_val), **({} if ref_val else {"note": "no reference number found"})},
              {"name": "enclosures_found", "ok": not missing,
               **({"note": "missing: " + ", ".join(x["en"] for x in missing)} if missing else {})},
              {"name": "due_in_future", "ok": due >= today}]
    other = None
    for x in missing:  # does another card or letter need the same thing? (the photo for the Blue Card too)
        o = store.q1("""SELECT f.title FROM files f JOIN deadlines d ON d.id=f.id AND d.done=0 AND d.due>=?
                        WHERE f.id<>? AND f.full_text LIKE ? ORDER BY d.due LIMIT 1""",
                     (today.isoformat(), f["id"], f"%{x['label'][:8]}%"))
        if o:
            other = f"\"{o['title']}\" needs {x['en']} too."
    gloss = (f"A cover letter to {org}" + (f" quoting your {ref_label} {ref_val}" if ref_val else "") + ": you send " + ", ".join(x["en"] for x in items) +
             f", as they asked on {their}. Send it by {due:%d.%m.%Y}" + (" by post or in their app." if re.search(r"(?i)\bapp\b", text) else "."))
    why = (f"{org} asked on {their} for " + ", ".join(x["en"] for x in items) + f" by {due:%d.%m.%Y}. " +
           (f"Still missing: {', '.join(x['en'] for x in missing)}. " if missing else "Everything is in your brain. ") +
           (other or ""))
    return {
        "draft_id": f"d_{f['id']}_letter", "item_id": f["id"], "case_id": None, "skill": "reply-letter",
        "status": "blocked" if missing else "ready",
        "title": f"Letter to {org}: send " + " and ".join(re.sub(r"^(your|a|the) ", "", x["en"]) for x in items),
        "why": why.strip(), "due": due.isoformat(), "urgency": "high" if (due - today).days <= 7 else "low",
        "slots": slots, "body": body, "gloss": gloss, "checklist": items, "checks": checks,
        "sources": [{"item_id": f["id"], "title": f["title"], "why": "the request", "quote": req.group(0) + text[req.end():req.end() + 100].split("\n")[0]}] +
                   [{"item_id": x["item_id"], "title": x["note"], "why": f"enclosure: {x['label']}"} for x in items if x.get("item_id")],
        "outputs": ["copy", "print", "txt"],
    }


# ---------------------------------------------------------------- driver
BUILDERS = {"pay-invoice": _pay_card, "appointment-checklist": _checklist_card, "reply-letter": _letter_card}
SUFFIX = {"pay-invoice": "pay", "appointment-checklist": "checklist", "reply-letter": "letter"}  # draft_id = d_<item>_<suffix>


def _build(item_id: str, today: dt.date, only: str | None = None) -> int:
    f = store.get_file(item_id)
    if not f or f["status"] not in ("ready", "needs_review"):
        return 0
    f = dict(f)
    v = store.verticals(f)
    n = 0
    for name, b in BUILDERS.items():
        if not skills.enabled(name) or (only and name != only):
            continue
        try:
            card = b(f, v, today)
        except Exception:
            log.exception("card %s for %s failed", b.__name__, item_id)
            continue
        if not card:
            old = store.q1("SELECT draft_id, status, user_edited FROM drafts WHERE draft_id=?", (f"d_{item_id}_{SUFFIX[name]}",))
            if old and old["status"] in ("ready", "blocked"):
                if old["user_edited"]:
                    store.x("UPDATE drafts SET status='stale', updated_at=? WHERE draft_id=?", (store.now_iso(), old["draft_id"]))
                else:
                    store.x("DELETE FROM drafts WHERE draft_id=?", (old["draft_id"],))  # e.g. superseded by a reminder
                events.publish({"draft_id": old["draft_id"], "item_id": item_id, "status": "stale"}, name="draft")
                n += 1
            continue
        h = hashlib.sha1(json.dumps(card, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        old = store.q1("SELECT inputs_hash FROM drafts WHERE draft_id=?", (card["draft_id"],))
        if old and old["inputs_hash"] == h:
            continue  # unchanged: no event
        drafts.save(card, inputs_hash=h)
        n += 1
    return n


def build_for(item_id: str, skill: str | None = None, today: dt.date | None = None) -> list[dict]:
    """POST /drafts and the chat's manage_draft create: the cards one file supports now (optionally one skill)."""
    today = today or dt.date.today()
    with _lock:
        _build(item_id, today, skill)
    return [c for c in drafts.for_item(item_id) if not skill or c["skill"] == skill]


def case_memory(item_id: str, today: dt.date | None = None) -> dict:
    """Everything the brain knows around one file: the file, its linked files with the reason and proof line,
    the open dates of all of them, and their cards. GET /items/{id}/memory and the chat's get_case_memory."""
    from . import search
    today = today or dt.date.today()
    f = store.get_file(item_id)
    if not f:
        return {}
    linked = memory.linked(item_id, 8)
    ids = [item_id] + [x["id"] for x in linked]
    marks = ",".join("?" * len(ids))
    dues = [{"id": d["id"], "date": d["due"], "what": d["what"], "days_left": (dt.date.fromisoformat(d["due"]) - today).days}
            for d in store.q(f"SELECT id, due, what FROM deadlines WHERE done=0 AND id IN ({marks}) ORDER BY due", tuple(ids))
            if d["due"] >= today.isoformat() or not memory.superseded(d["id"], (store.get_file(d["id"]) or {}).get("doc_date"), today)]
    cards = [c for i in ids for c in drafts.for_item(i) if c["status"] in drafts.OPEN]
    v = store.verticals(f)
    return {"item": search.card(f), "summary": f.get("summary"), "facts": {k: v.get(k) for k in ("sender", "reference_ids", "money", "paid") if v.get(k)},
            "linked": linked, "deadlines": dues, "cards": cards}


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


def backfill_rules(dry_run: bool = False) -> list[dict]:
    """Apply the rules pass to files read in before rules.py existed: fix their doc_date, deadlines and amount due
    without a model. Keeps a deadline's 'done' mark when the same date survives. Returns what changed."""
    changes = []
    for r in store.q("SELECT id, name, full_text, verticals_json FROM files WHERE status IN ('ready','needs_review')"):
        v = store.verticals(dict(r))
        if v.get("_rules") or not r["full_text"]:
            continue
        nv = rules.apply(v, r["full_text"], r["name"])
        nv["category"] = v.get("category")  # filed already: a new category would need the file moved
        before = sorted((d["due"], d["what"]) for d in store.q("SELECT due, what FROM deadlines WHERE id=?", (r["id"],)))
        after = sorted((d["date"], d.get("what", "")) for d in nv.get("deadlines") or [])
        changes.append({"id": r["id"], "name": r["name"], "before": before, "after": after,
                        "amount": next((m["amount"] for m in nv.get("money", []) if m.get("source") == "rule"), None)})
        if dry_run:
            continue
        done = {x["due"] for x in store.q("SELECT due FROM deadlines WHERE id=? AND done=1", (r["id"],))}
        stmts = [("UPDATE files SET verticals_json=?, doc_date=COALESCE(?, doc_date) WHERE id=?",
                  (json.dumps(nv, ensure_ascii=False), nv.get("doc_date"), r["id"])),
                 ("DELETE FROM deadlines WHERE id=?", (r["id"],))]
        stmts += [("INSERT INTO deadlines VALUES (?,?,?,?,?)", (r["id"], d["date"], d.get("what", ""), nv.get("sender"),
                                                                int(d["date"] in done))) for d in nv.get("deadlines") or []]
        store.tx(stmts)
    return changes


def startup() -> None:
    try:
        n = len(backfill_rules())
        if n:
            log.info("rules pass applied to %d older files", n)
    except Exception:
        log.exception("rules backfill failed")
    memory.rebuild_quietly()
    try:
        log.info("cards: %d built at start", rebuild_all())
    except Exception:
        log.exception("cards at start failed")
