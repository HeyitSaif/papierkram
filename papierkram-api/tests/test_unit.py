"""Fast tests, no model servers needed."""
import io
import shutil
from pathlib import Path

import pytest
from PIL import Image, ImageDraw, ImageFont

from papierkram import extract, ingest, search
from papierkram.media import detect_kind


def test_slugify_umlauts():
    assert ingest.slugify("Brief vom Finanzamt: Mahnung über 25,00 €") == "brief-vom-finanzamt-mahnung-ueber-25-00"
    assert ingest.slugify("") == "file"


def test_norm_id():
    assert ingest.norm_id("27/123/45678") == "2712345678"
    assert ingest.norm_id("RE-2026-11-0042") == "re2026110042"


def test_detect_kind():
    assert detect_kind("a.jpg", None)[0] == "image"
    assert detect_kind("a.pdf", None)[0] == "pdf"
    assert detect_kind("a.m4a", None)[0] == "audio"
    assert detect_kind("notes.md", None)[0] == "text"


def test_normalize_filters_refs_money_sender():
    v = extract.normalize({
        "sender": "unknown",
        "reference_ids": ["27/123/45678", "DE89 3704 0044 0532 0130 00", "15. Januar 2027", "09:30 Uhr", "LEA-2026-77341", "Mustermann"],
        "money": [{"amount": 0, "currency": "EUR", "what": "x"}, {"amount": 25, "currency": "EUR", "what": "fee"}],
        "deadlines": [{"date": "2027-01-15", "what": "file return"}, {"date": "soon", "what": "bad"}],
    })
    assert v["sender"] is None
    assert v["reference_ids"] == ["27/123/45678", "IBAN …3000", "LEA-2026-77341"]
    assert [m["amount"] for m in v["money"]] == [25]
    assert [d["date"] for d in v["deadlines"]] == ["2027-01-15"]


def test_mask_keeps_last_four():
    out = ingest.mask("IBAN DE89 3704 0044 0532 0130 00, WLAN-Passwort: geheim12345")
    assert "0532" not in out and out.count("3000") == 1
    assert "geheim" not in out and "2345" in out


def test_parse_plural_kind_category():
    p = search.parse("bring me my food menus")
    assert p["plural"] and p["soft_category"] == "food"
    p = search.parse("voice memo about the tax office")
    assert p["kind"] == "audio"
    p = search.parse("Rechnungen")
    assert p["pure_filter"]


def test_expand_de_en():
    ex = search.expand(["tax", "letter"])
    assert "steuer" in ex and "brief" in ex
    ex = search.expand(["Speisekarte"])
    assert "menu" in ex


def test_fts_query_quotes_and_prefix():
    assert search.fts_query(["27/123/45678"]) == '"27 123 45678"'
    assert search.fts_query(["food", "menu"]) == '"food" OR "menu"*'


# ---------------------------------------------------------------- Tesseract OCR (no model servers)
needs_tesseract = pytest.mark.skipif(not shutil.which("tesseract"), reason="tesseract not installed")
_FONT = "/System/Library/Fonts/Supplemental/Arial.ttf"


def page_png(lines: list[str]) -> bytes:
    """A white A4-ish page with big black text, like a clean scan."""
    img = Image.new("RGB", (1240, 1754), "white")
    d = ImageDraw.Draw(img)
    font = ImageFont.truetype(_FONT, 44) if Path(_FONT).exists() else ImageFont.load_default()
    for i, line in enumerate(lines):
        d.text((120, 160 + i * 90), line, fill="black", font=font)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


def scan_pdf(pages: list[list[str]]) -> bytes:
    imgs = [Image.open(io.BytesIO(page_png(p))).convert("RGB") for p in pages]
    buf = io.BytesIO()
    imgs[0].save(buf, "PDF", resolution=150, save_all=True, append_images=imgs[1:])
    return buf.getvalue()


@needs_tesseract
def test_ocr_image_reads_ids():
    from papierkram import media

    text, info = media.ocr_image(page_png(["Finanzamt Berlin", "Steuernummer: 27/123/45678", "Frist: 15.01.2027"]))
    assert "27/123/45678" in text and "15.01.2027" in text, text
    assert info["engine"] == "tesseract" and info["s"] < 5


@needs_tesseract
def test_ocr_pdf_reads_every_page(tmp_path):
    from papierkram import media

    pdf = tmp_path / "scan.pdf"
    pdf.write_bytes(scan_pdf([["Seite eins"], ["Anlage Kontoauszug"], ["Vertragsnummer QK-99812"]]))
    assert media.pdf_text(pdf)[0].strip() == ""  # really a scan: no text layer
    texts, info = media.ocr_pdf(pdf)
    assert info["pages"] == 3 and "QK-99812" in texts[2], texts


def test_title_never_borrows_from_the_prompt():
    name = "2026-12-10_diktat_hausarzt_mustermann.m4a"
    garbage = "Let me introduce you to the best food trucks. Blue Tocqueville is 352.80."
    assert extract.checked_title("Voice memo: call with the Finanzamt", garbage, name) == "Diktat hausarzt mustermann"
    assert extract.checked_title("Some title", "", name) == "Diktat hausarzt mustermann"
    assert extract.checked_title("", "Kurze Notiz für mich, Milch kaufen", "note.m4a") == "Note"
    real = "Finanzamt Musterstadt, Steuernummer 27/123/45678, Erinnerung an die Abgabe"
    assert extract.checked_title("Finanzamt reminder", real, "brief.pdf") == "Finanzamt reminder"
    assert "Finanzamt reminder" not in extract.system_prompt("2026-12-11")
    assert "call with the Finanzamt" not in extract.system_prompt("2026-12-11")
