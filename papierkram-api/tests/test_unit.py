"""Fast tests, no model servers needed."""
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
