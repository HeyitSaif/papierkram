"""Screen context for the floating assistant (BRAIN_HUB.md §6): which of my files belong to what I'm looking at?

    POST /screen/context   multipart: image (screenshot of the active window), app?, title?, text? (selection/clipboard)
                           -> {screen_id, screen_text, matches: ItemCard[], hints: [...], took_ms}   no LLM, < 1 s
    GET  /screen/{id}      the same, for the chat route (`screen: {screen_id}`), without the image
    GET  /screen/{id}/image  the screenshot (JPEG), e.g. for the vision model when the user asks about the layout

How it matches, cheapest signal first, fused with RRF:
  1. facets: a sender, organisation, person or reference number of a file appears in the screen's text (OCR + selection)
  2. text: the screen text as a query vector against the files' text and chunk vectors (EmbeddingGemma 2)
  3. image: the screenshot's own vector against the files' image and text vectors (same 768-d space)
Screenshots live in memory only, for 10 minutes, and are never written to disk.
"""
from __future__ import annotations

import asyncio
import re
import time
import uuid
from collections import OrderedDict

import numpy as np
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import Response

from . import embed, ingest, media, search, store

router = APIRouter(tags=["screen"])
TTL_S = 600
MAX_SCREENS = 20
_screens: "OrderedDict[str, dict]" = OrderedDict()
FACET_LABEL = {"ref": "reference", "sender": "sender", "orgs": "organisation", "people": "person", "places": "place"}


def _prune() -> None:
    now = time.time()
    for k in [k for k, v in _screens.items() if now - v["t"] > TTL_S]:
        _screens.pop(k, None)
    while len(_screens) > MAX_SCREENS:
        _screens.popitem(last=False)


def _facet_hits(text: str) -> tuple[list[str], list[str]]:
    """Files sharing a reference number, sender, organisation or person with the screen. Returns (ids ranked, hints)."""
    flat = ingest.norm_id(text)
    if len(flat) < 4:
        return [], []
    rows = store.q("SELECT id, facet, value, norm FROM facets WHERE facet IN ('ref','sender','orgs','people') AND length(norm) >= 5")
    by_value: dict[tuple[str, str], set[str]] = {}
    for r in rows:
        if r["norm"] in flat:
            by_value.setdefault((r["facet"], r["value"]), set()).add(r["id"])
    # reference numbers are the strongest signal, then senders/orgs, then people; longer matches beat short ones
    order = {"ref": 0, "sender": 1, "orgs": 1, "people": 2}
    ranked = sorted(by_value.items(), key=lambda kv: (order[kv[0][0]], -len(kv[0][1])))
    ids: list[str] = []
    hints = []
    said: set[str] = set()
    for (facet, value), fids in ranked[:8]:
        for i in sorted(fids):
            if i not in ids:
                ids.append(i)
        if ingest.norm_id(value) in said:  # the same name as sender and as organisation: one hint
            continue
        said.add(ingest.norm_id(value))
        titles = [((store.get_file(i) or {}).get("title") or i) for i in sorted(fids)][:3]
        hints.append(f"{FACET_LABEL.get(facet, facet).capitalize()} \"{value}\" is on screen and in {len(fids)} "
                     f"file{'s' if len(fids) != 1 else ''}: {', '.join(titles)}")
    return ids, hints


def _dense(vec: np.ndarray, modalities: tuple[str, ...], floor: float, k: int = 10) -> list[str]:
    best: dict[str, float] = {}
    for mod in modalities:
        got = store.VECS.get(mod)
        if not got:
            continue
        mat, meta = got
        sims = mat @ vec
        for j in np.argsort(-sims)[:40]:
            s = float(sims[j])
            if s < floor:
                break
            i = meta[j]["id"]
            best[i] = max(best.get(i, -1), s)
    return [i for i, _ in sorted(best.items(), key=lambda kv: -kv[1])[:k]]


def _rrf(lists: dict[str, list[str]], k: int = 60) -> list[tuple[str, float, list[str]]]:
    score: dict[str, float] = {}
    why: dict[str, list[str]] = {}
    for name, ids in lists.items():
        w = 2.0 if name == "facet" else 1.0  # a shared reference number is near-proof
        for rank, i in enumerate(ids):
            score[i] = score.get(i, 0) + w / (k + rank + 1)
            why.setdefault(i, []).append(name)
    return sorted(((i, s, why[i]) for i, s in score.items()), key=lambda t: -t[1])


def _public(s: dict) -> dict:
    return {k: v for k, v in s.items() if k not in ("image", "t")}


@router.post("/screen/context")
async def screen_context(image: UploadFile = File(...), app: str = Form(""), title: str = Form(""),
                         text: str = Form("")) -> dict:
    t0 = time.time()
    data = await image.read()
    if not data:
        raise HTTPException(422, "empty image")
    try:
        jpeg, w, h = await asyncio.to_thread(media.image_for_model, data)
    except Exception:
        raise HTTPException(415, "image must be a PNG or JPEG screenshot")
    (ocr, info), img_vec = await asyncio.gather(asyncio.to_thread(media.ocr_image, data),
                                                asyncio.to_thread(embed.media, jpeg))
    screen_text = re.sub(r"[ \t]+", " ", "\n".join(x for x in (title, text, ocr) if x)).strip()
    facet_ids, hints = await asyncio.to_thread(_facet_hits, screen_text)
    lists = {"facet": facet_ids}
    if len(screen_text) >= 20:
        q_vec = await asyncio.to_thread(embed.query, screen_text[:1500])
        lists["text"] = _dense(q_vec, ("text", "chunk"), 0.45)
    lists["image"] = _dense(img_vec, ("image", "text"), 0.35)
    fused = _rrf(lists)[:5]
    matches = []
    for i, s, why in fused:
        r = store.get_file(i)
        if r:
            matches.append(search.card(r, s, why))
    sid = "s_" + uuid.uuid4().hex[:8]
    _prune()
    _screens[sid] = {"screen_id": sid, "app": app, "title": title, "screen_text": screen_text[:2000],
                     "matches": matches, "hints": hints, "size": [w, h], "ocr": info,
                     "took_ms": round((time.time() - t0) * 1000), "image": jpeg, "t": time.time()}
    return _public(_screens[sid])


def _get(screen_id: str) -> dict:
    _prune()
    s = _screens.get(screen_id)
    if not s:
        raise HTTPException(404, "screen expired or unknown (screens are kept 10 minutes, in memory only)")
    return s


@router.get("/screen/{screen_id}")
def screen_get(screen_id: str) -> dict:
    return _public(_get(screen_id))


@router.get("/screen/{screen_id}/image")
def screen_image(screen_id: str) -> Response:
    return Response(_get(screen_id)["image"], media_type="image/jpeg")
