"""Links and real cards without any model: invented files written straight into the test brain (conftest.py)."""
from __future__ import annotations

import datetime as dt
import json

from papierkram import drafts, memory, proactive, store

TODAY = dt.date(2026, 12, 11)
FILES = {
    "t_first": ("2026-10-05_beitrag_anmeldung.png", "2026-10-05", "Beitrag: Anmeldung",
                "Beitragsservice (Demo)\nBeitragsnummer: 492 718 305\nZahlungsweise: vierteljährlich, 55,08 Euro, "
                "fällig zur Mitte des Quartals.\nBitte zahlen Sie bis 15.10.2026.", [("2026-10-15", "First payment due")]),
    "t_reminder": ("2026-11-10_zahlungserinnerung.pdf", "2026-11-10", "Payment reminder",
                   "Beitragsservice (Demo)\nZahlungserinnerung\nBeitragsnummer: 492 718 305\nOffener Betrag: 55,08 Euro\n"
                   "Säumniszuschlag: 8,00 Euro\nBitte überweisen Sie 63,08 Euro bis spätestens 15.12.2026.\n"
                   "Empfänger: Beitragsservice (Demo) IBAN: DE72 0909 0027 0049 2718 30\nVerwendungszweck: 492718305",
                   [("2026-12-15", "Make the payment")]),
    "t_bank": ("2026-12-09_kontoauszug.pdf", "2026-12-09", "Account statement November",
               "Spreebank (Demo) – Kontoauszug 11/2026\n01.11.2026 Miete -1.150,00\n"
               "Hinweis: Keine Lastschrift des Beitragsservice im November.", []),
    "t_invite": ("2026-10-20_einladung.jpg", "2026-10-20", "Invitation Blue Card",
                 "Landesamt (fiktive Demo)\nTermin: Dienstag, 12.01.2027, 09:30 Uhr, Raum 214\nMusterufer 24, 13353 Berlin\n\n"
                 "Bitte bringen Sie folgende Unterlagen im Original mit:\n1. gültiger Reisepass\n"
                 "2. ein aktuelles biometrisches Passfoto\n3. Arbeitsvertrag\n4. die letzten drei Gehaltsabrechnungen\n\n"
                 "Gebühr: 100,00 Euro (EC-Karte).", [("2027-01-12", "Appointment")]),
    "t_request": ("2026-12-02_krankenkasse_anforderung.jpg", "2026-12-02", "Request for income proof",
                  "Krankenkasse Spree (fiktiv)\nPostfach 10 20 30, 10115 Berlin\n"
                  "Frau Priya Nair, Gärtnerstraße 18, 2. OG links, 10245 Berlin\nVersichertennummer: N184402917\n\n"
                  "Bitte um Unterlagen\n\nFür die Prüfung benötigen wir\neinen Nachweis Ihres aktuellen Arbeitsentgelts,\n"
                  "z. B. eine aktuelle Gehaltsabrechnung,\nsowie ein Passfoto für Ihre Gesundheitskarte.\n\n"
                  "Bitte senden Sie die Unterlagen bis zum 18.12.2026\nper Post oder über unsere App.\n\nBerlin, 01.12.2026",
                  [("2026-12-18", "Send income proof and passport photo")]),
    "t_contract": ("2026-09-01_arbeitsvertrag_auszug.pdf", "2026-09-01", "Employment agreement", "Arbeitsvertrag", []),
    "t_payslip": ("2026-11-30_gehaltsabrechnung_november.pdf", "2026-11-30", "Payslip November",
                  "Entgeltabrechnung", []),
}


def _seed():
    for fid, (name, date, title, text, dues) in FILES.items():
        v = {"title": title, "reference_ids": ["492 718 305"] if "492 718 305" in text else [],
             "orgs": ["Beitragsservice (Demo)"] if "Beitragsservice" in text else [], "people": [], "money": []}
        from papierkram import rules
        v = rules.apply(v, text, name)
        store.x("""INSERT OR REPLACE INTO files (id, path, name, kind, category, doc_date, title, full_text, verticals_json, status)
                   VALUES (?,?,?,?,?,?,?,?,?, 'ready')""", (fid, f"t/{name}", name, "pdf", "inbox", date, title, text, json.dumps(v)))
        for due, what in dues:
            store.x("INSERT INTO deadlines (id, due, what, done) VALUES (?,?,?,0)", (fid, due, what))


def test_links_and_cards():
    _seed()
    assert memory.rebuild() >= 1
    rel = {x["id"]: x for x in memory.linked("t_reminder")}
    assert "t_first" in rel and "492718305" in rel["t_first"]["why"] and "492 718 305" in rel["t_first"]["passage"]
    assert memory.superseded("t_first", "2026-10-05", TODAY)  # the reminder carries the open amount

    proactive.rebuild_all(TODAY)
    cards = {c["skill"]: c for c in drafts.list_drafts("open")["drafts"] if c["item_id"].startswith("t_")}
    pay = cards["pay-invoice"]
    assert pay["item_id"] == "t_reminder" and pay["status"] == "ready" and pay["slots"]["amount"] == 63.08
    assert pay["slots"]["payee"] == "Beitragsservice" and pay["slots"]["iban"] == "DE72 0909 0027 0049 2718 30"
    checks = {c["name"]: c for c in pay["checks"]}
    assert checks["iban_mod97"]["ok"] and checks["sum_matches"]["note"] == "8,00 + 55,08 = 63,08"
    assert "epc" in pay["outputs"]
    assert not any(c["item_id"] == "t_first" and c["skill"] == "pay-invoice"
                   for c in drafts.list_drafts("open")["drafts"])  # superseded bill: no second card

    ch = cards["appointment-checklist"]
    states = {x["label"]: x["state"] for x in ch["checklist"]}
    assert states == {"gültiger Reisepass": "bring", "ein aktuelles biometrisches Passfoto": "missing",
                      "Arbeitsvertrag": "have", "die letzten drei Gehaltsabrechnungen": "partial"}
    assert ch["slots"]["place"] == "Raum 214, Musterufer 24, 13353 Berlin" and ch["due"] == "2027-01-12"
    assert ch["title"] == "Appointment 12.01.2027: 1 of 4 documents ready"

    letter = cards["reply-letter"]  # filled template, no model: blocked while the photo is missing
    assert letter["item_id"] == "t_request" and letter["status"] == "blocked" and letter["due"] == "2026-12-18"
    assert [x["state"] for x in letter["checklist"]] == ["have", "missing"]
    for part in ("Priya Nair", "Krankenkasse Spree", "Versichertennummer: N184402917", "Bitte um Unterlagen",
                 "Ihr Schreiben vom 01.12.2026", "- aktuelle Gehaltsabrechnung", "- Passfoto"):
        assert part in letter["body"], part
    assert "Invitation Blue Card" in letter["why"]  # the other letter that needs a photo
    m = proactive.case_memory("t_reminder", TODAY)
    assert [x["id"] for x in m["linked"]][:1] == ["t_first"] and all(d["date"] >= "2026-12-11" for d in m["deadlines"])

    # a user edit survives a rebuild; an approved card is never reopened
    drafts.save({**pay, "slots": {**pay["slots"], "reference": "mine"}}, inputs_hash="x")
    store.x("UPDATE drafts SET user_edited=1 WHERE draft_id=?", (pay["draft_id"],))
    proactive.rebuild_all(TODAY)
    assert drafts.list_drafts("all")["drafts"] and \
        next(c for c in drafts.list_drafts("all")["drafts"] if c["draft_id"] == pay["draft_id"])["slots"]["reference"] == "mine"
