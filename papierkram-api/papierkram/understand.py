"""Context for understanding files, not just finding them (GET /context).

For each requested file: its card, the facts that explain it (sender, deadlines, money, actions, decisions, items...),
its text (whole when short, else the passages that matter for the question) and the files linked to it through the
same people, organisations or reference ids. The chat model reads this to explain one file ("what does this letter want
from me?") or to connect several ("what is going on with my taxes?") and to cite where each fact came from.
"""
from __future__ import annotations

import re

from . import drafts, embed, memory, search, store

FACT_KEYS = ["doc_type", "sender", "doc_date", "deadlines", "money", "reference_ids", "actions", "decisions",
             "people", "orgs", "places", "items", "urgency"]
WHOLE_TEXT = 2500   # letters, menus and memos in the demo are 350-1000 characters: send them whole
PASSAGE = 600       # longer files: windows of this size, best 3 for the question


def _windows(text: str) -> list[tuple[int, str]]:
    paras = [p.strip() for p in re.split(r"\n\s*\n|(?=\[\d+(?:\.\d+)?s\])", text) if p.strip()]
    out, buf, start, pos = [], "", 0, 0
    for p in paras:
        if buf and len(buf) + len(p) > PASSAGE:
            out.append((start, buf))
            buf, start = "", pos
        buf = f"{buf}\n{p}" if buf else p
        pos += len(p) + 1
    if buf:
        out.append((start, buf))
    return out


def _passages(text: str, question: str) -> list[str]:
    wins = _windows(text)
    if len(wins) <= 3:
        return [w for _, w in wins]
    terms = [t for t in search.expand(search.tokenize(question)) if len(t) > 2 and t not in search.STOP]
    lex = [sum(w.lower().count(t) for t in terms) for _, w in wins]
    dense = [0.0] * len(wins)
    try:
        qv = embed.query(question)
        vecs = embed.texts([embed.doc_text("", w) for _, w in wins])
        dense = [float(v @ qv) for v in vecs]
    except Exception:  # embeddings down: words only
        pass
    score = [l / (1 + max(lex)) + d for l, d in zip(lex, dense)]
    best = sorted(range(len(wins)), key=lambda i: -score[i])[:3]
    return [wins[i][1] for i in sorted(best)]


def _related(item_id: str) -> list[dict]:
    if got := memory.linked(item_id, 5):  # links with the reason and the line that shows it (memory.py)
        return got
    rows = store.q("""SELECT DISTINCT f2.id FROM facets f1 JOIN facets f2 ON f1.norm=f2.norm AND f2.id<>f1.id
                      WHERE f1.id=? AND f1.facet IN ('ref','orgs','people') AND length(f1.norm)>=4 LIMIT 6""", (item_id,))
    out = []
    for r in rows:
        f = store.get_file(r["id"])
        if f:
            out.append({"id": f["id"], "title": f["title"], "category": f["category"], "doc_date": f["doc_date"]})
    return out


def _best_second(item_id: str, question: str) -> float | None:
    """For audio: the start second of the transcript line that best matches the question."""
    try:
        cos = search._chunk_cos(item_id, embed.query(question))
    except Exception:
        return None
    if not cos:
        return None
    chunk = max(cos, key=cos.get)
    row = store.q("SELECT start_s FROM chunks WHERE id=? AND chunk=?", (item_id, chunk))
    return float(row[0]["start_s"]) if row and row[0]["start_s"] is not None else None


def context(ids: list[str], question: str) -> dict:
    files, missing = [], []
    for item_id in ids[:5]:
        r = store.get_file(item_id)
        if not r:
            missing.append(item_id)
            continue
        r = dict(r)
        v = store.verticals(r)
        text = r.get("full_text") or ""
        whole = len(text) <= WHOLE_TEXT
        facts = {k: v.get(k) for k in FACT_KEYS if v.get(k) not in (None, "", [])}
        if r.get("kind") in ("audio", "video"):
            facts.pop("reference_ids", None)  # speech-to-text splits spoken numbers ("27 1235"); letters carry the real ones
        if isinstance(facts.get("items"), list):
            facts["items"] = facts["items"][:30]
        card = search.card(r)
        if r.get("kind") in ("audio", "video") and question:
            s = _best_second(item_id, question)
            if s is not None:
                card["hit"] = {**(card.get("hit") or {}), "start_s": s}
        files.append({"id": item_id, "card": card, "title": r.get("title"), "kind": r.get("kind"),
                      "category": r.get("category"), "doc_date": r.get("doc_date"), "summary": r.get("summary"),
                      "facts": facts, "text": text if whole else "\n[…]\n".join(_passages(text, question)),
                      "text_is_whole": whole, "related": _related(item_id),
                      "cards": [{k: c.get(k) for k in ("draft_id", "skill", "status", "title", "why", "due")}
                                for c in drafts.for_item(item_id) if c["status"] in drafts.OPEN]})
    return {"question": question, "files": files, "missing": missing}
