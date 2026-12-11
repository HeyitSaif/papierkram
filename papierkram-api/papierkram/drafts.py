"""Proactive cards ("drafts", V2_PLAN.md): a due item with the work already done, waiting for one click.

    GET   /drafts?status=open|all&mock=1   cards, soonest first (mock=1: three fixed expat cards to build the UI against)
    GET   /drafts/{id}                     one card
    PATCH /drafts/{id}                     {body?, slots?}  the user's edit is kept (never overwritten by a later rewrite)
    POST  /drafts/{id}/approve             status approved; marks the file's deadline on that date done
    POST  /drafts/{id}/dismiss             status dismissed
    GET   /drafts/{id}/ics                 one calendar event for the card's due date
    POST  /drafts                          {item_id, skill?}  build the cards one file supports now
    GET   /drafts/{id}/epc                 GiroCode (EPC QR) text of a payment card
    GET   /drafts/{id}/letter              the letter of a reply-letter card as a .txt file
    GET   /drafts/{id}/print               a printable page (Print -> Save as PDF)
    GET   /items/{id}/memory               the file, its linked files (why + proof line), their open dates and cards
    POST  /drafts/mock/emit                sends the three mock cards as SSE `event: draft` (to test listeners)

Every new or changed card goes out on /events as a NAMED event: `event: draft` + `data: <DraftCard JSON>`.
The model proposes, buttons act: nothing here sends, pays or deletes anything.
"""
from __future__ import annotations

import json
import re
import uuid
from datetime import date

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel

from . import events, store

router = APIRouter(tags=["drafts"])
OPEN = ("ready", "blocked", "stale")
URGENCY_ORDER = {"overdue": 0, "high": 1, "low": 2, "none": 3}


# ---------------------------------------------------------------- IBAN helpers (also used by rules and checks)
def iban_ok(iban: str | None) -> bool:
    s = re.sub(r"\s+", "", (iban or "")).upper()
    if not re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]{10,30}", s):
        return False
    n = "".join(str(int(c, 36)) for c in s[4:] + s[:4])
    return int(n) % 97 == 1


def de_iban(blz: str, account: str) -> str:
    bban = blz + account.zfill(10)
    check = 98 - int("".join(str(int(c, 36)) for c in bban + "DE00")) % 97
    s = f"DE{check:02d}{bban}"
    return " ".join(s[i:i + 4] for i in range(0, len(s), 4))


# ---------------------------------------------------------------- storage
def _card(row) -> dict:
    c = json.loads(row["card_json"])
    c.update(draft_id=row["draft_id"], status=row["status"], updated_at=row["updated_at"])
    return c


def save(card: dict, inputs_hash: str | None = None) -> dict:
    """Insert or update a card (keyed by draft_id) and announce it. A card the user edited keeps their body and slots."""
    now = store.now_iso()
    card = {**card}
    card.setdefault("draft_id", "d_" + uuid.uuid4().hex[:8])
    card.setdefault("status", "ready")
    old = store.q1("SELECT * FROM drafts WHERE draft_id=?", (card["draft_id"],))
    if old and old["user_edited"]:
        prev = json.loads(old["card_json"])
        card["body"], card["slots"] = prev.get("body"), prev.get("slots")
    if old and old["status"] in ("approved", "dismissed"):
        card["status"] = old["status"]  # a re-run never reopens what the user closed
    card["updated_at"] = now
    store.x("INSERT OR REPLACE INTO drafts VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (card["draft_id"], card.get("item_id"), card.get("case_id"), card.get("skill"), card["status"], card.get("due"),
             inputs_hash, old["user_edited"] if old else 0, json.dumps(card, ensure_ascii=False),
             old["created_at"] if old else now, now))
    events.publish(card, name="draft")
    return card


def for_item(item_id: str) -> list[dict]:
    return [_card(r) for r in store.q("SELECT * FROM drafts WHERE item_id=?", (item_id,))]


def _sorted(cards: list[dict]) -> list[dict]:
    return sorted(cards, key=lambda c: (c.get("due") or "9999", URGENCY_ORDER.get(c.get("urgency") or "none", 3)))


def _get(draft_id: str):
    r = store.q1("SELECT * FROM drafts WHERE draft_id=?", (draft_id,))
    if not r:
        raise HTTPException(404, f"no draft {draft_id}")
    return r


# ---------------------------------------------------------------- mock cards (Tom Mathew, demo-data-expat; invented)
def _mock() -> list[dict]:
    t = "2026-12-11T15:00:00+0100"
    return [
        {"draft_id": "mock_pay", "item_id": "mock_f1", "case_id": "case_rundfunk", "skill": "pay-invoice", "status": "ready",
         "title": "Pay 63,08 € to the Beitragsservice", "why": "Reminder of 10.11 for Beitragsnummer 492 718 305, linked to your "
         "registration (same number). No payment to the Beitragsservice in your November statement.",
         "due": "2026-12-15", "urgency": "high",
         "slots": {"payee": "ARD ZDF Deutschlandradio Beitragsservice", "iban": de_iban("00000000", "1"), "amount": 63.08,
                   "currency": "EUR", "reference": "492 718 305", "purpose": "Beitragsnummer 492 718 305"},
         "body": None, "gloss": None, "checklist": None,
         "checks": [{"name": "iban_mod97", "ok": True}, {"name": "sum_matches", "ok": True, "note": "55,08 + 8,00 = 63,08"},
                    {"name": "not_paid", "ok": True, "note": "no booking to the Beitragsservice in the November statement"},
                    {"name": "due_in_future", "ok": True}],
         "sources": [{"item_id": "mock_f1", "title": "Beitragsservice reminder", "why": "the reminder",
                      "quote": "Bitte überweisen Sie den offenen Betrag von 63,08 Euro bis zum 15.12.2026"},
                     {"item_id": "mock_f2", "title": "Rundfunkbeitrag: Anmeldung Ihrer Wohnung", "why": "same Beitragsnummer 492 718 305"},
                     {"item_id": "mock_f3", "title": "Spreebank statement November 2026", "why": "no payment to the Beitragsservice"}],
         "outputs": ["copy", "qr", "ics"], "updated_at": t},
        {"draft_id": "mock_check", "item_id": "mock_f4", "case_id": "case_bluecard", "skill": "appointment-checklist",
         "status": "ready", "title": "Blue Card appointment: 4 of 7 documents ready",
         "why": "Appointment at the Landesamt für Einwanderung on 12.01.2027, 09:30, Raum 214.", "due": "2027-01-12",
         "urgency": "low", "slots": {"date": "2027-01-12", "time": "09:30", "place": "Raum 214"}, "body": None, "gloss": None,
         "checklist": [{"label": "Employment contract", "state": "have", "item_id": "mock_f5"},
                       {"label": "Registration (Anmeldung)", "state": "have", "item_id": "mock_f6"},
                       {"label": "Health insurance certificate", "state": "have", "item_id": "mock_f7"},
                       {"label": "Application form", "state": "have", "item_id": "mock_f8"},
                       {"label": "Last 3 payslips", "state": "partial", "item_id": "mock_f9", "note": "1 of 3 in your brain"},
                       {"label": "Passport", "state": "bring", "note": "bring the original"},
                       {"label": "Biometric photo", "state": "missing", "note": "the insurer wants one too"}],
         "checks": [{"name": "due_in_future", "ok": True}],
         "sources": [{"item_id": "mock_f4", "title": "Blue Card appointment invitation", "why": "the list of documents"}],
         "outputs": ["ics", "pdf"], "updated_at": t},
        {"draft_id": "mock_letter", "item_id": "mock_f10", "case_id": "case_insurer", "skill": "reply-letter", "status": "blocked",
         "title": "Send the requested documents to your health insurer", "why": "Letter asks for a payslip and a photo by 18.12 "
         "(Versichertennummer N184402917). The photo is not in your brain yet.", "due": "2026-12-18", "urgency": "high",
         "slots": {"recipient": "Krankenkasse Spree", "reference": "N184402917", "attachments": "Payslip November 2026"},
         "body": "Sehr geehrte Damen und Herren,\n\nanbei sende ich Ihnen die angeforderte Gehaltsabrechnung für November 2026 "
                 "(Versichertennummer N184402917). Das Passfoto reiche ich bis zum 18.12.2026 nach.\n\nMit freundlichen Grüßen\nTom Mathew",
         "gloss": "Dear Sir or Madam, attached is the payslip for November 2026 you asked for (insurance number N184402917). "
                  "I will send the passport photo by 18.12.2026. Kind regards, Tom Mathew",
         "checklist": [{"label": "Payslip November 2026", "state": "have", "item_id": "mock_f9"},
                       {"label": "Passport photo", "state": "missing"}],
         "checks": [{"name": "numbers_in_sources", "ok": True}, {"name": "attachments_complete", "ok": False,
                                                                 "note": "passport photo missing"}],
         "sources": [{"item_id": "mock_f10", "title": "Letter from Krankenkasse Spree", "why": "the request"}],
         "outputs": ["copy", "mailto", "pdf"], "updated_at": t},
    ]


# ---------------------------------------------------------------- routes
@router.get("/drafts")
def list_drafts(status: str = "open", mock: bool = False) -> dict:
    if mock:
        return {"drafts": _mock(), "mock": True}
    rows = store.q("SELECT * FROM drafts") if status == "all" else \
        store.q(f"SELECT * FROM drafts WHERE status IN ({','.join('?' * len(OPEN))})", OPEN) if status == "open" else \
        store.q("SELECT * FROM drafts WHERE status=?", (status,))
    return {"drafts": _sorted([_card(r) for r in rows]), "mock": False}


@router.post("/drafts/mock/emit")
def emit_mock() -> dict:
    for c in _mock():
        events.publish(c, name="draft")
    return {"emitted": 3}


@router.post("/drafts/rebuild")
def rebuild_drafts(today: str | None = None) -> dict:
    """Recompute links and every real card now (cards also refresh after each ingest). today=YYYY-MM-DD for demos."""
    import datetime as dt
    from . import memory, proactive
    memory.rebuild()
    n = proactive.rebuild_all(dt.date.fromisoformat(today) if today else None)
    return {"ok": True, "changed": n, **list_drafts("open")}


@router.get("/drafts/{draft_id}")
def get_draft(draft_id: str) -> dict:
    return _card(_get(draft_id))


class DraftPatch(BaseModel):
    body: str | None = None
    slots: dict | None = None


@router.patch("/drafts/{draft_id}")
def patch_draft(draft_id: str, p: DraftPatch) -> dict:
    r = _get(draft_id)
    c = _card(r)
    if p.body is not None:
        c["body"] = p.body
    if p.slots:
        c["slots"] = {**(c.get("slots") or {}), **p.slots}
    c["updated_at"] = store.now_iso()
    store.x("UPDATE drafts SET card_json=?, user_edited=1, updated_at=? WHERE draft_id=?",
            (json.dumps(c, ensure_ascii=False), c["updated_at"], draft_id))
    events.publish(c, name="draft")
    return c


def _set_status(draft_id: str, status: str) -> dict:
    r = _get(draft_id)
    now = store.now_iso()
    store.x("UPDATE drafts SET status=?, updated_at=? WHERE draft_id=?", (status, now, draft_id))
    c = {**_card(r), "status": status, "updated_at": now}
    if status == "approved" and c.get("due") and c.get("item_id"):
        store.x("UPDATE deadlines SET done=1 WHERE id=? AND due=?", (c["item_id"], c["due"]))
    events.publish(c, name="draft")
    return c


@router.post("/drafts/{draft_id}/approve")
def approve(draft_id: str) -> dict:
    return _set_status(draft_id, "approved")


@router.post("/drafts/{draft_id}/dismiss")
def dismiss(draft_id: str) -> dict:
    return _set_status(draft_id, "dismissed")


class DraftCreate(BaseModel):
    item_id: str
    skill: str | None = None


@router.post("/drafts")
def create_draft(body: DraftCreate) -> dict:
    """Build the cards one file supports now (all skills, or one). 422 when the file supports none."""
    from . import proactive
    if not store.get_file(body.item_id):
        raise HTTPException(404, "no such file")
    cards = proactive.build_for(body.item_id, body.skill)
    if not cards:
        raise HTTPException(422, "this file has nothing a card can do yet (no open payment, appointment list or request)")
    return {"drafts": cards}


@router.get("/items/{item_id}/memory")
def item_memory(item_id: str) -> dict:
    from . import proactive
    m = proactive.case_memory(item_id)
    if not m:
        raise HTTPException(404, "no such file")
    return m


@router.get("/drafts/{draft_id}/epc")
def draft_epc(draft_id: str) -> Response:
    """GiroCode / EPC QR text (EPC069-12 v002) for a payment card: render it as a QR code, a banking app reads it."""
    c = _card(_get(draft_id))
    s = c.get("slots") or {}
    iban = re.sub(r"\s", "", s.get("iban") or "")
    if c.get("skill") != "pay-invoice" or not iban_ok(iban) or not s.get("amount"):
        raise HTTPException(422, "only a payment card with a valid IBAN and an amount has a GiroCode")
    txt = "\n".join(["BCD", "002", "1", "SCT", "", (s.get("payee") or "")[:70], iban, f"EUR{float(s['amount']):.2f}",
                     "", "", (s.get("reference") or "")[:140], ""])
    return Response(txt, media_type="text/plain; charset=utf-8")


@router.get("/drafts/{draft_id}/letter")
def draft_letter(draft_id: str) -> Response:
    c = _card(_get(draft_id))
    if not c.get("body"):
        raise HTTPException(422, "this card has no letter")
    return Response(c["body"], media_type="text/plain; charset=utf-8",
                    headers={"content-disposition": f'attachment; filename="{draft_id}.txt"'})


@router.get("/drafts/{draft_id}/print")
def draft_print(draft_id: str) -> Response:
    """A printable page for a card (browser: Print -> Save as PDF). Letters print as the letter alone."""
    import html
    c = _card(_get(draft_id))
    e = html.escape
    if c.get("body"):
        main = f"<pre class='letter'>{e(c['body'])}</pre>"
    else:
        rows = "".join(f"<tr><th>{e(str(k))}</th><td>{e(str(val))}</td></tr>" for k, val in (c.get("slots") or {}).items() if val)
        marks = {"have": "✓", "partial": "◐", "bring": "☐ bring", "missing": "✗"}
        lst = "".join(f"<li><b>{e(marks.get(x.get('state'), ''))}</b> {e(x['label'])} <span>{e(x.get('note') or '')}</span></li>"
                      for x in c.get("checklist") or [])
        main = (f"<h1>{e(c.get('title') or '')}</h1><p>{e(c.get('why') or '')}</p><table>{rows}</table>" +
                (f"<ul>{lst}</ul>" if lst else ""))
    page = ("<!doctype html><meta charset='utf-8'><title>" + e(c.get("title") or "Papierkram") + "</title><style>"
            "body{font:14px/1.5 -apple-system,Helvetica,Arial,sans-serif;max-width:720px;margin:40px auto;color:#111}"
            "pre.letter{font:13px/1.6 Georgia,serif;white-space:pre-wrap}th{text-align:left;padding-right:16px;color:#555}"
            "li{list-style:none;margin:4px 0}li span{color:#666}@media print{.np{display:none}}</style>"
            "<p class='np'><button onclick='print()'>Print / save as PDF</button></p>" + main)
    return Response(page, media_type="text/html; charset=utf-8")


@router.get("/drafts/{draft_id}/ics")
def draft_ics(draft_id: str) -> Response:
    c = _card(_get(draft_id))
    if not c.get("due"):
        raise HTTPException(422, "this card has no date")
    d = date.fromisoformat(c["due"]).strftime("%Y%m%d")
    esc = lambda s: re.sub(r"([,;\\])", r"\\\1", (s or "").replace("\n", " "))  # noqa: E731
    ics = ("BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//Papierkram//drafts//EN\r\nBEGIN:VEVENT\r\n"
           f"UID:{draft_id}@papierkram\r\nDTSTAMP:{date.today().strftime('%Y%m%d')}T000000Z\r\n"
           f"DTSTART;VALUE=DATE:{d}\r\nSUMMARY:{esc(c.get('title'))}\r\nDESCRIPTION:{esc(c.get('why'))}\r\n"
           "BEGIN:VALARM\r\nTRIGGER:-P3D\r\nACTION:DISPLAY\r\nDESCRIPTION:Papierkram\r\nEND:VALARM\r\n"
           "END:VEVENT\r\nEND:VCALENDAR\r\n")
    return Response(ics, media_type="text/calendar",
                    headers={"content-disposition": f'attachment; filename="{draft_id}.ics"'})
