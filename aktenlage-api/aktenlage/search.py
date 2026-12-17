"""Hybrid search in one aggregation: $rankFusion over MongoDB Vector Search (meaning), MongoDB Search
(words, German stemming, fuzzy) and an exact court-reference match. Ethical wall = a filter inside every branch."""
from __future__ import annotations

import re

from . import embed, facts, store

PASSAGE_FIELDS = {"_id": 1, "doc_id": 1, "workspace_id": 1, "title": 1, "doc_type": 1, "doc_date": 1, "sender": 1,
                  "page": 1, "modality": 1, "text": 1}


def _ws_filter(allowed: list[str], workspace_id: str | None) -> list:
    return [workspace_id] if workspace_id else allowed


def hybrid(q: str, org: str, allowed: list[str], workspace_id: str | None = None, limit: int = 10,
           modality: str | None = None) -> list[dict]:
    ws = _ws_filter(allowed, workspace_id)
    vfilter: dict = {"org": org, "workspace_id": {"$in": ws}}
    sfilter = [{"equals": {"path": "org", "value": org}}, {"in": {"path": "workspace_id", "value": ws}}]
    if modality:
        vfilter["modality"] = modality
        sfilter.append({"equals": {"path": "modality", "value": modality}})
    pipelines = {
        "semantic": [
            {"$vectorSearch": {"index": "vec", "path": "embedding", "queryVector": embed.query(q),
                               "numCandidates": 200, "limit": 40, "filter": vfilter}}],
        "lexical": [
            {"$search": {"index": "text", "compound": {
                "filter": sfilter,
                "should": [{"text": {"query": q, "path": ["text", "title"], "fuzzy": {"maxEdits": 1, "prefixLength": 2}}},
                           {"text": {"query": q, "path": {"value": "text", "multi": "en"}}},
                           {"phrase": {"query": q, "path": "text", "slop": 2, "score": {"boost": {"value": 3}}}},
                           {"text": {"query": q, "path": "entities", "score": {"boost": {"value": 2}}}}],
                "minimumShouldMatch": 1}}},
            {"$limit": 40}],
    }
    ref = facts.refs(q)
    if ref:
        pipelines["exact"] = [{"$match": {"refs_norm": {"$in": [facts.norm_id(r) for r in ref]}, "org": org,
                                          "workspace_id": {"$in": ws}}},
                             {"$sort": {"modality": 1, "doc_date": -1}}, {"$limit": 20}]
    weights = {"semantic": 1.0, "lexical": 1.0, "exact": 2.0}
    pipe = [
        {"$rankFusion": {"input": {"pipelines": pipelines},
                         "combination": {"weights": {k: weights[k] for k in pipelines}},
                         "scoreDetails": True}},
        {"$project": {**PASSAGE_FIELDS, "score": {"$meta": "score"}, "details": {"$meta": "scoreDetails"}}},
        {"$limit": limit * 4},
    ]
    rows = store.agg("chunks", pipe, "hybrid search: $rankFusion($vectorSearch, $search, exact ref)")
    return _per_document(rows, q, limit)


def _per_document(rows: list[dict], q: str, limit: int) -> list[dict]:
    best: dict[str, dict] = {}
    for r in rows:
        why = {}
        for d in (r.get("details") or {}).get("details", []):
            if d.get("rank"):
                why[d["inputPipelineName"]] = d["rank"]
        r["why"] = why
        cur = best.get(r["doc_id"])
        if not cur or (cur["modality"] == "digest" and r["modality"] == "passage" and r["score"] >= cur["score"] * 0.8):
            if cur:
                r["score"] = max(r["score"], cur["score"])
                r["why"] = {**cur["why"], **why}
            best[r["doc_id"]] = r
    out = sorted(best.values(), key=lambda r: -r["score"])[:limit]
    for r in out:
        r["snippet"] = snippet(r["text"], q)
        r.pop("details", None)
    return out


def snippet(text: str, q: str, width: int = 240) -> str:
    flat = " ".join(text.split())
    words = [w for w in re.findall(r"\w{4,}", q.lower())]
    pos = -1
    for w in sorted(words, key=len, reverse=True):
        stem = w[:max(4, len(w) - 3)]
        pos = flat.lower().find(stem)
        if pos >= 0:
            break
    if pos < 0:
        return flat[:width] + ("…" if len(flat) > width else "")
    s = max(0, pos - width // 3)
    return ("…" if s else "") + flat[s:s + width] + ("…" if s + width < len(flat) else "")


def similar(doc_id: str, org: str, allowed: list[str], limit: int = 5) -> list[dict]:
    d = store.db().chunks.find_one({"_id": f"{doc_id}:d:0"}, {"embedding": 1})
    if not d:
        return []
    pipe = [{"$vectorSearch": {"index": "vec", "path": "embedding", "queryVector": d["embedding"], "numCandidates": 100,
                               "limit": limit + 1, "filter": {"org": org, "workspace_id": {"$in": allowed}, "modality": "digest"}}},
            {"$match": {"doc_id": {"$ne": doc_id}}},
            {"$project": {**PASSAGE_FIELDS, "score": {"$meta": "vectorSearchScore"}}}]
    return store.agg("chunks", pipe, "similar documents: $vectorSearch on the document digest")[:limit]
