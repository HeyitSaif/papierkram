"""Write synthetic, invented demo files into demo-data/ (DEMO.md). No real personal data.

Run: cd papierkram-api && uv run python ../scripts/make_demo_data.py
Needs: Pillow (API venv), macOS `say`, ffmpeg.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = Path(__file__).resolve().parent.parent / "demo-data"
OUT.mkdir(exist_ok=True)
FONT = "/System/Library/Fonts/Supplemental/Arial.ttf"
FONT_B = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(FONT_B if bold else FONT, size)
    except OSError:
        return ImageFont.truetype(FONT, size)


def letter(name: str, lines: list[tuple[int, str, bool]], rotate: float = 0.6) -> None:
    """A4 at 150 dpi, slightly rotated and blurred like a phone scan. lines: (font size, text, bold)."""
    W, H = 1240, 1754
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    y = 90
    for size, text, bold in lines:
        if text:
            d.text((110, y), text, fill=(20, 20, 20), font=font(size, bold))
        y += int(size * 1.45) if text else 22
    img = img.rotate(rotate, fillcolor="white", resample=Image.BICUBIC).filter(ImageFilter.GaussianBlur(0.5))
    img.save(OUT / name)


def menu_image(name: str, title: str, subtitle: str, sections: list[tuple[str, list[tuple[str, str, str]]]],
               bg=(250, 246, 238), accent=(150, 30, 30)) -> None:
    W, H = 1100, 1500
    img = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(img)
    d.text((W // 2, 80), title, fill=accent, font=font(64, True), anchor="mm")
    d.text((W // 2, 150), subtitle, fill=(90, 80, 70), font=font(26), anchor="mm")
    y = 230
    for sec, dishes in sections:
        d.text((90, y), sec, fill=accent, font=font(36, True))
        y += 60
        for dish, desc, price in dishes:
            d.text((90, y), dish, fill=(30, 30, 30), font=font(28, True))
            d.text((W - 90, y), price, fill=(30, 30, 30), font=font(28, True), anchor="ra")
            y += 38
            if desc:
                d.text((110, y), desc, fill=(100, 95, 90), font=font(22))
                y += 36
            y += 10
        y += 20
    img.filter(ImageFilter.GaussianBlur(0.3)).save(OUT / name, quality=90)


def pdf(name: str, pages: list[list[tuple[int, str]]]) -> None:
    """Minimal text-layer PDF (Helvetica, WinAnsi), so pdftotext can read it. pages: [(font size, line)]."""
    objs: list[bytes] = []

    def esc(s: str) -> bytes:
        b = s.encode("cp1252", "replace")
        return b.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")

    font_id = 3
    page_ids = []
    content_objs = []
    for lines in pages:
        y = 790
        ops = [b"BT"]
        for size, text in lines:
            if text:
                ops.append(b"/F1 %d Tf 1 0 0 1 60 %d Tm (" % (size, y) + esc(text) + b") Tj")
            y -= int(size * 1.5) if text else 10
        ops.append(b"ET")
        content_objs.append(b"\n".join(ops))
    n_pages = len(pages)
    # object numbering: 1 catalog, 2 pages, 3 font, then (page, content) pairs
    for i in range(n_pages):
        page_ids.append(4 + 2 * i)
    objs.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    objs.append(b"<< /Type /Pages /Kids [" + b" ".join(b"%d 0 R" % p for p in page_ids) + b"] /Count %d >>" % n_pages)
    objs.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    for i, c in enumerate(content_objs):
        objs.append(b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 %d 0 R >> >> "
                    b"/Contents %d 0 R >>" % (font_id, page_ids[i] + 1))
        objs.append(b"<< /Length %d >>\nstream\n" % len(c) + c + b"\nendstream")
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, o in enumerate(objs):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % (i + 1) + o + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    for off in offsets:
        out += b"%010d 00000 n \n" % off
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)
    (OUT / name).write_bytes(bytes(out))


def voice(name: str, voice_name: str, text: str, rate: int = 175) -> None:
    aiff = OUT / (Path(name).stem + ".aiff")
    subprocess.run(["say", "-v", voice_name, "-r", str(rate), "-o", str(aiff), text], check=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(aiff), "-ac", "1", "-ar", "44100", "-c:a", "aac", "-b:a", "96k",
                    str(OUT / name)], check=True)
    aiff.unlink()


# ------------------------------------------------------------------ letters (invented names and numbers)
letter("2026-11-28_brief_finanzamt_erinnerung.png", [
    (20, "Finanzamt Berlin-Mitte/Tiergarten · Neue Jakobstraße 6-7 · 10179 Berlin", False), (0, "", False),
    (26, "Herrn", False), (26, "Max Mustermann", False), (26, "Beispielweg 12", False), (26, "10115 Berlin", False),
    (0, "", False), (0, "", False),
    (26, "Steuernummer: 27/123/45678          Datum: 28.11.2026", False),
    (26, "Aktenzeichen: ESt 2025-0815", False), (0, "", False),
    (30, "Erinnerung: Abgabe der Einkommensteuererklärung 2025", True), (0, "", False),
    (26, "Sehr geehrter Herr Mustermann,", False), (0, "", False),
    (26, "für das Kalenderjahr 2025 liegt uns Ihre Einkommensteuererklärung", False),
    (26, "noch nicht vor. Bitte reichen Sie die Erklärung bis spätestens", False),
    (30, "15. Januar 2027", True),
    (26, "über ELSTER ein. Geht die Erklärung nicht fristgerecht ein, kann ein", False),
    (26, "Verspätungszuschlag von mindestens 25,00 Euro je angefangenem Monat", False),
    (26, "festgesetzt werden (§ 152 AO).", False), (0, "", False),
    (26, "Rückfragen: Frau Schneider, Telefon 030 9024-1234.", False), (0, "", False),
    (26, "Mit freundlichen Grüßen", False), (26, "Im Auftrag", False), (26, "Schneider", False),
])
letter("2026-12-02_brief_hausverwaltung_nebenkosten.png", [
    (20, "Hausverwaltung Kranich & Söhne GmbH · Lindenallee 40 · 10827 Berlin", False), (0, "", False),
    (26, "Frau Erika Beispiel", False), (26, "Gartenstraße 5, Whg. 3 links", False), (26, "10827 Berlin", False),
    (0, "", False), (0, "", False),
    (26, "Mieternummer: 4711-0815-22          Berlin, 02.12.2026", False), (0, "", False),
    (30, "Betriebskostenabrechnung 2025 (Nebenkosten)", True), (0, "", False),
    (26, "Sehr geehrte Frau Beispiel,", False), (0, "", False),
    (26, "anbei erhalten Sie die Abrechnung der Betriebskosten für den Zeitraum", False),
    (26, "01.01.2025 bis 31.12.2025. Ihre Vorauszahlungen betrugen 1.680,00 Euro,", False),
    (26, "die anteiligen Kosten (Heizung, Wasser, Müll, Hausreinigung) 1.866,40 Euro.", False), (0, "", False),
    (30, "Nachzahlung: 186,40 Euro, fällig bis 31.12.2026", True), (0, "", False),
    (26, "Bitte überweisen Sie den Betrag unter Angabe Ihrer Mieternummer auf", False),
    (26, "das bekannte Konto IBAN DE89 3704 0044 0532 0130 00.", False),
    (26, "Ab Januar 2027 erhöht sich Ihre monatliche Vorauszahlung auf 155,00 Euro.", False), (0, "", False),
    (26, "Mit freundlichen Grüßen", False), (26, "Kranich & Söhne Hausverwaltung", False),
], rotate=-0.5)
letter("2026-12-05_brief_auslaenderbehoerde_termin.png", [
    (20, "Landesamt für Einwanderung Berlin · Friedrich-Krause-Ufer 24 · 13353 Berlin", False), (0, "", False),
    (26, "Herrn", False), (26, "Max Mustermann", False), (26, "Beispielweg 12", False), (26, "10115 Berlin", False),
    (0, "", False), (0, "", False),
    (26, "Vorgangsnummer: LEA-2026-77341          Datum: 05.12.2026", False), (0, "", False),
    (30, "Terminbestätigung: Blaue Karte EU (Verlängerung)", True), (0, "", False),
    (26, "Sehr geehrter Herr Mustermann,", False), (0, "", False),
    (26, "wir bestätigen Ihren Termin am", False),
    (30, "Freitag, 08. Januar 2027, 09:30 Uhr, Raum 2.114", True),
    (26, "Bitte bringen Sie mit: Reisepass, biometrisches Foto, Arbeitsvertrag,", False),
    (26, "die letzten drei Gehaltsabrechnungen und den Mietvertrag.", False),
    (26, "Die Gebühr von 100,00 Euro ist vor Ort mit Karte zu zahlen.", False), (0, "", False),
    (26, "Kann der Termin nicht wahrgenommen werden, sagen Sie ihn bitte", False),
    (26, "spätestens bis 04.01.2027 online ab.", False), (0, "", False),
    (26, "Mit freundlichen Grüßen", False), (26, "Ihr Landesamt für Einwanderung", False),
], rotate=0.9)

# ------------------------------------------------------------------ menus
menu_image("menu_baan_siam_thai.jpg", "BAAN SIAM", "Thai Kitchen · Oranienstraße 77 · Berlin-Kreuzberg", [
    ("Vorspeisen / Starters", [("Frühlingsrollen (vegan)", "Spring rolls with sweet chili sauce", "5,90 €"),
                               ("Tom Kha Gai", "Kokossuppe mit Hähnchen und Galgant", "6,50 €")]),
    ("Curries", [("Grünes Curry mit Tofu (vegan)", "Green curry, Thai basil, bamboo, jasmine rice", "11,50 €"),
                 ("Rotes Curry mit Ente", "Red curry with duck, pineapple, lychee", "15,90 €"),
                 ("Massaman Curry (vegan)", "Potato, peanut, tofu", "12,50 €")]),
    ("Wok", [("Pad Thai mit Garnelen", "Rice noodles, prawns, egg, peanuts", "13,90 €"),
             ("Pad Krapao (vegan möglich)", "Holy basil stir-fry with chili", "10,90 €")]),
    ("Getränke / Drinks", [("Thai Iced Tea", "", "4,20 €"), ("Mango Lassi", "", "4,50 €")]),
])
menu_image("menu_pho_saigon_vietnam.jpg", "PHO SAIGON", "Vietnamesisches Restaurant · Kantstraße 12 · Berlin", [
    ("Suppen / Soups", [("Pho Bo", "Rinderbrühe, Reisnudeln, Rindfleisch, Kräuter", "12,90 €"),
                        ("Pho Chay (vegan)", "Gemüsebrühe, Tofu, Pilze", "11,40 €")]),
    ("Bowls", [("Bun Cha Hanoi", "Gegrilltes Schweinefleisch, Reisnudeln, Fischsauce", "13,50 €"),
               ("Bun Tofu (vegan)", "Crispy tofu, rice noodles, peanuts", "10,90 €")]),
    ("Banh Mi", [("Banh Mi Ga", "Baguette mit Hähnchen, Koriander, Gurke", "8,50 €"),
                 ("Banh Mi Chay (vegan)", "Lemongrass tofu", "7,90 €")]),
    ("Getränke", [("Cà phê sữa đá", "Vietnamese iced coffee", "4,50 €")]),
], bg=(244, 248, 242), accent=(30, 100, 60))
pdf("menu_trattoria_luna.pdf", [[
    (24, "TRATTORIA LUNA"), (12, "Cucina italiana - Bergmannstraße 9, 10961 Berlin - Tel. 030 555 0199"), (10, ""),
    (16, "Antipasti"), (12, "Bruschetta al pomodoro (vegan) ........................ 6,50 EUR"),
    (12, "Vitello tonnato ...................................... 11,90 EUR"), (10, ""),
    (16, "Pasta"), (12, "Spaghetti aglio, olio e peperoncino (vegan) .......... 10,50 EUR"),
    (12, "Tagliatelle al ragù ................................... 13,90 EUR"),
    (12, "Ravioli ricotta e spinaci ............................. 14,50 EUR"), (10, ""),
    (16, "Pizza"), (12, "Pizza Margherita ...................................... 9,50 EUR"),
    (12, "Pizza Marinara (vegan) ................................ 8,50 EUR"),
    (12, "Pizza Diavola ........................................ 12,50 EUR"), (10, ""),
    (16, "Dolci"), (12, "Tiramisù ............................................. 6,90 EUR"),
    (12, "Sorbetto al limone (vegan) ............................ 5,50 EUR"), (10, ""),
    (10, "Speisekarte gültig ab 01.12.2026. Alle Preise inkl. MwSt."),
]])

# ------------------------------------------------------------------ invoice PDF (exact ref-id search)
pdf("2026-12-01_rechnung_stromwerk.pdf", [[
    (18, "Stromwerk Berlin GmbH"), (10, "Energiestraße 1 - 10115 Berlin - kundenservice@stromwerk.example"), (10, ""),
    (12, "Max Mustermann, Beispielweg 12, 10115 Berlin"), (10, ""),
    (16, "Rechnung"), (12, "Rechnungsnummer: RE-2026-11-0042"), (12, "Kundennummer: 900 4417 3"),
    (12, "Rechnungsdatum: 01.12.2026"), (12, "Abrechnungszeitraum: 01.11.2026 - 30.11.2026"), (10, ""),
    (12, "Arbeitspreis 212 kWh x 0,32 EUR ........................ 67,84 EUR"),
    (12, "Grundpreis November ...................................... 9,90 EUR"),
    (12, "Netzentgelt und Umlagen .................................. 12,16 EUR"), (10, ""),
    (14, "Rechnungsbetrag: 89,90 EUR"), (12, "Fällig am 20.12.2026 per Lastschrift."), (10, ""),
    (10, "Bei Fragen zu dieser Rechnung geben Sie bitte die Rechnungsnummer an."),
]])

# ------------------------------------------------------------------ meeting note
(OUT / "2026-12-04_meeting_hausverwaltung.md").write_text("""# Treffen mit der Hausverwaltung, 04.12.2026

**Teilnehmer:** Erika Beispiel (Mieterin), Herr Jonas Kranich (Hausverwaltung Kranich & Söhne), Maria Lehmann (Mieterbeirat)
**Ort:** Gartenstraße 5, Hausflur EG

## Themen
1. Heizung in Wohnung 3 links fällt seit November nachts aus.
2. Nebenkostenabrechnung 2025: Frage zu den Kosten der Hausreinigung.
3. Fahrradkeller: neue Schlösser.

## Entscheidungen
- Die Hausverwaltung schickt bis **11.12.2026** einen Heizungsmonteur (Firma WarmTech).
- Die Kosten der Hausreinigung werden geprüft; Belege werden bis **15.12.2026** per E-Mail geschickt.
- Neue Schlösser für den Fahrradkeller: 12 Schlüssel zu je 8,50 Euro, Bestellung durch Maria Lehmann.

## Aufgaben
- Erika: Heizungsausfälle mit Datum notieren und an Herrn Kranich schicken.
- Maria: Schlüssel bis 20.12.2026 an alle Mieter verteilen.
- Herr Kranich: Antwort zur Nebenkostenabrechnung bis Ende Dezember.
""", encoding="utf-8")

# ------------------------------------------------------------------ voice memos (macOS say)
voice("2026-12-08_sprachnotiz_finanzamt.m4a", "Anna",
      "Kurze Notiz für mich. Erst die Einkaufsliste: Milch, Haferflocken, Tomaten und Kaffee. "
      "Und jetzt das Wichtige. Ich habe heute beim Finanzamt Berlin-Mitte angerufen, wegen der Erinnerung zur "
      "Einkommensteuererklärung 2025. Meine Steuernummer ist 27/123/45678. "
      "Frau Schneider hat gesagt, ich kann eine Fristverlängerung bis Ende Februar beantragen, "
      "wenn ich das schriftlich über ELSTER mache. Sonst bleibt die Frist der 15. Januar 2027.", rate=165)
voice("2026-12-09_voice_memo_weekend_ideas.m4a", "Samantha",
      "Voice memo, Wednesday evening. Idea for the weekend: try the new Thai place Baan Siam in Kreuzberg, "
      "they have a vegan green curry for eleven fifty. Also, remember to call the landlord about the heating, "
      "it is still broken at night. And book the train tickets to Hamburg for the twentieth of December, "
      "ideally the morning train around nine.", rate=170)

print("\n".join(sorted(p.name for p in OUT.iterdir())))
sys.exit(0)
