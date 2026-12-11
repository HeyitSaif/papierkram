"""Write the wider demo set into demo-data-plus/: invoices due soon, a healthcare file, a law-firm matter, edge cases.

Everything is invented (people, firms, case numbers); every file carries "Demo – fiktiv". Dates are fixed around the
hackathon day, 11 Dec 2026, so "what is due this week?" always has the same answer. The question list and the
expected answers are in Papierkram/plan/DEMO_PLUS.md. Real sample e-invoices: scripts/get_sample_einvoices.sh.

Run: cd papierkram-api && uv run python ../scripts/make_demo_plus.py
Needs: Pillow (API venv), macOS `say`, ffmpeg.
"""
from __future__ import annotations

import random
import shutil
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

OUT = Path(__file__).resolve().parent.parent / "demo-data-plus"
OUT.mkdir(exist_ok=True)
SUP = "/System/Library/Fonts/Supplemental/"
FOOT = "Demo – fiktiv. Alle Namen, Firmen und Aktenzeichen sind erfunden."
random.seed(11)


def font(size: int, bold: bool = False, face: str = "Arial") -> ImageFont.FreeTypeFont:
    files = {"Arial": ("Arial.ttf", "Arial Bold.ttf"), "Courier": ("Courier New.ttf", "Courier New Bold.ttf"),
             "Hand": ("Bradley Hand Bold.ttf", "Bradley Hand Bold.ttf")}[face]
    return ImageFont.truetype(SUP + files[1 if bold else 0], size)


# ------------------------------------------------------------------ renderers
def page_image(lines: list[tuple[int, str, bool]], face: str = "Arial", header: str | None = None) -> Image.Image:
    """One A4 page at 150 dpi. lines: (font size, text, bold); an empty text is a small gap."""
    W, H = 1240, 1754
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    y = 70
    if header:  # fax header line
        d.text((60, 30), header, fill=(40, 40, 40), font=font(18, face="Courier"))
        y = 110
    for size, text, bold in lines:
        if text:
            d.text((110, y), text, fill=(20, 20, 20), font=font(size, bold, face))
        y += int(size * 1.45) if text else 22
    d.text((110, H - 70), FOOT, fill=(120, 120, 120), font=font(16))
    return img


def photo(img: Image.Image, rotate: float = 0.8, blur: float = 0.6, dark: float = 1.0) -> Image.Image:
    """Phone-photo look: slight rotation, blur, uneven light."""
    img = img.rotate(rotate, fillcolor=(235, 235, 230), resample=Image.BICUBIC, expand=False)
    img = img.filter(ImageFilter.GaussianBlur(blur))
    if dark != 1.0:
        img = img.point(lambda p: int(p * dark))
    return img


def fax(img: Image.Image) -> Image.Image:
    """Fax look: 1-bit, speckles, a little skew."""
    g = ImageOps.grayscale(img).rotate(0.4, fillcolor=255)
    px = g.load()
    for _ in range(9000):
        px[random.randrange(g.width), random.randrange(g.height)] = random.choice((0, 255))
    return g.point(lambda p: 0 if p < 150 else 255, "1").convert("L")


def save_png(name: str, img: Image.Image) -> None:
    img.save(OUT / name)


def scanned_pdf(name: str, pages: list[Image.Image]) -> None:
    """Image-only PDF (no text layer), like a copier scan: only OCR or the vision model can read it."""
    pages = [fax(p).convert("RGB") for p in pages]
    pages[0].save(OUT / name, save_all=True, append_images=pages[1:], resolution=150)


def pdf(name: str, pages: list[list[tuple[int, str]]]) -> None:
    """Minimal text-layer PDF (Helvetica, WinAnsi). pages: [(font size, line)]. Same writer as make_demo_data.py."""
    objs: list[bytes] = []

    def esc(s: str) -> bytes:
        b = s.encode("cp1252", "replace")
        return b.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")

    contents = []
    for lines in pages + []:
        y, ops = 790, [b"BT"]
        for size, text in lines + [(8, ""), (8, FOOT)]:
            if text:
                ops.append(b"/F1 %d Tf 1 0 0 1 60 %d Tm (" % (size, y) + esc(text) + b") Tj")
            y -= int(size * 1.5) if text else 10
        ops.append(b"ET")
        contents.append(b"\n".join(ops))
    page_ids = [4 + 2 * i for i in range(len(pages))]
    objs.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    objs.append(b"<< /Type /Pages /Kids [" + b" ".join(b"%d 0 R" % p for p in page_ids) + b"] /Count %d >>" % len(pages))
    objs.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    for i, c in enumerate(contents):
        objs.append(b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R >> >> "
                    b"/Contents %d 0 R >>" % (page_ids[i] + 1))
        objs.append(b"<< /Length %d >>\nstream\n" % len(c) + c + b"\nendstream")
    out, offsets = bytearray(b"%PDF-1.4\n"), []
    for i, o in enumerate(objs):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % (i + 1) + o + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    for off in offsets:
        out += b"%010d 00000 n \n" % off
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)
    (OUT / name).write_bytes(bytes(out))


def voice(name: str, parts: list[tuple[str, str]], rate: int = 175) -> None:
    """parts: (macOS voice, text). Several parts = a conversation, joined with short pauses."""
    tmp = OUT / (Path(name).stem + "_parts")
    tmp.mkdir(exist_ok=True)
    listing = []
    for i, (v, text) in enumerate(parts):
        a = tmp / f"{i:02d}.aiff"
        subprocess.run(["say", "-v", v, "-r", str(rate), "-o", str(a), text], check=True)
        listing.append(f"file '{a}'")
    (tmp / "list.txt").write_text("\n".join(listing))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(tmp / "list.txt"),
                    "-af", "apad=pad_dur=0.4", "-ac", "1", "-ar", "44100", "-c:a", "aac", "-b:a", "96k",
                    str(OUT / name)], check=True)
    shutil.rmtree(tmp)


def T(*rows: str, size: int = 26) -> list[tuple[int, str, bool]]:
    """Rows for page_image: '# ' prefix = bold heading, '' = gap."""
    out = []
    for r in rows:
        if r.startswith("# "):
            out.append((size + 6, r[2:], True))
        else:
            out.append((size, r, False))
    return out


# ================================================================== A. invoices and household, due soon
pdf("2026-12-03_rechnung_netzplus_internet.pdf", [[
    (16, "NetzPlus GmbH · Glasfaserweg 4 · 10115 Musterstadt"), (10, ""),
    (11, "Erika Beispiel"), (11, "Lindenallee 7"), (11, "10405 Musterstadt"), (10, ""),
    (18, "Rechnung"), (11, "Rechnungsnummer: NP-2026-118842"), (11, "Rechnungsdatum: 03.12.2026"),
    (11, "Kundennummer: 4471-0093"), (11, "Leistungszeitraum: 01.12.2026 - 31.12.2026"), (10, ""),
    (11, "Glasfaser 500 Tarif                                   37,81 EUR"),
    (11, "Umsatzsteuer 19 %                                       7,18 EUR"),
    (12, "Rechnungsbetrag                                       44,99 EUR"), (10, ""),
    (11, "Bitte überweisen Sie den Betrag bis zum 14.12.2026 auf folgendes Konto:"),
    (11, "IBAN DE00 1234 5678 9000 0000 00 · Verwendungszweck: NP-2026-118842"),
    (11, "Bei Zahlungsverzug berechnen wir eine Mahngebühr von 3,00 EUR."),
]])
shutil.copy(OUT / "2026-12-03_rechnung_netzplus_internet.pdf", OUT / "scan_rechnung_netzplus_kopie.pdf")  # duplicate

save_png("2026-12-06_rechnung_heizung_meyer.jpg", photo(page_image(T(
    "# Heizung & Sanitär Meyer", "Meisterbetrieb · Werkstattstraße 19 · 10437 Musterstadt", "",
    "Frau Erika Beispiel, Lindenallee 7, 10405 Musterstadt", "",
    "# Rechnung Nr. 2026-1207", "Datum: 06.12.2026   Auftrag: Reparatur Gastherme, Wohnung 3", "",
    "Anfahrt                                         45,00 EUR",
    "Arbeitszeit 2,5 Std. à 68,00 EUR              170,00 EUR",
    "Zündelektrode (Ersatzteil)                     110,00 EUR",
    "Summe netto                                    325,00 EUR",
    "MwSt. 19 %                                      61,75 EUR",
    "# Gesamtbetrag                               386,75 EUR", "",
    "Zahlbar innerhalb von 14 Tagen ohne Abzug, also bis 20.12.2026.",
    "Bitte Rechnungsnummer angeben. Vielen Dank für Ihren Auftrag!")), rotate=3.5, blur=1.0, dark=0.82))

save_png("2026-12-02_mahnung_stadtwerke.png", photo(page_image(T(
    "# Stadtwerke Musterstadt", "Kundenservice · Postfach 1100 · 10001 Musterstadt", "",
    "Erika Beispiel, Lindenallee 7, 10405 Musterstadt", "",
    "# 2. Mahnung", "Vertragskonto 8800 1234 56   Datum: 02.12.2026", "",
    "trotz unserer Zahlungserinnerung vom 25.11.2026 ist folgender Betrag offen:",
    "Abschlag Strom und Gas November 2026 (fällig am 20.11.2026)   128,40 EUR",
    "Mahngebühr                                                       5,00 EUR",
    "# Offener Betrag                                            133,40 EUR", "",
    "Bitte zahlen Sie spätestens bis zum 16.12.2026.",
    "Andernfalls müssen wir die Unterbrechung der Versorgung androhen.")), rotate=-1.2))

pdf("2026-12-01_beitragsrechnung_kfz_versicherung.pdf", [[
    (16, "Muster Versicherung AG · Kfz-Service"), (10, ""), (11, "Erika Beispiel, Lindenallee 7, 10405 Musterstadt"), (10, ""),
    (18, "Beitragsrechnung 2027"), (11, "Versicherungsschein: KF-55-0192837"), (11, "Fahrzeug: B-EB 2207"), (10, ""),
    (11, "Haftpflicht                                     388,10 EUR"), (11, "Teilkasko                                       224,20 EUR"),
    (12, "Jahresbeitrag                                   612,30 EUR"), (10, ""),
    (11, "Fällig am 01.01.2027. Wir buchen den Beitrag per SEPA-Lastschrift von Ihrem Konto ab."),
    (11, "Sonderkündigungsrecht: einen Monat nach Zugang dieser Beitragsrechnung."),
]])

pdf("2026-11-15_rechnung_buchhandlung_bezahlt.pdf", [[
    (16, "Buchhandlung Seitenweise · Kiezstraße 2 · 10405 Musterstadt"), (10, ""),
    (18, "Rechnung 77812"), (11, "Datum: 15.11.2026"), (10, ""),
    (11, "3 Bücher (Fachliteratur Steuerrecht)              89,70 EUR"),
    (11, "Betrag dankend per Karte erhalten. Diese Rechnung ist bereits bezahlt."),
]])

scanned_pdf("2026-12-09_invoice_lena_park_design_scan.pdf", [page_image(T(
    "# LENA PARK DESIGN", "Freelance brand & UI design · Torstraße 88 · 10119 Musterstadt", "",
    "Bill to: Papierkram Labs UG, Lindenallee 7, 10405 Musterstadt", "",
    "# INVOICE #2026-041", "Date: 9 December 2026      Payment terms: net 14 days", "",
    "Logo refresh (3 concepts, 2 rounds)                 €800.00",
    "Pitch deck template, 12 slides                      €450.00",
    "# Total due                                        €1,250.00", "",
    "Please pay by 23 December 2026 to IBAN DE00 9876 5432 1000 0000 00.",
    "Late payments: interest under §288 BGB."))])

(OUT / "2026-12-11_haushalt_todo.md").write_text("""# Haushalt: offene Sachen (Notiz, 11.12.2026)

- Rundfunkbeitrag Quartal Jan–Mär: 55,08 EUR, wird am 15.01.2027 abgebucht. Konto gedeckt?
- Steuererklärung 2025: Abgabe bis 15.01.2027 (siehe Finanzamt-Brief); Belege für Handwerkerkosten sammeln (Meyer-Rechnung!).
- NetzPlus-Rechnung prüfen: Tarif sollte 39,99 EUR sein, nicht 44,99 EUR. Bei Hotline nachfragen.
- Kfz: Sonderkündigung prüfen, neues Angebot von der Konkurrenz einholen bis Ende Dezember.

_""" + FOOT + "_\n")

# ================================================================== B. healthcare: patient Max Mustermann (fictional)
save_png("2026-11-20_entlassbrief_klinikum_fax.png", fax(page_image(T(
    "# Klinikum Musterstadt · Klinik für Innere Medizin", "Chefarzt Prof. Dr. med. H. Brandt · Klinikweg 1 · 10249 Musterstadt", "",
    "An: Hausarztpraxis Dr. med. S. Krüger, Marktplatz 3, 10405 Musterstadt", "",
    "# Entlassbrief", "Patient: Max Mustermann, geb. 01.01.1970", "Stationär vom 12.11.2026 bis 20.11.2026", "",
    "Diagnosen: ambulant erworbene Pneumonie rechts basal; arterielle Hypertonie (Erstdiagnose)", "",
    "Medikation bei Entlassung:", "  Ramipril 5 mg   1-0-0   (NEU)", "  Amoxicillin 1000 mg   1-1-1   bis einschließlich 25.11.2026",
    "  Paracetamol 500 mg   bei Bedarf, max. 4x täglich", "",
    "Procedere:", "  Wiedervorstellung beim Hausarzt in 1 Woche (bis 27.11.2026)",
    "  Röntgen-Thorax-Kontrolle in 6 Wochen (ca. 01.01.2027)", "  Blutdruckprotokoll führen, Ziel unter 140/90 mmHg", "",
    "Mit freundlichen kollegialen Grüßen, Dr. med. A. Novak, Assistenzärztin", size=24),
    header="20.11.2026 16:42  FAX +49 30 0000000  KLINIKUM MUSTERSTADT  S. 1/1")))

pdf("2026-11-28_laborbefund_mustermann.pdf", [[
    (16, "Labor Dr. Lindqvist & Kollegen · Medizinisches Versorgungszentrum"), (10, ""),
    (11, "Einsender: Praxis Dr. med. S. Krüger"), (11, "Patient: Max Mustermann, geb. 01.01.1970"),
    (11, "Probe vom 27.11.2026, Befund vom 28.11.2026"), (10, ""),
    (14, "Befund"),
    (11, "CRP                   12,0 mg/l     (Referenz < 5,0)        erhöht, rückläufig"),
    (11, "Leukozyten             7,9 /nl      (4,0 - 10,0)"),
    (11, "Kreatinin              1,1 mg/dl    (0,7 - 1,3)"),
    (11, "Kalium                 4,6 mmol/l   (3,5 - 5,1)"),
    (11, "HbA1c                  6,1 %        (< 5,7)                 Prädiabetes-Bereich"), (10, ""),
    (11, "Beurteilung: Entzündungswerte rückläufig. Nierenfunktion und Kalium unter Ramipril unauffällig."),
    (11, "Empfehlung: HbA1c-Kontrolle in 3 Monaten."),
]])

save_png("2026-12-05_ueberweisung_kardiologie.png", photo(page_image(T(
    "# Überweisungsschein", "Muster BKK · Versicherter: Max Mustermann, geb. 01.01.1970", "",
    "Überweisung an: Kardiologie Dr. med. P. Weiß, Herzallee 10, 10115 Musterstadt", "",
    "Auftrag: Langzeit-EKG und Echokardiographie",
    "Diagnose: arterielle Hypertonie, Palpitationen seit Entlassung", "Dringlichkeit: Termin innerhalb von 4 Wochen", "",
    "Ausgestellt am 05.12.2026, Praxis Dr. med. S. Krüger")), rotate=1.6))

save_png("2026-12-08_brief_krankenkasse_unterlagen.png", photo(page_image(T(
    "# Muster BKK", "Krankengeld-Service · Postfach 2020 · 10002 Musterstadt", "",
    "Herrn Max Mustermann, Birkenweg 5, 10407 Musterstadt", "Ihr Zeichen: KG-2026-77310   Datum: 08.12.2026", "",
    "# Krankengeld: fehlende Unterlagen", "",
    "für die Prüfung Ihres Anspruchs auf Krankengeld fehlen uns noch:",
    "  1. die Arbeitsunfähigkeitsbescheinigung ab 21.11.2026 (Folgebescheinigung)",
    "  2. der Entlassbrief des Klinikums Musterstadt", "",
    "Bitte senden Sie die Unterlagen bis zum 22.12.2026.",
    "Ohne diese Unterlagen können wir das Krankengeld nicht weiterzahlen.")), rotate=-0.7))

voice("2026-12-10_diktat_hausarzt_mustermann.m4a", [("Anna",
      "Diktat Praxis Doktor Krüger, zehnter Dezember. Patient Max Mustermann, Kontrolle nach Pneumonie. "
      "C R P rückläufig, zwölf Milligramm pro Liter. Ramipril fünf Milligramm wird gut vertragen. "
      "Blutdruck heute hundertfünfunddreißig zu fünfundachtzig. Langzeit E K G bei Doktor Weiß ist angefordert. "
      "Wiedervorstellung in vier Wochen, Röntgen Kontrolle Anfang Januar nicht vergessen.")], rate=185)

# ================================================================== C. law firm: Schneider ./. Baufix GmbH (fictional)
save_png("2026-12-09_landgericht_verfuegung.png", photo(page_image(T(
    "# Landgericht Musterstadt", "12. Zivilkammer · Justizplatz 1 · 10178 Musterstadt", "",
    "Rechtsanwältin Dr. J. Hartmann, Kanzlei Hartmann Recht, Friedrichstraße 200, 10117 Musterstadt", "",
    "Aktenzeichen: 12 O 345/26", "In dem Rechtsstreit Schneider ./. Baufix GmbH", "",
    "# Verfügung", "",
    "1. Die Klageschrift wird der Beklagten zugestellt.",
    "2. Der Beklagten wird aufgegeben, binnen einer Frist von zwei Wochen nach Zustellung",
    "   schriftlich auf die Klage zu erwidern (§ 276 Abs. 1 ZPO).",
    "3. Termin zur mündlichen Verhandlung: Mittwoch, 03.02.2027, 10:00 Uhr, Saal 214.", "",
    "Zugestellt am 09.12.2026.", "Musterstadt, 04.12.2026, Richterin am Landgericht Vogel")), rotate=0.9))

pdf("2026-11-25_schreiben_gegenanwalt_roth.pdf", [[
    (16, "Roth & Partner Rechtsanwälte mbB · Am Ufer 9 · 10557 Musterstadt"), (10, ""),
    (11, "Kanzlei Hartmann Recht, z. Hd. Frau Dr. Hartmann"), (11, "Unser Zeichen: R-26/1183   Datum: 25.11.2026"), (10, ""),
    (14, "Schneider ./. Baufix GmbH: Mängel Dachsanierung"), (10, ""),
    (11, "namens und in Vollmacht unserer Mandantin, der Baufix GmbH, weisen wir die Mängelrügen zurück."),
    (11, "Wir fordern Ihre Mandantin auf, die offene Schlussrechnung über 8.400,00 EUR"),
    (11, "bis spätestens 15.12.2026 zu begleichen. Andernfalls werden wir ohne weitere Ankündigung Widerklage erheben."),
    (11, "Einem Vergleichsgespräch stehen wir offen gegenüber."), (10, ""), (11, "Mit freundlichen kollegialen Grüßen, J. Roth, Rechtsanwalt"),
]])

pdf("2026-03-01_mietvertrag_gewerbe_kanzlei.pdf", [
    [(16, "Gewerbemietvertrag"), (11, "zwischen Immobilien Ostkreuz GmbH (Vermieterin)"),
     (11, "und Kanzlei Hartmann Recht (Mieterin)"), (10, ""), (12, "§ 1 Mietsache"),
     (11, "Büroräume, 3. OG, Friedrichstraße 200, 10117 Musterstadt, ca. 140 qm."), (10, ""), (12, "§ 3 Miete"),
     (11, "Monatliche Nettokaltmiete 1.850,00 EUR zzgl. Nebenkostenvorauszahlung 420,00 EUR,"),
     (11, "zahlbar im Voraus bis zum dritten Werktag eines Monats."), (10, ""), (12, "§ 4 Mietdauer"),
     (11, "Das Mietverhältnis beginnt am 01.03.2026 und läuft auf unbestimmte Zeit.")],
    [(12, "§ 12 Kündigung"), (11, "Das Mietverhältnis kann von jeder Partei mit einer Frist von drei Monaten"),
     (11, "zum Ende eines Kalendervierteljahres gekündigt werden. Die Kündigung bedarf der Schriftform."), (10, ""),
     (12, "§ 13 Kaution"), (11, "Die Mieterin leistet eine Kaution von drei Nettokaltmieten (5.550,00 EUR)."), (10, ""),
     (11, "Musterstadt, 15.02.2026"), (11, "Unterschriften: Immobilien Ostkreuz GmbH · Dr. J. Hartmann")],
])

pdf("2026-04-01_dienstleistungsvertrag_it_support.pdf", [[
    (16, "IT-Dienstleistungsvertrag"), (11, "zwischen ByteHelfer GmbH (Auftragnehmer) und Kanzlei Hartmann Recht (Auftraggeber)"), (10, ""),
    (12, "§ 2 Leistungen"), (11, "Wartung von 6 Arbeitsplätzen, Backup, Hotline werktags 8-18 Uhr."), (10, ""),
    (12, "§ 5 Vergütung"), (11, "Monatliche Pauschale 390,00 EUR netto."), (10, ""),
    (12, "§ 8 Laufzeit und Kündigung"),
    (11, "Der Vertrag beginnt am 01.04.2026 und läuft zunächst bis 31.03.2027. Er verlängert sich jeweils um"),
    (11, "12 Monate, wenn er nicht mit einer Frist von einem Monat zum Ende der Laufzeit gekündigt wird."),
    (11, "Die Kündigung muss also spätestens am 28.02.2027 zugehen."),
]])

scanned_pdf("2026-12-04_akte_baufix_scan_3_seiten.pdf", [
    page_image(T("# Gutachten Dachsanierung (Auszug)", "Sachverständiger Dipl.-Ing. K. Lorenz", "",
                 "Objekt: Einfamilienhaus Schneider, Gartenstraße 14, Musterstadt", "Ortstermin: 18.11.2026", "",
                 "Seite 1 von 3: Feuchtigkeit an der Dachdurchdringung (Schornstein), Abdichtung fehlerhaft.")),
    page_image(T("Seite 2 von 3", "", "Die Unterspannbahn ist an drei Stellen beschädigt.",
                 "Geschätzte Kosten der Mängelbeseitigung: 6.900,00 EUR brutto.")),
    page_image(T("Seite 3 von 3", "", "Zeugin für den Wasserschaden vom 02.10.2026: Frau Petra Albers (Nachbarin).",
                 "Gerichtliches Aktenzeichen: 12 O 345/26", "Musterstadt, 30.11.2026, K. Lorenz")),
])

voice("2026-12-10_mandantengespraech_schneider.m4a", [
    ("Daniel", "Thanks for coming in, Mister Schneider. Let's go through the roof case once more."),
    ("Samantha", "Sure. The water came through the chimney on the second of October. My neighbour, Petra Albers, saw it."),
    ("Daniel", "Good, she can be a witness. Baufix wants eight thousand four hundred euros by the fifteenth of December."),
    ("Samantha", "I won't pay until the roof is fixed. The expert says repairs cost about six thousand nine hundred."),
    ("Daniel", "Then we hold back payment and answer the court by the twenty third of December. "
               "Please send me the photos of the damage by Monday."),
], rate=180)

(OUT / "2026-12-11_teamrunde_kanzlei.md").write_text("""# Teamrunde Kanzlei Hartmann, 11.12.2026

Anwesend: Dr. J. Hartmann, T. Yilmaz (Fristenkontrolle), M. Becker (Referendar)

## Schneider ./. Baufix (12 O 345/26)
- Klageerwiderung der Gegenseite ist bis 23.12.2026 fällig; wir rechnen mit Widerklage über 8.400 EUR.
- **Aufgabe M. Becker:** Gutachten Lorenz auswerten, Mängelliste bis 18.12.2026.
- **Aufgabe T. Yilmaz:** Termin 03.02.2027 und Vorfrist 27.01.2027 eintragen.

## Kanzlei intern
- IT-Vertrag ByteHelfer: Kündigung bis 28.02.2027 entscheiden (zu teuer?).
- Büro-Mietvertrag: keine Änderung.

_""" + FOOT + "_\n")

# ================================================================== D. edge cases
handnote = Image.new("RGB", (1000, 700), (255, 250, 205))  # yellow sticky note
d = ImageDraw.Draw(handnote)
for i, line in enumerate(["Nicht vergessen!", "- Frist Baufix 23.12. !!", "- Ramipril Rezept abholen",
                          "- Meyer 386,75 überweisen", "- Mama anrufen (Geburtstag 19.12.)"]):
    d.text((60, 60 + i * 115), line, fill=(25, 40, 120), font=font(56, face="Hand"))
save_png("2026-12-07_notizzettel_handschrift.png", photo(handnote, rotate=-4, blur=1.2))

ticket = page_image(T("# Musterbahn · Online-Ticket", "Musterstadt Hbf → Hamburg Hbf", "Fr, 18.12.2026, ab 17:04, an 18:51",
                      "Wagen 7, Platz 64 · Erwachsene: 1 · Preis 49,90 EUR", "Auftragsnummer: MB-7Q2K9X"))
save_png("2026-12-01_bahnticket_hamburg.png", ticket.crop((0, 0, 1240, 620)))

print(f"Wrote {len(list(OUT.glob('*.*')))} files to {OUT}")
