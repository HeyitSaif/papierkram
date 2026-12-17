"""Aktenlage test corpus: an invented law firm and an invented medical practice.

Everything here is fiction. Every name, firm, court reference, IBAN and patient is made up; every file carries
the footer FOOT. Code decides every fact (dates, amounts, names, references); templates only vary the prose.
All people and companies are German or otherwise European (owner rule, PLAN.md "Owner rules added 07:45").

    python scripts/make_firm_corpus.py --out corpus --seed 20261217 [--per-matter 1.0]

Layout:
  corpus/kanzlei-hartmann/<matter>/workspace.json + files
  corpus/kanzlei-hartmann/_posteingang/      unfiled arrivals for the live batch (the agent files them)
  corpus/kanzlei-hartmann/_live/             dropped by hand in the demo (court order photo, Kramer enquiry)
  corpus/praxis-dr-krueger/<patient>/...     patient files
  corpus/MANIFEST.csv, corpus/QA.json        what was made, and search questions with the file that answers
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import random
from datetime import date, timedelta
from email.message import EmailMessage
from email.utils import format_datetime
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

FOOT = "Demo – fiktiv. Alle Namen, Firmen und Aktenzeichen sind erfunden."
SUP = "/System/Library/Fonts/Supplemental/"
OUT = Path("corpus")
MANIFEST: list[dict] = []
R = random.Random(20261217)


# ------------------------------------------------------------------ renderers
def font(size: int, bold: bool = False, face: str = "Arial") -> ImageFont.FreeTypeFont:
    files = {"Arial": ("Arial.ttf", "Arial Bold.ttf"), "Courier": ("Courier New.ttf", "Courier New Bold.ttf"),
             "Hand": ("Bradley Hand Bold.ttf", "Bradley Hand Bold.ttf")}[face]
    return ImageFont.truetype(SUP + files[1 if bold else 0], size)


def wrap(text: str, width: int = 82) -> list[str]:
    out: list[str] = []
    for para in text.split("\n"):
        if not para.strip():
            out.append("")
            continue
        line = ""
        for w in para.split():
            if len(line) + len(w) + 1 > width:
                out.append(line)
                line = w
            else:
                line = (line + " " + w).strip()
        out.append(line)
    return out


def page_image(lines: list[str], face: str = "Arial", header: str | None = None, size: int = 24) -> Image.Image:
    W, H = 1240, 1754
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    y = 70
    if header:
        d.text((60, 30), header, fill=(40, 40, 40), font=font(18, face="Courier"))
        y = 110
    for raw in lines:
        bold = raw.startswith("# ")
        text = raw[2:] if bold else raw
        if text:
            d.text((100, y), text, fill=(20, 20, 20), font=font(size + (6 if bold else 0), bold, face))
        y += int(size * 1.5) if text else 20
        if y > H - 120:
            break
    d.text((100, H - 70), FOOT, fill=(120, 120, 120), font=font(16))
    return img


def stamp(img: Image.Image, text: str) -> Image.Image:
    """Red received stamp, slightly rotated."""
    layer = Image.new("RGBA", (420, 150), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle((4, 4, 416, 146), radius=10, outline=(210, 30, 36, 255), width=6)
    for i, t in enumerate(text.split("\n")):
        d.text((30, 22 + i * 54), t, fill=(200, 25, 30, 255), font=font(40, True, "Courier"))
    layer = layer.rotate(-7, expand=True, resample=Image.BICUBIC)
    img = img.convert("RGBA")
    img.alpha_composite(layer, (img.width - layer.width - 90, 1180))
    return img.convert("RGB")


def photo(img: Image.Image, rotate: float = 0.6, blur: float = 0.45) -> Image.Image:
    img = img.rotate(rotate, fillcolor=(232, 230, 224), resample=Image.BICUBIC)
    return img.filter(ImageFilter.GaussianBlur(blur))


def fax(img: Image.Image) -> Image.Image:
    g = ImageOps.grayscale(img).rotate(0.35, fillcolor=255)
    px = g.load()
    for _ in range(2500):
        px[R.randrange(g.width), R.randrange(g.height)] = R.choice((0, 255))
    return g.point(lambda p: 0 if p < 150 else 255, "1").convert("L")


def pdf_bytes(pages: list[list[str]]) -> bytes:
    """Minimal text-layer PDF (Helvetica, WinAnsi)."""
    objs: list[bytes] = []

    def esc(s: str) -> bytes:
        b = s.encode("cp1252", "replace")
        return b.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")

    contents = []
    for lines in pages:
        y, ops = 790, [b"BT"]
        for text in lines + ["", FOOT]:
            bold = text.startswith("# ")
            t = text[2:] if bold else text
            size = 13 if bold else 10
            if t:
                ops.append(b"/F%d %d Tf 1 0 0 1 60 %d Tm (" % (2 if bold else 1, size, y) + esc(t) + b") Tj")
            y -= int(size * 1.55) if t else 8
            if y < 50:
                break
        ops.append(b"ET")
        contents.append(b"\n".join(ops))
    n = len(pages)
    page_ids = [5 + 2 * i for i in range(n)]
    objs.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    objs.append(b"<< /Type /Pages /Kids [" + b" ".join(b"%d 0 R" % p for p in page_ids) + b"] /Count %d >>" % n)
    objs.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    objs.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")
    for i, c in enumerate(contents):
        objs.append(b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> "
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
    return bytes(out)


def paginate(lines: list[str], per: int = 44) -> list[list[str]]:
    return [lines[i:i + per] for i in range(0, len(lines), per)] or [[]]


# ------------------------------------------------------------------ writers
def _record(path: Path, kind: str, ws: str, doc_type: str) -> None:
    MANIFEST.append({"path": str(path.relative_to(OUT)), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                     "kind": kind, "workspace": ws, "doc_type": doc_type})


def w_pdf(folder: Path, name: str, text: str, ws: str, doc_type: str) -> None:
    p = folder / name
    p.write_bytes(pdf_bytes(paginate(wrap(text))))
    _record(p, "pdf", ws, doc_type)


def w_scan(folder: Path, name: str, text: str, ws: str, doc_type: str, per: int = 36) -> None:
    """Image-only PDF: only OCR can read it."""
    pages = [fax(page_image(chunk)).convert("RGB") for chunk in paginate(wrap(text, 74), per)]
    p = folder / name
    pages[0].save(p, save_all=True, append_images=pages[1:], resolution=150)
    _record(p, "pdf", ws, doc_type)


def w_img(folder: Path, name: str, text: str, ws: str, doc_type: str, look: str = "photo", stamp_text: str | None = None) -> None:
    img = page_image(wrap(text, 74)[:40])
    if stamp_text:
        img = stamp(img, stamp_text)
    img = photo(img) if look == "photo" else fax(img).convert("RGB")
    p = folder / name
    if name.endswith(".jpg"):
        img.save(p, quality=82)
    else:
        img.save(p)
    _record(p, "image", ws, doc_type)


def w_text(folder: Path, name: str, text: str, ws: str, doc_type: str) -> None:
    p = folder / name
    p.write_text(text.rstrip() + "\n\n" + FOOT + "\n", encoding="utf-8")
    _record(p, "text", ws, doc_type)


def w_eml(folder: Path, name: str, frm: str, to: str, subject: str, when: date, body: str, ws: str,
          reply_to: str | None = None) -> None:
    m = EmailMessage()
    m["From"], m["To"], m["Subject"] = frm, to, subject
    m["Date"] = format_datetime(datetime(when.year, when.month, when.day, 9 + R.randrange(8), R.randrange(60), tzinfo=timezone.utc))
    m["Message-ID"] = f"<{hashlib.md5((name + subject).encode()).hexdigest()[:16]}@demo.example>"
    if reply_to:
        m["In-Reply-To"] = reply_to
    m["X-Demo"] = "fiktiv"
    m.set_content(body.rstrip() + "\n\n-- \n" + FOOT + "\n")
    p = folder / name
    p.write_bytes(bytes(m))
    _record(p, "email", ws, "email")


def w_csv(folder: Path, name: str, rows: list[list], ws: str, doc_type: str) -> None:
    p = folder / name
    with p.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";")
        w.writerows(rows)
        w.writerow([FOOT])
    _record(p, "text", ws, doc_type)


def d(s: str) -> date:
    return date.fromisoformat(s)


def de(x: date) -> str:
    return x.strftime("%d.%m.%Y")


def eur(v: float) -> str:
    return f"{v:,.2f} €".replace(",", "X").replace(".", ",").replace("X", ".")


# ------------------------------------------------------------------ the firm
FIRM = {"id": "kanzlei-hartmann", "name": "Kanzlei Hartmann", "street": "Kurfürstendamm 214, 10719 Berlin",
        "email": "kanzlei@hartmann-recht.example", "lawyer": "Dr. Johanna Hartmann", "short": "RAin Dr. Hartmann",
        "staff": ["RA Lukas Brenner", "ReFa Miriam Lang"],
        "iban": "DE89 3704 0044 0532 0130 00"}

LETTERHEAD = f"{FIRM['name']} · Rechtsanwälte · {FIRM['street']}"

MATTERS = [
    {"id": "m_2026-0417", "slug": "2026-0417_schneider-baufix", "ref": "12 O 345/26", "court": "Landgericht Berlin",
     "chamber": "12. Zivilkammer", "title": "Schneider ./. Baufix GmbH", "area": "Werkvertrag · Wasserschaden",
     "client": ("Anna Schneider", "person", "Pestalozzistraße 31, 10625 Berlin"),
     "opponent": ("Baufix GmbH", "org", "Industriestraße 8, 12099 Berlin"), "officer": "Jens Kramer",
     "opp_counsel": "RAin Dr. Claudia Vogt", "amount": 8400.00, "opened": "2026-03-21", "hero": True},
    {"id": "m_2026-0421", "slug": "2026-0421_brandt-nordlicht", "ref": "4 Ca 1182/26", "court": "Arbeitsgericht Hamburg",
     "chamber": "4. Kammer", "title": "Brandt ./. Nordlicht Logistik GmbH", "area": "Kündigungsschutz",
     "client": ("Tobias Brandt", "person", "Eppendorfer Weg 112, 20259 Hamburg"),
     "opponent": ("Nordlicht Logistik GmbH", "org", "Am Kaiserkai 10, 20457 Hamburg"), "officer": "Henrike Lorenzen",
     "opp_counsel": "RA Malte Petersen", "amount": 14250.00, "opened": "2026-11-02"},
    {"id": "m_2026-0388", "slug": "2026-0388_hoffmann-nordwohn", "ref": "67 C 211/26", "court": "Amtsgericht Charlottenburg",
     "chamber": "Abteilung 67", "title": "Hoffmann ./. Nordwohn Immobilien GmbH", "area": "Mietminderung",
     "client": ("Sabine Hoffmann", "person", "Knesebeckstraße 44, 10623 Berlin"),
     "opponent": ("Nordwohn Immobilien GmbH", "org", "Friedrichstraße 90, 10117 Berlin"), "officer": "Rainer Albrecht",
     "opp_counsel": "RA Felix Stein", "amount": 2310.00, "opened": "2026-06-14"},
    {"id": "m_2026-0402", "slug": "2026-0402_lindqvist-autohaus", "ref": "23 O 98/26", "court": "Landgericht Berlin",
     "chamber": "23. Zivilkammer", "title": "Lindqvist ./. Autohaus Westend GmbH", "area": "Kaufrecht · Mangel Fahrzeug",
     "client": ("Erik Lindqvist", "person", "Heerstraße 19, 14052 Berlin"),
     "opponent": ("Autohaus Westend GmbH", "org", "Kaiserdamm 77, 14057 Berlin"), "officer": "Bernd Wagner",
     "opp_counsel": "RA Dr. Moritz Engel", "amount": 23900.00, "opened": "2026-07-08"},
    {"id": "m_2025-0351", "slug": "2025-0351_kita-sonnenhof-planbau", "ref": "9 O 412/25", "court": "Landgericht Potsdam",
     "chamber": "9. Zivilkammer", "title": "Kita Sonnenhof e.V. ./. Planbau Nord GmbH", "area": "Baumängel",
     "client": ("Kita Sonnenhof e.V.", "org", "Am Neuen Garten 3, 14469 Potsdam"),
     "opponent": ("Planbau Nord GmbH", "org", "Zeppelinstraße 120, 14471 Potsdam"), "officer": "Gerd Wilke",
     "opp_counsel": "RA Jan Fischer", "amount": 61800.00, "opened": "2025-10-20", "sub": "Baufix GmbH"},
    {"id": "m_2026-0440", "slug": "2026-0440_nachlass-weber", "ref": "61 VI 733/26", "court": "Amtsgericht Schöneberg",
     "chamber": "Nachlassgericht", "title": "Nachlass Helmut Weber", "area": "Erbschein",
     "client": ("Katrin Weber", "person", "Grunewaldstraße 5, 10823 Berlin"),
     "opponent": ("Michael Weber", "person", "Bahnhofstraße 2, 82319 Starnberg"), "officer": None,
     "opp_counsel": "RA Stefan Huber", "amount": 0.0, "opened": "2026-09-01"},
    {"id": "m_2026-0399", "slug": "2026-0399_software-nord-vertrag", "ref": "B-2026-031", "court": None,
     "chamber": None, "title": "Software Nord GmbH · Rahmenvertrag Jansen B.V.", "area": "Vertragsprüfung DE/EN",
     "client": ("Software Nord GmbH", "org", "Speicherstraße 4, 44147 Dortmund"),
     "opponent": ("Jansen Systems B.V.", "org", "Herengracht 182, 1016 BR Amsterdam"), "officer": "Pieter Jansen",
     "opp_counsel": "mr. Lotte de Vries", "amount": 186000.00, "opened": "2026-08-12"},
    {"id": "m_2026-0356", "slug": "2026-0356_krause-unfall", "ref": "B-2026-044", "court": None,
     "chamber": None, "title": "Krause · Verkehrsunfall A100", "area": "Verkehrsunfall · Versicherung",
     "client": ("Martin Krause", "person", "Sonnenallee 210, 12059 Berlin"),
     "opponent": ("Allgemeine Kraftversicherung AG", "org", "Leopoldstraße 31, 80802 München"), "officer": "Dr. Ulrike Hahn",
     "opp_counsel": None, "amount": 6730.00, "opened": "2026-05-19"},
]

COLLEAGUES = ["Petra Albers", "Dipl.-Ing. Konrad Roth", "Dr. Ingo Pohl", "Frank Meier", "Elke Sommer", "Uwe Kessler"]


def ws_json(folder: Path, m: dict) -> None:
    team = ["dr.hartmann", "refa.lang"] + (["ra.brenner"] if m["id"] not in ("m_2026-0440",) else [])
    parties = [{"role": "client", "name": m["client"][0], "type": m["client"][1]},
               {"role": "opponent", "name": m["opponent"][0], "type": m["opponent"][1]}]
    if m.get("court"):
        parties.append({"role": "court", "name": m["court"], "type": "org"})
    if m.get("opp_counsel"):
        parties.append({"role": "counsel", "name": m["opp_counsel"], "type": "person"})
    (folder / "workspace.json").write_text(json.dumps({
        "_id": m["id"], "type": "matter", "title": m["title"], "ref": m["ref"], "court": m.get("court"),
        "area": m["area"], "opened": m["opened"], "parties": parties, "team": team, "amount": m["amount"]},
        ensure_ascii=False, indent=1))


def head(m: dict, to: tuple[str, str], when: date, subject: str) -> str:
    return (f"{LETTERHEAD}\n\n{to[0]}\n{to[1]}\n\nBerlin, den {de(when)}\n\n"
            f"Unser Zeichen: {m['slug'][:9]} · Az. {m['ref']}\n\n# {subject}\n")


def gen_hero(folder: Path, m: dict) -> None:
    """12 O 345/26: the story the demo tells. Facts planted on purpose (PLAN.md 7.2)."""
    ws = m["id"]
    w_text(folder, "2026-03-15_email_mandantin_wasserschaden.txt",
           "Von: Anna Schneider <a.schneider@mail.example>\nAn: kanzlei@hartmann-recht.example\nDatum: 15.03.2026\n"
           "Betreff: Wasserschaden in meiner Wohnung\n\nSehr geehrte Frau Dr. Hartmann,\n\n"
           "am 14.03.2026 ist in meiner Küche Wasser aus der Wand gelaufen. Meine Nachbarin hat das Wasser als Erste "
           "entdeckt und kann das bestätigen. Die Firma Baufix GmbH hatte im Januar 2025 die Leitungen erneuert.\n"
           "Der Parkettboden ist ruiniert, die Küche muss teilweise ersetzt werden.\n\nViele Grüße\nAnna Schneider", ws, "email")
    w_pdf(folder, "2026-03-25_mandatsvereinbarung_schneider.pdf",
          head(m, m["client"][::2], d("2026-03-25"), "Mandatsvereinbarung und Vollmacht") +
          f"\nFrau Anna Schneider beauftragt die Kanzlei Hartmann mit der Geltendmachung von Schadensersatz gegen die "
          f"Baufix GmbH wegen des Wasserschadens vom 14.03.2026.\nVergütung nach RVG. Gegenstandswert vorläufig {eur(8400)}.\n\n"
          f"Berlin, 25.03.2026\n\nAnna Schneider                     {FIRM['lawyer']}", ws, "engagement")
    w_pdf(folder, "2026-04-02_protokoll_ortstermin.pdf",
          head(m, ("Handakte", ""), d("2026-04-02"), "Protokoll Ortstermin Pestalozzistraße 31") +
          "\nAnwesend: Frau Schneider, Herr Jens Kramer (Baufix GmbH), Frau Petra Albers als Zeugin, die den Schaden "
          "zuerst gesehen hat, RAin Dr. Hartmann.\n\nFeuchtigkeit an der Küchenwand links neben der Spüle, Messwerte bis "
          "84 Digits. Herr Kramer erklärt, die Leitung sei fachgerecht verlegt worden. Frau Albers schildert, sie habe "
          "am 14.03.2026 gegen 7:30 Uhr Wasser im Treppenhaus bemerkt und sofort die Hausverwaltung angerufen.", ws, "site_report")
    w_pdf(folder, "2026-05-06_klageschrift_schneider_baufix.pdf",
          f"{LETTERHEAD}\n\nAn das Landgericht Berlin\nLittenstraße 12–17, 10179 Berlin\n\nBerlin, den 06.05.2026\n\n# Klage\n\n"
          f"der Frau Anna Schneider, Pestalozzistraße 31, 10625 Berlin – Klägerin –\nProzessbevollmächtigte: Kanzlei Hartmann\n\n"
          f"gegen die Baufix GmbH, Industriestraße 8, 12099 Berlin, vertreten durch den Geschäftsführer Jens Kramer – Beklagte –\n\n"
          f"wegen Schadensersatz aus Werkvertrag. Streitwert: {eur(8400)}\n\nWir beantragen, die Beklagte zu verurteilen, "
          f"an die Klägerin {eur(8400)} nebst Zinsen in Höhe von 5 Prozentpunkten über dem Basiszinssatz seit Rechtshängigkeit zu zahlen.\n\n"
          "# Begründung\n\nDie Beklagte hat im Januar 2025 in der Wohnung der Klägerin die Wasserleitungen der Küche erneuert. "
          "Am 14.03.2026 trat Wasser aus der Küchenwand aus. Ursache ist ein gerissener Pressfitting der Beklagten.\n"
          "Beweis: Zeugnis der Petra Albers, zu laden über die Klägerin.\nBeweis: Sachverständigengutachten.\n\n"
          "Der Schaden setzt sich zusammen aus Parkett 4.980,00 €, Küchenfront 2.640,00 € und Trocknung 780,00 €.\n\n"
          f"{FIRM['lawyer']}\nRechtsanwältin", ws, "complaint")
    w_pdf(folder, "2026-07-20_klageerwiderung_baufix.pdf",
          "Dr. Claudia Vogt · Rechtsanwältin · Kantstraße 60, 10627 Berlin\n\nAn das Landgericht Berlin\n\n"
          "Berlin, den 20.07.2026\n\nIn dem Rechtsstreit Schneider ./. Baufix GmbH\nAz. 12 O 345/26\n\n# Klageerwiderung\n\n"
          "Namens und in Vollmacht der Beklagten, vertreten durch den Geschäftsführer Jens Kramer, beantragen wir, die Klage abzuweisen.\n\n"
          "Der Wasseraustritt beruht nicht auf Arbeiten der Beklagten. Ursache ist ein von der Mieterin selbst angeschlossener "
          "Waschmaschinenschlauch. Die Leitungen wurden fachgerecht verpresst und abgedrückt.\n"
          "Die Schadenshöhe wird bestritten, insbesondere der Betrag für die Küchenfront von 2.460,00 €.\n\n"
          "Dr. Claudia Vogt\nRechtsanwältin", ws, "pleading")
    gutachten = [
        "# Gutachten zum Wasserschaden Pestalozzistraße 31, 10625 Berlin",
        "Auftraggeber: Landgericht Berlin, Az. 12 O 345/26", "Sachverständiger: Dipl.-Ing. Konrad Roth", "",
    ]
    for page in range(1, 18):
        gutachten += [f"# Seite {page}", f"Abschnitt {page}: Befund und Messung im Bereich Küche, Raumachse {page}.",
                      "Die Feuchtemessung erfolgte mit einem kapazitiven Messgerät in einem Raster von 20 cm.",
                      "Die Werte lagen im Bereich der Wandfläche zwischen 40 und 90 Digits.", ""]
        if page == 9:
            gutachten += ["Nach eigener Aussage bemerkte die Zeugin Petra Albers, Nachbarin im 2. OG, den Wasseraustritt",
                          "am 14.03.2026 gegen 7:30 Uhr und informierte die Hausverwaltung.", ""]
        if page == 14:
            gutachten += ["Ergebnis: Ursache ist ein gerissener Pressfitting DN 15 aus der Sanierung im Januar 2025.",
                          "Ein Waschmaschinenschlauch war nicht angeschlossen; der Anschluss war verschlossen.", ""]
    w_scan(folder, "2026-12-04_gutachten_wasserschaden_roth_scan.pdf", "\n".join(gutachten), ws, "expert_report", per=14)
    w_pdf(folder, "2026-12-11_ladung_muendliche_verhandlung.pdf",
          "Landgericht Berlin · 12. Zivilkammer · Littenstraße 12–17, 10179 Berlin\n\nAz. 12 O 345/26\n\nBerlin, den 11.12.2026\n\n"
          "# Ladung zum Termin\n\nIn dem Rechtsstreit Schneider ./. Baufix GmbH wird Termin zur mündlichen Verhandlung bestimmt auf\n\n"
          "Mittwoch, den 03.02.2027, 10:30 Uhr, Saal 2104.\n\nDas persönliche Erscheinen der Klägerin wird angeordnet.\n\n"
          "Auf Anordnung\nJustizbeschäftigte", ws, "summons")
    w_pdf(folder, "2026-11-30_rechnung_sachverstaendiger_roth.pdf",
          "Dipl.-Ing. Konrad Roth · Sachverständiger für Feuchteschäden · Hauptstraße 9, 10827 Berlin\n\n"
          "An Kanzlei Hartmann\n\nRechnung Nr. 2026-118 vom 30.11.2026\nAz. 12 O 345/26\n\n"
          f"Ortstermin und Gutachten, pauschal {eur(1840)}\n\nZahlbar binnen 14 Tagen auf IBAN DE12 1001 0010 0987 6543 21.", ws, "invoice")
    # the planted contradiction: 2.640 vs 2.460 for the kitchen front (complaint vs pleading)


GENERIC_SUBJECTS = [
    ("Sachstandsanfrage", "wir bitten um kurze Mitteilung zum Sachstand und ob noch Unterlagen benötigt werden."),
    ("Terminabstimmung", "wir schlagen für eine Besprechung den {d} um 14:00 Uhr in unserer Kanzlei vor."),
    ("Unterlagen nachgereicht", "anbei erhalten Sie die angeforderten Unterlagen zu Ihrer Kenntnisnahme."),
    ("Rückfrage zur Rechnung", "zur Rechnung vom {d} haben wir eine Rückfrage zur Position Auslagen."),
    ("Vergleichsbereitschaft", "unsere Mandantschaft wäre grundsätzlich bereit, über eine vergleichsweise Lösung zu sprechen."),
    ("Fristverlängerung", "wir beantragen, die laufende Frist um zwei Wochen zu verlängern; die Unterlagen liegen noch nicht vollständig vor."),
    ("Kostenvorschuss", "wir bitten um Zahlung eines Kostenvorschusses in Höhe von {a} auf das unten genannte Konto."),
    ("Akteneinsicht", "wir beantragen Akteneinsicht und bitten um Übersendung der Akte in elektronischer Form."),
]
NOTES = [
    "Telefonat mit {c}: Mandant(in) berichtet, dass die Gegenseite sich bisher nicht gemeldet hat. Wiedervorlage in einer Woche.",
    "Aktennotiz: Unterlagen gesichtet. Es fehlen noch die Belege zu den Kosten. Mandant(in) wird sie per E-Mail schicken.",
    "Besprechung mit {c}: Strategie erörtert. Ziel ist eine Einigung vor dem Termin, sonst streitige Verhandlung.",
    "Rückruf {o}: Gegenseite prüft das Angebot intern, Antwort bis Ende des Monats zugesagt.",
    "Wiedervorlage: Zahlungseingang prüfen. Bei Ausbleiben Mahnung mit Fristsetzung von 10 Tagen.",
]


LAST_DAY = date(2026, 12, 16)  # nothing in the archive is dated after the day before the demo


def gen_matter(folder: Path, m: dict, scale: float) -> None:
    ws = m["id"]
    opened = d(m["opened"])
    client, opp = m["client"], m["opponent"]
    n_mail = int(16 * scale)
    prev = None
    for i in range(n_mail):
        when = opened + timedelta(days=7 + i * 9 + R.randrange(4))
        if when > LAST_DAY:
            break
        subj, line = GENERIC_SUBJECTS[(i + len(m["id"])) % len(GENERIC_SUBJECTS)]
        line = line.format(d=de(when + timedelta(days=6)), a=eur(round(m["amount"] * 0.1 or 500, -1)))
        to_client = i % 2 == 0
        frm = f"{FIRM['short']} <kanzlei@hartmann-recht.example>"
        to = (f"{client[0]} <post@{client[0].split()[-1].lower()}.example>" if to_client
              else f"{m['opp_counsel'] or opp[0]} <post@gegenseite.example>")
        body = (f"Sehr geehrte{'r' if to_client and client[1] == 'person' else ''} "
                f"{'Frau' if client[0].split()[0] in ('Anna', 'Sabine', 'Katrin') and to_client else 'Damen und Herren'},\n\n"
                f"in der Sache {m['title']} (Az. {m['ref']}) {line}\n\nMit freundlichen Grüßen\n{FIRM['short']}")
        w_eml(folder, f"{when.isoformat()}_email_{i:02d}_{subj.lower().replace(' ', '-')}.eml", frm, to,
              f"{subj} · {m['title']} · {m['ref']}", when, body, ws, reply_to=prev)
        prev = f"<{i}@demo.example>"
    for i in range(int(6 * scale)):
        when = opened + timedelta(days=3 + i * 17)
        if when > LAST_DAY:
            break
        w_text(folder, f"{when.isoformat()}_aktennotiz_{i:02d}.md",
               f"# Aktennotiz {m['ref']}\n\n{de(when)} · {FIRM['staff'][i % 2]}\n\n" +
               NOTES[i % len(NOTES)].format(c=client[0], o=m["opp_counsel"] or opp[0]), ws, "file_note")
    for i in range(int(4 * scale)):
        when = opened + timedelta(days=30 + i * 30)
        if when > LAST_DAY:
            break
        amt = round(180 + R.random() * 1400, 2)
        w_pdf(folder, f"{when.isoformat()}_rechnung_{i:02d}.pdf",
              f"{COLLEAGUES[(i + 2) % len(COLLEAGUES)]} · Gutachten und Auslagen\n\nAn Kanzlei Hartmann\n\n"
              f"Rechnung Nr. {when.year}-{100 + i * 7} vom {de(when)}\nAz. {m['ref']}\n\nLeistung pauschal {eur(amt)}\n"
              f"Zahlbar binnen 14 Tagen auf IBAN DE{R.randrange(10, 99)} 1001 0010 0{R.randrange(100, 999)} 4{R.randrange(100, 999)} 21.",
              ws, "invoice")
    # the opponent's letter: officer named on the letterhead (graph edge officer_of)
    when = opened + timedelta(days=21)
    officer = f"Geschäftsführer: {m['officer']}" if m.get("officer") and opp[1] == "org" else ""
    w_pdf(folder, f"{when.isoformat()}_schreiben_gegenseite.pdf",
          f"{opp[0]} · {opp[2]}\n{officer}\n\nAn Kanzlei Hartmann\n\n{de(when)}\n\nIhr Zeichen: Az. {m['ref']}\n\n"
          f"# Ihr Schreiben in Sachen {m['title']}\n\nWir weisen die geltend gemachten Ansprüche zurück. "
          f"Eine Zahlung von {eur(m['amount'])} kommt nicht in Betracht.\n\nMit freundlichen Grüßen\n{opp[0]}", ws, "letter")
    # a court or third-party letter with a deadline (deadline extraction)
    if m.get("court"):
        when = opened + timedelta(days=40)
        w_pdf(folder, f"{when.isoformat()}_verfuegung_{m['court'].split()[0].lower()}.pdf",
              f"{m['court']} · {m['chamber']}\n\nAz. {m['ref']}\n\n{de(when)}\n\n# Verfügung\n\n"
              f"In dem Verfahren {m['title']} wird der Gegenseite aufgegeben, binnen einer Frist von drei Wochen "
              f"nach Zustellung schriftlich Stellung zu nehmen.", ws, "court_order")
    # a photographed page
    when = opened + timedelta(days=12)
    w_img(folder, f"{when.isoformat()}_foto_beleg.jpg",
          f"# Beleg zu {m['title']}\n\nAz. {m['ref']}\n\nDatum {de(when)}\n\nBetrag {eur(m['amount'] * 0.07 + 40)}\n\n"
          f"Ausgestellt für {client[0]}", ws, "receipt")
    w_csv(folder, f"{opened.isoformat()}_kostenaufstellung.csv",
          [["Position", "Betrag EUR"], ["Hauptforderung", f"{m['amount']:.2f}"],
           ["Zinsen", f"{m['amount'] * 0.05:.2f}"], ["Vorgerichtliche Kosten", f"{m['amount'] * 0.0613:.2f}"]], ws, "cost_table")
    if m.get("sub"):  # Baufix again, as subcontractor (conflict check finds it in two matters)
        w_pdf(folder, f"{(opened + timedelta(days=50)).isoformat()}_subunternehmer_baufix.pdf",
              f"Planbau Nord GmbH · {opp[2]}\n\n{de(opened + timedelta(days=50))}\n\nAz. {m['ref']}\n\n# Nachunternehmer\n\n"
              "Die Sanitärarbeiten im Kita-Neubau wurden durch unseren Nachunternehmer Baufix GmbH, Industriestraße 8, "
              "12099 Berlin, ausgeführt. Ansprechpartner dort ist der Geschäftsführer Jens Kramer.", ws, "letter")
    if m["id"] == "m_2026-0421":  # a three-week deadline in the dismissal matter
        w_pdf(folder, "2026-11-30_kuendigung_nordlicht.pdf",
              "Nordlicht Logistik GmbH · Am Kaiserkai 10, 20457 Hamburg\nGeschäftsführerin: Henrike Lorenzen\n\n"
              "Herrn Tobias Brandt\nEppendorfer Weg 112, 20259 Hamburg\n\nHamburg, den 30.11.2026\n\n# Ordentliche Kündigung\n\n"
              "hiermit kündigen wir das mit Ihnen bestehende Arbeitsverhältnis ordentlich und fristgerecht zum 31.01.2027.\n"
              "Zugegangen am 30.11.2026. Die Kündigungsschutzklage ist binnen drei Wochen nach Zugang zu erheben.", ws, "termination")
    if m["id"] == "m_2026-0399":  # English text in the contract matter
        w_pdf(folder, "2026-08-12_framework_agreement_draft_en.pdf",
              "# Framework Agreement (draft)\n\nbetween Software Nord GmbH, Speicherstraße 4, 44147 Dortmund, Germany\n"
              "and Jansen Systems B.V., Herengracht 182, 1016 BR Amsterdam, the Netherlands, represented by its director Pieter Jansen.\n\n"
              "1. Term. This agreement runs for 36 months. Either party may terminate with six months' notice.\n"
              "2. Liability. Liability is capped at EUR 186,000 per contract year, except for intent and gross negligence.\n"
              "3. Data protection. Personal data is processed only in the European Union. Any transfer outside the EU requires "
              "prior written consent.\n4. Governing law. German law applies; place of jurisdiction is Dortmund.", ws, "contract")


# ------------------------------------------------------------------ the practice
PRACTICE = {"id": "praxis-dr-krueger", "name": "Praxis Dr. Krüger", "doctor": "Dr. Anna Krüger",
            "street": "Schloßstraße 41, 12163 Berlin"}
PATIENTS = [
    ("P-1001", "Max Mustermann", "1971-04-12", "AOK Nordost", "A123456789"),
    ("P-1002", "Erika Musterfrau", "1958-09-03", "TK", "B234567891"),
    ("P-1003", "Klaus Becker", "1949-01-27", "Barmer", "C345678912"),
    ("P-1004", "Monika Schulz", "1983-06-18", "DAK", "D456789123"),
    ("P-1005", "Jürgen Wolf", "1966-11-30", "AOK Nordost", "E567891234"),
    ("P-1006", "Sabine Koch", "1990-02-14", "TK", "F678912345"),
    ("P-1007", "Thomas Richter", "1975-08-09", "IKK", "G789123456"),
    ("P-1008", "Ursula Klein", "1944-12-01", "Barmer", "H891234567"),
    ("P-1009", "Peter Neumann", "1987-03-22", "DAK", "J912345678"),
    ("P-1010", "Heike Schwarz", "1962-07-15", "AOK Nordost", "K123459876"),
    ("P-1011", "Wolfgang Zimmermann", "1953-05-05", "TK", "L234561987"),
    ("P-1012", "Ingrid Braun", "1979-10-28", "IKK", "M345672198"),
]
LABS = [("HbA1c", "%", 4.0, 5.7), ("LDL", "mg/dl", 0, 116), ("Kreatinin", "mg/dl", 0.7, 1.2),
        ("TSH", "mU/l", 0.4, 4.0), ("Hämoglobin", "g/dl", 13.5, 17.5), ("CRP", "mg/l", 0, 5)]


def phantom(folder: Path, name: str, title: str, ws: str) -> None:
    """Synthetic phantom image (Shepp-Logan style ellipses). Not a patient image."""
    W = 512
    img = Image.new("L", (W, W + 60), 10)
    dr = ImageDraw.Draw(img)
    for cx, cy, rx, ry, v in [(256, 256, 200, 240, 200), (256, 256, 185, 225, 70), (200, 230, 40, 90, 30),
                              (312, 230, 32, 80, 30), (256, 140, 30, 30, 120), (256, 370, 18, 14, 150)]:
        dr.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=v)
    img = img.filter(ImageFilter.GaussianBlur(2))
    dr = ImageDraw.Draw(img)
    dr.text((14, W + 8), f"{title} · SYNTHETIC PHANTOM · not a patient image", fill=230, font=font(16))
    dr.text((14, W + 32), FOOT, fill=180, font=font(13))
    p = folder / name
    img.save(p)
    _record(p, "image", ws, "imaging")


def gen_patient(root: Path, pid: str, name: str, dob: str, kk: str, kvnr: str, i: int, scale: float) -> None:
    folder = root / f"{pid}_{name.lower().replace(' ', '-').replace('ü', 'ue').replace('ö', 'oe').replace('ä', 'ae')}"
    folder.mkdir(parents=True, exist_ok=True)
    ws = f"p_{pid}"
    (folder / "workspace.json").write_text(json.dumps({
        "_id": ws, "type": "patient", "title": name, "ref": pid, "dob": dob, "insurer": kk, "insurance_no": kvnr,
        "team": ["dr.krueger", "mfa.seidel"], "parties": [{"role": "patient", "name": name, "type": "person"}]},
        ensure_ascii=False, indent=1))
    base = d("2026-06-01") + timedelta(days=i * 5)
    hero = pid == "P-1001"
    # referrals
    for k in range(2):
        when = base + timedelta(days=k * 60)
        spec = ["Kardiologie", "Orthopädie", "Radiologie", "Endokrinologie"][(i + k) % 4]
        w_img(folder, f"{when.isoformat()}_ueberweisung_{spec.lower()}.png",
              f"# Überweisungsschein\n\nKrankenkasse: {kk}\nVersicherter: {name}\ngeb. am {de(d(dob))}\n"
              f"Versichertennr.: {kvnr}\n\nÜberweisung an: {spec}\nDatum: {de(when)}\nGültig bis: {de(when + timedelta(days=92))}\n\n"
              f"Diagnose: Abklärung, Verlaufskontrolle\n\n{PRACTICE['doctor']} · {PRACTICE['street']}", ws, "referral", look="photo")
    # labs
    vals = {}
    for k, when in enumerate([base + timedelta(days=10), base + timedelta(days=95)]):
        rows = []
        for lab, unit, lo, hi in LABS[:4 if not hero else 3]:
            v = round(R.uniform(lo * 0.9, hi * 1.35) if hi else R.uniform(0, 8), 1)
            if hero:
                v = {"HbA1c": [7.4, 7.9], "LDL": [162, 148], "Kreatinin": [0.9, 1.0]}[lab][k]
            vals.setdefault(lab, []).append(v)
            rows.append(f"{lab}: {str(v).replace('.', ',')} {unit} (Referenz {str(lo).replace('.', ',')}–{str(hi).replace('.', ',')} {unit})")
        w_pdf(folder, f"{when.isoformat()}_laborbefund.pdf",
              f"Labor Berlin-Mitte · Invalidenstraße 50, 10115 Berlin\n\nPatient: {name}, geb. {de(d(dob))}\n"
              f"Einsender: {PRACTICE['name']}\nEingang: {de(when)}\n\n# Laborbefund\n\n" + "\n".join(rows) +
              "\n\nDie Bewertung der Befunde obliegt dem behandelnden Arzt.", ws, "lab_report")
    w_csv(folder, f"{(base + timedelta(days=95)).isoformat()}_laborwerte.csv",
          [["Wert", "Messung 1", "Messung 2"]] + [[k, *[str(x) for x in v]] for k, v in vals.items()], ws, "lab_table")
    # letters
    when = base + timedelta(days=40)
    letter = (f"Klinikum Steglitz · Innere Medizin · Hindenburgdamm 30, 12203 Berlin\n\nAn {PRACTICE['doctor']}\n\n{de(when)}\n\n"
              f"# Entlassbrief\n\nWir berichten über {name}, geb. {de(d(dob))}, stationär vom {de(when - timedelta(days=4))} "
              f"bis {de(when)}.\nVerlauf komplikationslos. Medikation unverändert fortführen. Kontrolle in vier Wochen.")
    w_img(folder, f"{when.isoformat()}_entlassbrief_fax.png", letter, ws, "discharge_letter", look="fax")
    w_pdf(folder, f"{(when + timedelta(days=20)).isoformat()}_facharztbrief.pdf",
          letter.replace("Entlassbrief", "Facharztbrief").replace("stationär", "ambulant"), ws, "specialist_letter")
    w_pdf(folder, f"{(base + timedelta(days=50)).isoformat()}_medikationsplan.pdf",
          f"# Bundeseinheitlicher Medikationsplan\n\nfür {name}, geb. {de(d(dob))}\nausgedruckt von {PRACTICE['name']}\n\n"
          "Metformin 1000 mg · 1-0-1\nRamipril 5 mg · 1-0-0\nAtorvastatin 20 mg · 0-0-1", ws, "medication_plan")
    # insurer letter with a deadline (the "for the practice team" card)
    when = d("2026-12-10") if hero else base + timedelta(days=70)
    w_pdf(folder, f"{when.isoformat()}_schreiben_{kk.split()[0].lower()}.pdf",
          f"{kk} · Leistungsabteilung · Postfach 11 02 03, 10832 Berlin\n\nAn {PRACTICE['name']}\n\n{de(when)}\n\n"
          f"Versicherter: {name}, Versichertennr. {kvnr}\n\n# Anforderung von Unterlagen\n\n"
          f"Für die Prüfung der beantragten Leistung bitten wir um Übersendung des Entlassbriefs, des aktuellen Laborbefunds "
          f"und des Medikationsplans bis zum {de(when + timedelta(days=12))}.", ws, "insurer_letter")
    w_img(folder, f"{(base + timedelta(days=2)).isoformat()}_einwilligung_scan.jpg",
          f"# Einwilligung in die Datenverarbeitung\n\n{name}, geb. {de(d(dob))}\n\nIch willige ein, dass meine Befunde "
          f"in der Praxis gespeichert und an mitbehandelnde Ärzte übermittelt werden. Die Daten verlassen die Praxis nicht.\n\n"
          f"Berlin, {de(base + timedelta(days=2))}        Unterschrift", ws, "consent", look="photo")
    w_text(folder, f"{(base + timedelta(days=80)).isoformat()}_terminnotiz.md",
           f"# Terminnotiz {pid}\n\n{name}: Kontrolltermin am {de(base + timedelta(days=110))} um 09:15 Uhr. "
           f"Vorher nüchtern Blutabnahme.", ws, "appointment")
    if hero or i % 3 == 0:
        when = d("2026-11-18") if hero else base + timedelta(days=30)
        phantom(folder, f"{when.isoformat()}_mrt_knie_links_phantom.png", f"MRT Knie links {de(when)}", ws)
        w_pdf(folder, f"{(when + timedelta(days=2)).isoformat()}_radiologiebefund.pdf",
              f"Radiologie am Rathaus · Rathausstraße 2, 12105 Berlin\n\nPatient: {name}\n\n# Befund MRT Knie links vom {de(when)}\n\n"
              "Keine Fraktur. Leichter Gelenkerguss. Innenmeniskus mit degenerativer Signalveränderung im Hinterhorn.\n"
              "Empfehlung: klinische Verlaufskontrolle.", ws, "imaging_report")


# ------------------------------------------------------------------ inbox and live drops
def gen_inbox(root: Path) -> None:
    inbox = root / "_posteingang"
    inbox.mkdir(parents=True, exist_ok=True)
    for i, m in enumerate(MATTERS):
        when = d("2026-12-14") + timedelta(days=i % 3)
        w_pdf(inbox, f"posteingang_{i:02d}_{m['slug'][10:]}.pdf",
              f"{m.get('court') or m['opponent'][0]}\n\n{de(when)}\n\nAz. {m['ref']}\n\n# Mitteilung\n\n"
              f"In der Sache {m['title']} übersenden wir anliegend die Abschrift zur Kenntnisnahme.", "_inbox", "letter")
    live = root / "_live"
    live.mkdir(parents=True, exist_ok=True)
    w_img(live, "2026-12-09_landgericht_verfuegung_foto.jpg",
          "Landgericht Berlin · 12. Zivilkammer\n\nAz. 12 O 345/26\n\n# Verfügung\n\nIn dem Rechtsstreit Schneider ./. Baufix GmbH\n\n"
          "Der Beklagten wird aufgegeben, binnen einer Frist von zwei Wochen nach Zustellung schriftlich Stellung zu "
          "nehmen.\n\nBerlin, den 02.12.2026\n\nRichterin am Landgericht Dr. Seifert", "_inbox", "court_order",
          stamp_text="EINGEGANGEN\n09. DEZ. 2026")
    w_eml(live, "2026-12-17_anfrage_jens_kramer.eml", "Jens Kramer <j.kramer@kramer-holding.example>",
          "kanzlei@hartmann-recht.example", "Anfrage Mandat Mietstreit Gewerbeeinheit", d("2026-12-17"),
          "Sehr geehrte Damen und Herren,\n\nich möchte Sie in einer Streitigkeit um eine Gewerbeeinheit in Berlin-Mitte "
          "beauftragen. Wann wäre ein erstes Gespräch möglich?\n\nMit freundlichen Grüßen\nJens Kramer", "_inbox")


QA = [
    {"q": "Welche Zeugin hat den Wasserschaden gesehen?", "answer": "Petra Albers", "file": "2026-12-04_gutachten_wasserschaden_roth_scan.pdf"},
    {"q": "Was sagt Baufix zur Ursache des Wasserschadens?", "answer": "Waschmaschinenschlauch", "file": "2026-07-20_klageerwiderung_baufix.pdf"},
    {"q": "Wann ist die mündliche Verhandlung?", "answer": "03.02.2027", "file": "2026-12-11_ladung_muendliche_verhandlung.pdf"},
    {"q": "12 O 345/26 Klage", "answer": "Klageschrift", "file": "2026-05-06_klageschrift_schneider_baufix.pdf"},
    {"q": "Wer ist Geschäftsführer der Baufix GmbH?", "answer": "Jens Kramer", "file": "2026-07-20_klageerwiderung_baufix.pdf"},
    {"q": "liability cap framework agreement", "answer": "EUR 186,000", "file": "2026-08-12_framework_agreement_draft_en.pdf"},
    {"q": "Kündigungsschutzklage Frist Brandt", "answer": "drei Wochen", "file": "2026-11-30_kuendigung_nordlicht.pdf"},
    {"q": "HbA1c Max Mustermann", "answer": "7,9", "file": "laborbefund"},
    {"q": "Gutachten Rechnung Roth", "answer": "1.840,00", "file": "2026-11-30_rechnung_sachverstaendiger_roth.pdf"},
    {"q": "Nachunternehmer Kita Sanitär", "answer": "Baufix GmbH", "file": "subunternehmer_baufix.pdf"},
]


def main() -> None:
    global OUT, R
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="corpus")
    ap.add_argument("--seed", type=int, default=20261217)
    ap.add_argument("--per-matter", type=float, default=1.0, help="scale for the number of generic files per matter")
    a = ap.parse_args()
    OUT = Path(a.out).resolve()
    R = random.Random(a.seed)
    firm = OUT / FIRM["id"]
    firm.mkdir(parents=True, exist_ok=True)
    (firm / "org.json").write_text(json.dumps({k: v for k, v in FIRM.items() if k != "iban"}, ensure_ascii=False, indent=1))
    for m in MATTERS:
        folder = firm / m["slug"]
        folder.mkdir(parents=True, exist_ok=True)
        ws_json(folder, m)
        if m.get("hero"):
            gen_hero(folder, m)
        gen_matter(folder, m, a.per_matter)
    gen_inbox(firm)
    prax = OUT / PRACTICE["id"]
    prax.mkdir(parents=True, exist_ok=True)
    (prax / "org.json").write_text(json.dumps(PRACTICE, ensure_ascii=False, indent=1))
    for i, p in enumerate(PATIENTS):
        gen_patient(prax, *p, i=i, scale=a.per_matter)
    with (OUT / "MANIFEST.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["path", "sha256", "kind", "workspace", "doc_type"])
        w.writeheader()
        w.writerows(MANIFEST)
    (OUT / "QA.json").write_text(json.dumps(QA, ensure_ascii=False, indent=1))
    by: dict[str, int] = {}
    for r in MANIFEST:
        by[r["workspace"]] = by.get(r["workspace"], 0) + 1
    print(f"{len(MANIFEST)} files in {OUT}")
    for k, v in sorted(by.items()):
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
