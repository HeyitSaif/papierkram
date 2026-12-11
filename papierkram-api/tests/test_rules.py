"""Rules pass on short texts shaped like the demo files (invented data)."""
from papierkram import rules


def dl(date, what="answer"):
    return {"date": date, "what": what}


def test_court_deadline_from_service_date():
    text = "Landgericht Berlin\nZugestellt am 09.12.2026\nSie haben binnen einer Frist von zwei Wochen Gelegenheit zur Stellungnahme."
    out = rules.check_deadlines([dl("2026-12-17")], text, rules.ref_date({}, "2026-12-09_landgericht.png"))
    assert out[0]["date"] == "2026-12-23" and out[0]["source"] == "rule" and "Zugestellt am 09.12.2026" in out[0]["basis"]


def test_by_monday_counts_from_the_file_date():
    text = "Mr Schneider needs the documents by Monday, then we file."
    out = rules.check_deadlines([dl("2026-12-01")], text, rules.ref_date({}, "2026-12-10_mandantengespraech.m4a"))
    assert out[0]["date"] == "2026-12-14"


def test_invented_and_document_date_deadlines_are_dropped():
    text = "Sehr geehrte Frau Nair, anbei Ihre Steuer-Identifikationsnummer. Brief vom 22.09.2026."
    assert rules.check_deadlines([dl("2026-09-22"), dl("2026-12-11")], text, rules.ref_date({}, "2026-09-22_steuer_id.jpg")) == []


def test_written_deadline_is_kept_and_start_dates_dropped():
    text = "Bitte zahlen Sie bis zum 15.12.2026. Vertragsbeginn 01.09.2026."
    out = rules.check_deadlines([dl("2026-12-15", "pay"), dl("2026-09-01", "contract start")], text,
                                rules.ref_date({}, "2026-11-10_mahnung.pdf"))
    assert [d["date"] for d in out] == ["2026-12-15"] and out[0]["source"] == "text"


def test_amount_due_and_payment_slots():
    text = ("Zahlungserinnerung\nBeitrag 01.09.-30.11.2026: 55,08 Euro\nSäumniszuschlag: 8,00 Euro\n"
            "Bitte überweisen Sie den offenen Betrag von 63,08 Euro bis zum 15.12.2026.\n"
            "Empfänger: ARD ZDF Deutschlandradio Beitragsservice\nIBAN: DE09 0000 0000 0000 0000 01\nVerwendungszweck: 492 718 305")
    amt, _ = rules.main_amount(text)
    assert amt == 63.08
    p = rules.payment(text)
    assert p["iban"] == "DE09000000000000000001" and p["payee"].startswith("ARD ZDF") and p["purpose"] == "492 718 305"
    v = rules.apply({"deadlines": [dl("2026-12-15", "pay")], "money": [], "doc_date": "2026-12-11"}, text, "2026-11-10_reminder.pdf")
    assert v["doc_date"] == "2026-11-10" and v["money"][0]["amount"] == 63.08 and "paid" not in v


def test_paid_marker():
    assert rules.paid_marker("Betrag per Karte bezahlt am 02.09.2026, dankend erhalten.") is not None
    assert rules.paid_marker("Keine Lastschrift des Beitragsservice im November.") is None
