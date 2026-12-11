"""End-to-end on a temp brain with the real local models: ingest -> extract -> file -> search.
Skipped when the model servers are down."""
from __future__ import annotations

import pytest

from conftest import FIXTURES, needs_fixtures, needs_models

pytestmark = [needs_models, needs_fixtures]


@pytest.fixture(scope="module")
def brain():
    from papierkram import config, ingest, store

    config.ensure_dirs()
    store.reset_connection()
    ids = {}
    for name, fixture in [("2026-11-28_brief_finanzamt.png", "letter_de.png"), ("longdoc.txt", "longdoc.txt"),
                          ("sprachnotiz.wav", "tts_de.wav")]:
        res, needs_bg = ingest.ingest_bytes(name, (FIXTURES / fixture).read_bytes())
        if needs_bg:
            ingest.process(res["id"])
        ids[fixture] = res["id"]
    return ids


def test_upload_is_searchable_and_filed(brain):
    from papierkram import config, store

    for item_id in brain.values():
        row = store.get_file(item_id)
        assert row["status"] in ("ready", "needs_review"), row["error"]
        assert (config.BRAIN.parent / row["path"]).exists()
        assert (config.BRAIN.parent / row["digest_path"]).exists()
    letter = store.get_file(brain["letter_de.png"])
    assert letter["category"] in ("tax", "letters")
    assert letter["path"].startswith(f"brain/{letter['category']}/2026-11/2026-11-28_")
    assert "| " in (config.BRAIN / "INDEX.md").read_text().splitlines()[-1]


def test_letter_verticals(brain):
    from papierkram import store

    v = store.verticals(store.get_file(brain["letter_de.png"]))
    refs = " ".join(v.get("reference_ids") or [])
    assert "27/123/45678" in refs
    assert any(d["date"] == "2027-01-15" for d in v.get("deadlines") or [])


def test_search_exact_ref(brain):
    from papierkram import search

    # longdoc.txt contains the same letter text, so two documents carry the Steuernummer -> many, both ref-id
    r = search.search("27/123/45678")
    by_id = {x["id"]: x for x in r["results"]}
    assert brain["letter_de.png"] in by_id and "ref-id" in by_id[brain["letter_de.png"]]["why"]
    assert r["mode"] == ("many" if "ref-id" in by_id.get(brain["longdoc.txt"], {}).get("why", []) else "single")


def test_search_nonsense_is_none(brain):
    from papierkram import search

    assert search.search("quantum chromodynamics lecture slides")["mode"] == "none"


def test_audio_has_timed_transcript(brain):
    from papierkram import search, store

    segs = store.q("SELECT start_s, text FROM chunks WHERE id=? AND start_s IS NOT NULL ORDER BY start_s",
                   (brain["tts_de.wav"],))
    assert segs, "no transcript segments"
    words = [w for w in segs[0]["text"].split() if len(w) > 4][:3]
    r = search.search(" ".join(words))
    ids = [x["id"] for x in r["results"]]
    assert brain["tts_de.wav"] in ids
    hit = next(x for x in r["results"] if x["id"] == brain["tts_de.wav"]).get("hit") or {}
    assert hit.get("start_s") is not None


def test_scanned_pdf_every_page_searchable(brain):
    """3-page scan: the 4B reads page 1, Tesseract reads all pages; a number only on page 3 is found."""
    from test_unit import scan_pdf

    from papierkram import ingest, search, store

    pdf = scan_pdf([["Hausverwaltung Mueller", "Mietvertrag Anlage"], ["Seite 2 Hausordnung"],
                    ["Seite 3", "Vertragsnummer QK-99812"]])
    res, needs_bg = ingest.ingest_bytes("2026-12-03_scan_mietvertrag.pdf", pdf)
    assert needs_bg
    assert "Hausverwaltung" in (store.get_file(res["id"])["full_text"] or "")  # instant: Tesseract page 1
    ingest.process(res["id"])
    pages = store.q("SELECT page, text FROM chunks WHERE id=? ORDER BY chunk", (res["id"],))
    assert [p["page"] for p in pages] == [1, 2, 3]
    assert "QK-99812" in pages[2]["text"]
    assert res["id"] in [x["id"] for x in search.search("QK-99812")["results"]]
