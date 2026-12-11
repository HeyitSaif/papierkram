"""Hybrid search (SEARCH.md + Fable review §3): parse -> DE/EN expansion -> weighted BM25 -> dense per modality
-> weighted RRF -> single / many / none, with `why` and `hit` (audio second, PDF page, snippet)."""
from __future__ import annotations

import datetime as dt
import re
import time

from . import embed, store
from .ingest import norm_id
from .memory import _fold

# ---------------------------------------------------------------- vocab
STOP = set("""
a an the and or of to in on for with from at by is are was were be been it its this that these those i me my mine we our you your
he she they them his her their what which who whom when where why how do does did have has had can could should would will
please show find bring give get open all any some about there here than then also just only over into out up down
der die das den dem des ein eine einen einem einer und oder zu im in am an auf aus bei mit von vom zum zur für fur über uber
ist sind war waren sein hat habe hatte haben ich mich mir mein meine meinen meinem meiner wir uns unser du dich dir dein
er sie es ihr ihre was wer wie wo wann warum welche welcher welches bitte zeig zeige zeigen finde finden bring bringe gib
alle allen alles nicht noch schon nur auch dass da dem den hier dort
""".split())
KIND_WORDS = {
    "photo": "image", "photos": "image", "foto": "image", "fotos": "image", "bild": "image", "bilder": "image",
    "image": "image", "images": "image", "picture": "image", "pictures": "image", "screenshot": "image", "screenshots": "image",
    "audio": "audio", "memo": "audio", "memos": "audio", "voice": "audio", "sprachnachricht": "audio",
    "sprachnachrichten": "audio", "sprachmemo": "audio", "sprachnotiz": "audio", "sprachnotizen": "audio",
    "aufnahme": "audio", "aufnahmen": "audio", "recording": "audio", "recordings": "audio",
    "pdf": "pdf", "pdfs": "pdf", "video": "video", "videos": "video",
}
CATEGORY_WORDS = {
    "menu": "food", "menus": "food", "speisekarte": "food", "speisekarten": "food", "food": "food", "essen": "food",
    "restaurant": "food", "restaurants": "food",
    "tax": "tax", "taxes": "tax", "steuer": "tax", "steuern": "tax", "finanzamt": "tax",
    "bill": "bills", "bills": "bills", "rechnung": "bills", "rechnungen": "bills", "invoice": "bills", "invoices": "bills",
    "letter": "letters", "letters": "letters", "brief": "letters", "briefe": "letters",
    "meeting": "meetings", "meetings": "meetings", "besprechung": "meetings", "protokoll": "meetings",
    "contract": "contracts", "contracts": "contracts", "vertrag": "contracts", "verträge": "contracts",
    "receipt": "receipts", "receipts": "receipts", "quittung": "receipts", "beleg": "receipts",
    "health": "health", "gesundheit": "health", "arzt": "health", "travel": "travel", "reise": "travel",
    "note": "notes", "notes": "notes", "notiz": "notes", "notizen": "notes",
}
PLURAL = {"menus", "speisekarten", "letters", "briefe", "memos", "photos", "fotos", "bilder", "images", "bills", "rechnungen",
          "invoices", "meetings", "notes", "notizen", "pdfs", "recordings", "aufnahmen", "all", "alle", "files", "dateien",
          "documents", "dokumente", "receipts", "contracts", "sprachnachrichten", "sprachnotizen", "screenshots", "restaurants"}
# DE <-> EN, a cheap second net (index-time keywords already carry both languages)
_PAIRS = """menu speisekarte|menu karte|food essen|restaurant gaststätte|dish gericht|price preis|vegan vegan|bill rechnung|
invoice rechnung|tax steuer|tax office finanzamt|tax return steuererklärung|tax number steuernummer|letter brief|letter schreiben|
reminder erinnerung|deadline frist|due fällig|fine verspätungszuschlag|penalty zuschlag|appointment termin|meeting besprechung|
meeting sitzung|minutes protokoll|decision entscheidung|landlord vermieter|rent miete|apartment wohnung|contract vertrag|
insurance versicherung|health gesundheit|doctor arzt|receipt quittung|receipt beleg|payment zahlung|amount betrag|money geld|
voice memo sprachnachricht|memo notiz|note notiz|phone call anruf|phone telefon|called angerufen|call anruf|recording aufnahme|
photo foto|picture bild|travel reise|train zug|ticket fahrkarte|flight flug|budget budget|launch start|bank bank|account konto|
password passwort|wifi wlan|address adresse|office amt|authority behörde|application antrag|objection einspruch|assessment bescheid|
customer kunde|number nummer|date datum|week woche|month monat|year jahr|today heute|tomorrow morgen|pizza pizza|coffee kaffee|
breakfast frühstück|lunch mittagessen|dinner abendessen|drink getränk|soup suppe|salad salat|noodles nudeln|rice reis|chicken hähnchen|
idea idee|shopping einkauf|shopping list einkaufsliste|groceries lebensmittel|electricity strom|heating heizung|utility nebenkosten|
service charges betriebskosten|utility bill nebenkostenabrechnung|service charge statement betriebskostenabrechnung|
nebenkosten betriebskosten|nebenkostenabrechnung betriebskostenabrechnung|key schlüssel|keys schlüssel|flat wohnung|
handover übergabe|sticky note notizzettel|sticky note zettel|post-it notizzettel|handwritten handschrift|handwritten note notizzettel|plumber klempner|plumber handwerker|craftsman handwerker|repair reparatur|church tax kirchensteuer|
radio fee rundfunkbeitrag|licence fee rundfunkbeitrag|health insurance krankenkasse|payslip gehaltsabrechnung|
payslip entgeltabrechnung|salary gehalt|residence permit aufenthaltstitel|blue card blaue karte|registration anmeldung|
passport reisepass|passport photo passfoto|court gericht|lawyer anwalt|lawsuit klage|expert report gutachten|
lab laborbefund|lab values laborwerte|referral überweisung|discharge letter entlassbrief|cardiology kardiologie|
moving umzug|bank statement kontoauszug|immigration office ausländerbehörde|immigration office landesamt"""
SYN: dict[str, set[str]] = {}
for pair in _PAIRS.replace("\n", "").split("|"):
    parts = pair.strip().split(" ")
    a, b = " ".join(parts[:-1]), parts[-1]  # "<english words> <german word>"
    if a and a != b:
        SYN.setdefault(a, set()).add(b)
        SYN.setdefault(b, set()).add(a)

MONTHS = {m: i + 1 for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august",
                                          "september", "october", "november", "december"])}
MONTHS.update({m: i + 1 for i, m in enumerate(["januar", "februar", "märz", "april", "mai", "juni", "juli", "august",
                                               "september", "oktober", "november", "dezember"])})

# Floors on cosine (query vs item), per modality. Never compare raw cosines across modalities.
# EmbeddingGemma 2 cosines sit high (unrelated items score 0.45-0.62), so an item must clear the absolute floor AND
# be within MARGIN of the best item of that modality. Calibrated on the 10 demo files 2026-12-11 (README "Search tuning").
FLOORS = {"text": 0.62, "chunk": 0.67, "image": 0.66, "audio": 0.70}
MARGIN = 0.08
WEIGHTS = {"bm25": 1.0, "text": 1.0, "chunk": 0.7, "image": 0.5, "audio": 0.5, "category": 0.4}
RRF_K = 60
BM25_W = "0.0, 8.0, 10.0, 5.0, 4.0, 3.0, 3.0, 2.0, 1.0"  # id,title,refs,entities,keywords,questions,summary,items,full_text
FTS_COLS = ["title", "refs", "entities", "keywords", "questions", "summary", "items", "full_text"]


def tokenize(q: str) -> list[str]:
    return [t for t in (w.strip(".,;:!?()[]{}\"'«»„“”") for w in q.split()) if t]


def parse(q: str, kind: str | None = None, category: str | None = None, date_from: str | None = None,
          date_to: str | None = None) -> dict:
    toks = tokenize(q)
    low = [t.lower() for t in toks]
    parsed: dict = {"kind": kind, "category": category, "from": date_from, "to": date_to, "terms": [], "plural": False,
                    "pure_filter": False, "soft_category": None}
    content = []
    today = dt.date.today()
    for t, l in zip(toks, low):
        if l in KIND_WORDS and not kind:
            parsed["kind"] = KIND_WORDS[l]
        if l in CATEGORY_WORDS and not category:
            parsed["soft_category"] = parsed["soft_category"] or CATEGORY_WORDS[l]
        if l in PLURAL:
            parsed["plural"] = True
        if l in MONTHS and not date_from:
            y = today.year if MONTHS[l] <= today.month else today.year - 1
            m = MONTHS[l]
            parsed["from"] = f"{y}-{m:02d}-01"
            parsed["to"] = (dt.date(y + (m == 12), m % 12 + 1, 1) - dt.timedelta(days=1)).isoformat()
            continue
        if re.fullmatch(r"20\d\d", l) and not date_from:
            parsed["from"], parsed["to"] = f"{l}-01-01", f"{l}-12-31"
        if l in STOP:
            continue
        content.append(t)
    if re.search(r"\b(last week|letzte woche|vorige woche)\b", q.lower()):
        parsed["from"], parsed["to"] = (today - dt.timedelta(days=7)).isoformat(), today.isoformat()
    if re.search(r"\b(this month|diesen monat|dieser monat|diesem monat)\b", q.lower()):
        parsed["from"] = today.replace(day=1).isoformat()
    parsed["terms"] = content
    rest = [t for t in content if t.lower() not in KIND_WORDS and t.lower() not in CATEGORY_WORDS and t.lower() not in PLURAL
            and t.lower() not in MONTHS and not re.fullmatch(r"20\d\d", t)]
    parsed["pure_filter"] = bool(content) and not rest
    return parsed


def expand(terms: list[str]) -> list[str]:
    out, seen = [], set()
    low = [t.lower() for t in terms]
    cands = list(low)
    for i in range(len(low) - 1):  # two-word synonyms ("tax office", "voice memo")
        two = f"{low[i]} {low[i + 1]}"
        if two in SYN:
            cands += list(SYN[two])
    for t in low:
        cands += list(SYN.get(t, ()))
    for c in cands:
        if c not in seen:
            seen.add(c)
            out.append(c)
    return out


def fts_query(terms: list[str]) -> str:
    parts = []
    for i, t in enumerate(terms):
        sub = re.findall(r"\w+", t, flags=re.UNICODE)
        if not sub:
            continue
        phrase = '"' + " ".join(sub) + '"'
        if i == len(terms) - 1 and len(sub) == 1 and len(sub[0]) >= 3:
            phrase += "*"
        parts.append(phrase)
    return " OR ".join(parts)


# ---------------------------------------------------------------- card
def card(row: dict, score: float = 0.0, why: list[str] | None = None, hit: dict | None = None) -> dict:
    v = store.verticals(row)
    c = {"id": row["id"], "title": row["title"] or row["name"], "summary": row["summary"] or "", "kind": row["kind"],
         "mime": row["mime"], "category": row["category"], "doc_date": row["doc_date"], "path": row["path"],
         "thumb_url": f"/items/{row['id']}/thumb", "file_url": f"/items/{row['id']}/file", "score": round(score, 4),
         "why": why or [], "status": row["status"], "name": row["name"],
         "urgency": v.get("urgency"), "sensitivity": v.get("sensitivity"), "duration_s": row.get("duration_s")}
    if hit:
        c["hit"] = hit
    return c


# ---------------------------------------------------------------- search
# reference facets compared folded, like memory._fold: OCR and speech mix up O/0 and l/i/1 ("12 O 345/26" -> "120. 345/26")
_FOLDED_NORM = "replace(replace(replace(norm, 'o', '0'), 'l', '1'), 'i', '1')"


def _id_spans(q: str) -> list[str]:
    """The whole query, each token, and each run of tokens that could be one id written with spaces: starts and ends with a
    digit token, inner tokens have a digit or are 1-2 letters ("12 O 345/26", "492 718 3O5", "Az. 12 O 345/26")."""
    toks = tokenize(q)
    out = [q] + toks
    for i, a in enumerate(toks):
        if not re.search(r"\d", a):
            continue
        for j in range(i + 1, min(i + 6, len(toks))):
            b = toks[j]
            if not (re.search(r"\d", b) or re.fullmatch(r"[A-Za-z]{1,2}", b)):
                break
            if re.search(r"\d", b):
                out.append(" ".join(toks[i:j + 1]))
    return out


def exact_ids(q: str) -> list[str]:
    """Files that carry a reference id written in the query (O/0 and l/i/1 folded on both sides), or whose name is the query."""
    exact: list[str] = []
    for span in _id_spans(q):
        n = norm_id(span)
        if len(n) < 6 or not re.search(r"\d", n):
            continue
        f = _fold(n)
        for r in store.q(f"SELECT DISTINCT id FROM facets WHERE facet='ref' AND ({_FOLDED_NORM}=? OR {_FOLDED_NORM} LIKE ?)",
                         (f, f"%{f}%")):
            if r["id"] not in exact:
                exact.append(r["id"])
    for r in store.q("SELECT id FROM files WHERE lower(name)=? OR lower(path) LIKE ?", (q.lower(), f"%/{q.lower()}")):
        if q and r["id"] not in exact:
            exact.append(r["id"])
    return exact


def search(q: str, kind: str | None = None, category: str | None = None, date_from: str | None = None,
           date_to: str | None = None, limit: int = 20) -> dict:
    t0 = time.time()
    q = (q or "").strip()
    parsed = parse(q, kind, category, date_from, date_to)
    terms = expand(parsed["terms"] or tokenize(q))
    lists: dict[str, list[str]] = {}
    bm25: dict[str, float] = {}
    snippets: dict[str, str] = {}

    # exact reference id / file name
    exact = exact_ids(q)

    # BM25
    fq = fts_query(terms)
    if fq:
        try:
            rows = store.q(f"SELECT id, bm25(files_fts, {BM25_W}) AS s, snippet(files_fts, 8, '«', '»', '…', 14) AS snip "
                           f"FROM files_fts WHERE files_fts MATCH ? ORDER BY s LIMIT 50", (fq,))
        except Exception:
            rows = []
        for r in rows:
            bm25[r["id"]] = -float(r["s"])
            if r["snip"] and "«" in r["snip"]:
                snippets[r["id"]] = r["snip"]
        lists["bm25"] = [r["id"] for r in rows]

    # Dense, per modality, best chunk per item
    dense: dict[str, dict[str, tuple[float, dict]]] = {}
    qv = None
    if q:
        try:
            qv = embed.query(q)
        except Exception:
            qv = None
    if qv is not None:
        for mod in ("text", "chunk", "image", "audio"):
            got = store.VECS.get(mod)
            if not got:
                continue
            mat, meta = got
            sims = mat @ qv
            best: dict[str, tuple[float, dict]] = {}
            for s, m in zip(sims.tolist(), meta):
                if m["id"] not in best or s > best[m["id"]][0]:
                    best[m["id"]] = (s, m)
            dense[mod] = best
            top_s = max((s for s, _ in best.values()), default=0.0)
            ranked = sorted(((s, i) for i, (s, _) in best.items() if s >= FLOORS[mod] and s >= top_s - MARGIN),
                            reverse=True)[:50]
            lists[mod] = [i for _, i in ranked]

    # filters
    ids = set(exact)
    for L in lists.values():
        ids.update(L)
    rows = {r["id"]: dict(r) for r in store.q(
        f"SELECT * FROM files WHERE id IN ({','.join('?' * len(ids))})", tuple(ids))} if ids else {}

    def keep(r: dict, use_kind=True, use_cat=True, use_date=True) -> bool:
        if use_kind and parsed["kind"] and r["kind"] != parsed["kind"]:
            return False
        if use_cat and parsed["category"] and r["category"] != parsed["category"]:
            return False
        d = r["doc_date"] or (r["created_at"] or "")[:10]
        if use_date and parsed["from"] and d and d < parsed["from"]:
            return False
        if use_date and parsed["to"] and d and d > parsed["to"]:
            return False
        return True

    filtered = {i: r for i, r in rows.items() if keep(r)}
    if not filtered and rows:  # a filter that empties everything is dropped (kind words are guesses)
        filtered = {i: r for i, r in rows.items() if keep(r, use_kind=False, use_date=False)}
        parsed["dropped_filters"] = True
    if parsed["soft_category"]:
        lists["category"] = [i for i in lists.get("bm25", []) + list(filtered) if filtered.get(i, {}).get("category") == parsed["soft_category"]]

    # weighted RRF
    fused: dict[str, float] = {}
    for name, L in lists.items():
        seen = []
        for i in L:
            if i in filtered and i not in seen:
                seen.append(i)
        for rank, i in enumerate(seen):
            fused[i] = fused.get(i, 0.0) + WEIGHTS[name] / (RRF_K + rank + 1)
    exact = [i for i in exact if i in filtered]
    for i in exact:
        fused[i] = fused.get(i, 0.0) + 1.0
    if exact:  # ids are issued in documents: prefer a letter/pdf over a memo that mentions the id
        for i in exact:
            if filtered[i]["kind"] in ("image", "pdf", "text", "email"):
                fused[i] += 0.01
    order = sorted(fused, key=lambda i: -fused[i])

    # mode
    def top_dense(mod: str) -> list[tuple[float, str]]:
        return sorted(((s, i) for i, (s, _) in dense.get(mod, {}).items() if i in filtered), reverse=True)

    mode, reason = "many", ""
    if not order:
        mode, reason = "none", "no hit above the floors"
    elif exact and (len(exact) == 1 or sum(filtered[i]["kind"] in ("image", "pdf", "text", "email") for i in exact) == 1):
        # one document carries the id (a memo that only mentions it does not count); several -> many
        mode, reason = "single", "exact reference id / file name"
    elif exact:
        mode, reason = "many", f"{len(exact)} files carry this reference id"
    elif not parsed["plural"] and not parsed["pure_filter"]:
        b = [i for i in lists.get("bm25", []) if i in filtered]
        td = top_dense("text")
        tc = top_dense("chunk")
        textd = sorted({i: max(s for s, j in td + tc if j == i) for _, i in td + tc}.items(), key=lambda kv: -kv[1])
        if len(order) == 1:
            mode, reason = "single", "only one result after floors and filters"
        elif b and textd and b[0] == order[0] and textd[0][0] == order[0]:
            lead = textd[0][1] - (textd[1][1] if len(textd) > 1 else 0)
            b2 = bm25.get(b[1], 0) if len(b) > 1 else 0
            if lead >= 0.05 and bm25.get(b[0], 0) >= 1.5 * b2:
                mode, reason = "single", "rank 1 in BM25 and dense with a clear lead"
        if mode == "many" and len(order) > 1 and fused[order[0]] >= 1.6 * fused[order[1]]:
            cos = max([s for s, i in td + tc + top_dense("audio") + top_dense("image") if i == order[0]] or [0])
            if cos >= 0.55:
                mode, reason = "single", "fused score 1.6x the second, cosine >= 0.55"

    # cards with why + hit
    fts_rows = {}
    if order:
        top = order[:limit]
        for r in store.q(f"SELECT * FROM files_fts WHERE id IN ({','.join('?' * len(top))})", tuple(top)):
            fts_rows[r["id"]] = dict(r)
    low_terms = [t.lower() for t in terms if len(t) >= 3]
    results = []
    for i in order[:limit]:
        why = []
        if i in exact:
            why.append("ref-id")
        if i in bm25:
            fr = fts_rows.get(i, {})
            for col in FTS_COLS:
                val = (fr.get(col) or "").lower()
                if any(t in val for t in low_terms):
                    why.append(f"bm25:{col}")
                    if len(why) >= 4:
                        break
        for mod, label in (("text", "text-match"), ("chunk", "passage-match"), ("image", "image-match"), ("audio", "audio-match")):
            if i in lists.get(mod, []):
                why.append(label)
        if parsed["soft_category"] and filtered[i]["category"] == parsed["soft_category"]:
            why.append(f"category:{parsed['soft_category']}")
        results.append(card(filtered[i], fused[i], why, _hit(i, filtered[i], low_terms, dense, snippets.get(i), qv)))
    return {"query": q, "parsed": parsed, "mode": mode, "reason": reason, "results": results,
            "took_ms": round((time.time() - t0) * 1000, 1)}


def _hit(item_id: str, row: dict, terms: list[str], dense: dict, snippet: str | None, qv) -> dict | None:
    hit: dict = {}
    chunks = store.q("SELECT chunk, start_s, end_s, page, text FROM chunks WHERE id=? ORDER BY chunk", (item_id,))
    if chunks:
        # score each chunk: lexical overlap first, dense cosine second
        cvec = _chunk_cos(item_id, qv)
        best, best_score = None, (-1.0, -1.0)
        for c in chunks:
            # rare words decide: "Fristverlaengerung" (1 file) beats "Finanzamt" (3 files)
            lex = sum(1.0 / _df(t) for t in terms if t in (c["text"] or "").lower())
            sc = (lex, cvec.get(c["chunk"], 0.0))
            if sc > best_score:
                best, best_score = c, sc
        if best is not None:
            if best["start_s"] is not None:
                hit["start_s"] = best["start_s"]
            if best["page"] is not None:
                hit["page"] = best["page"]
            if not snippet:
                snippet = (best["text"] or "")[:200]
    elif row["kind"] in ("audio", "video") and dense.get("audio", {}).get(item_id):
        hit["start_s"] = dense["audio"][item_id][1].get("start_s") or 0.0
    if snippet:
        hit["snippet"] = snippet
    return hit or None


def _df(term: str) -> int:
    """How many files contain the term (FTS), for weighting lexical overlap in _hit. Small and fast at brain scale."""
    q = fts_query([term])
    if not q:
        return 1
    try:
        r = store.q1("SELECT count(*) AS n FROM files_fts WHERE files_fts MATCH ?", (q,))
    except Exception:  # noqa: BLE001 - odd tokens in FTS syntax
        return 1
    return max(1, r["n"] if r else 1)


def _chunk_cos(item_id: str, qv) -> dict[int, float]:
    """Cosine of the query against this item's chunk vectors."""
    got = store.VECS.get("chunk")
    if not got or qv is None:
        return {}
    mat, meta = got
    idx = [k for k, m in enumerate(meta) if m["id"] == item_id]
    if not idx:
        return {}
    sims = mat[idx] @ qv
    return {meta[k]["chunk"]: float(s) for k, s in zip(idx, sims)}
