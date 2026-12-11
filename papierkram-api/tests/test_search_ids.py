"""Exact reference ids in search survive OCR and speech slips (O/0, l/i/1), without any model."""
from __future__ import annotations

from papierkram import ingest, search, store

REFS = {  # invented ids, as the model or OCR wrote them into the facets
    "s_beitrag": "492 718 305",
    "s_court": "12 O 345/26",
    "s_court_ocr": "120. 345/26",  # Tesseract's reading of the same Aktenzeichen
    "s_other": "77 C 101/25",
}


def _seed():
    for fid, ref in REFS.items():
        store.x("DELETE FROM facets WHERE id=?", (fid,))
        store.x("INSERT INTO facets VALUES (?,?,?,?)", (fid, "ref", ref, ingest.norm_id(ref)))


def _hits(q: str) -> set[str]:
    return {i for i in search.exact_ids(q) if i.startswith("s_")}


def test_ids_match_across_o_zero_and_spaces():
    _seed()
    assert _hits("492 718 305") == {"s_beitrag"}
    assert _hits("492 718 3O5") == {"s_beitrag"}  # letter O typed or read for a zero
    assert _hits("Beitragsnummer 492 718 3O5") == {"s_beitrag"}
    assert _hits("12 O 345/26") == {"s_court", "s_court_ocr"}
    assert _hits("12 0 345/26") == {"s_court", "s_court_ocr"}
    assert _hits("When must we answer the court in 12 O 345/26?") == {"s_court", "s_court_ocr"}
    assert _hits("Az. 120 345/26") == {"s_court", "s_court_ocr"}


def test_no_id_no_match():
    _seed()
    assert _hits("Stromrechnung") == set()
    assert _hits("345/26") == set()  # too short to be an id on its own
    assert _hits("Pay 63,08 by 15.12.2026") == set()
