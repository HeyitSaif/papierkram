"""Ingest pipeline, ARCHITECTURE.md steps 1-9.

ingest_bytes() runs steps 1, 2, the fast part of 3 and 4 (instant embedding) inline and returns
`status: processing` in well under a second for most files. process() runs on the background worker:
OCR / speech-to-text, the 20 verticals, filing, digest, INDEX.md row, re-embedding, SSE events.
"""
from __future__ import annotations

import asyncio
import datetime as dt
import hashlib
import json
import logging
import re
import secrets
import shutil
import time
import unicodedata
from pathlib import Path

import numpy as np

from . import config, embed, events, extract, media, memory, proactive, rules, store

log = logging.getLogger("papierkram.ingest")

_UML = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "Ä": "Ae", "Ö": "Oe", "Ü": "Ue", "ß": "ss"})


def slugify(s: str, max_len: int = 60) -> str:
    s = unicodedata.normalize("NFKD", (s or "").translate(_UML)).encode("ascii", "ignore").decode()
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    return (s[:max_len].rstrip("-")) or "file"


def norm_id(s: str) -> str:
    return re.sub(r"[^0-9a-z]", "", (s or "").lower())


def new_id() -> str:
    alphabet = "abcdefghijkmnpqrstuvwxyz23456789"
    while True:
        i = "f_" + "".join(secrets.choice(alphabet) for _ in range(5))
        if not store.q1("SELECT 1 FROM files WHERE id=?", (i,)):
            return i


def rel(p: Path) -> str:
    """Paths in the API are relative to data/, e.g. brain/food/2026-12/x.jpg."""
    try:
        return str(p.resolve().relative_to(config.BRAIN.parent))
    except ValueError:
        return str(p)


def abspath(relpath: str) -> Path:
    p = (config.BRAIN.parent / relpath).resolve()
    if not p.exists() and len(parts := Path(relpath).parts) > 1:
        # stored paths start with the brain folder's name ("lawyer/work/..."): a copied or renamed brain still finds its files
        q = (config.BRAIN / Path(*parts[1:])).resolve()
        if q.exists():
            return q
    return p


def humanize(name: str) -> str:
    stem = Path(name).stem
    return re.sub(r"[_\-]+", " ", stem).strip() or name


def _ignored(name: str) -> bool:
    f = config.BRAIN / ".brainignore"
    if not f.exists():
        return False
    pats = [ln.strip() for ln in f.read_text().splitlines() if ln.strip() and not ln.startswith("#")]
    from fnmatch import fnmatch
    return any(fnmatch(name, p) or fnmatch(name.lower(), p.lower()) for p in pats)


# ---------------------------------------------------------------- worker queue
_queue: asyncio.Queue | None = None


def queue() -> asyncio.Queue:
    global _queue
    if _queue is None:
        _queue = asyncio.Queue()
    return _queue


async def worker(n: int) -> None:
    qu = queue()
    while True:
        item_id = await qu.get()
        try:
            await asyncio.to_thread(process, item_id)
        except Exception as e:  # keep the worker alive
            log.exception("process %s failed", item_id)
            store.x("UPDATE files SET status='needs_review', error=? WHERE id=?", (str(e)[:500], item_id))
            events.publish({"id": item_id, "status": "needs_review", "error": str(e)[:200]})
        finally:
            qu.task_done()


def enqueue(item_id: str, loop: asyncio.AbstractEventLoop | None = None) -> None:
    if loop is not None:
        loop.call_soon_threadsafe(queue().put_nowait, item_id)
    else:
        queue().put_nowait(item_id)


# ---------------------------------------------------------------- steps 1-4
def ingest_bytes(name: str, data: bytes, mime: str | None = None, mtime: float | None = None) -> tuple[dict, bool]:
    """Returns (result, needs_background_processing)."""
    t0 = time.time()
    tm: dict = {}
    sha = hashlib.sha256(data).hexdigest()
    dup = store.q1("SELECT id, status, title, path FROM files WHERE sha256=?", (sha,))
    if dup:
        return {**dict(dup), "duplicate": True}, False
    kind, mime = media.detect_kind(name, mime)
    item_id = new_id()
    ext = Path(name).suffix.lower()
    safe = slugify(Path(name).stem) + ext
    config.ensure_dirs()
    dest = config.INBOX / f"{item_id}_{safe}"
    dest.write_bytes(data)
    tm["save"] = round(time.time() - t0, 3)
    title = humanize(name)
    fenced = _ignored(name)

    t = time.time()
    text, pages, width, height, dur = "", None, None, None, None
    page_texts: list[str] = []
    img_for_vec: bytes | None = None
    wav: Path | None = None
    if not fenced:
        try:
            if kind in ("text", "email"):
                text = media.read_text(dest)
            elif kind == "pdf":
                text, page_texts = media.pdf_text(dest)
                pages = len(page_texts) or None
                png = media.pdf_page_png(dest)
                if png:
                    media.write_thumb(png, item_id)
                    img_for_vec, width, height = media.image_for_model(png, 896)
                if len(text.strip()) < 40:  # a scan: Tesseract reads page 1 now, every page in the background
                    page_texts = []
                    scan = media.pdf_page_png(dest, 1, 200)
                    if scan:
                        text, tm["ocr_fast"] = media.ocr_image(scan, timeout=8)
            elif kind == "image":
                img_for_vec, width, height = media.image_for_model(data, 896)
                media.write_thumb(data, item_id)
                text, tm["ocr_fast"] = media.ocr_image(data, timeout=8)  # findable by its words within a second
            elif kind in ("audio", "video"):
                wav = media.to_wav16k(dest, item_id)
                dur = media.duration(wav)
                media.waveform_thumb(wav, item_id)
        except Exception as e:  # a broken file is still stored and findable by name
            log.warning("fast text step failed for %s: %s", name, e)
    tm["text_fast"] = round(time.time() - t, 3)

    store.x("""INSERT INTO files (id, path, name, ext, mime, kind, size, mtime, sha256, category, year_month, doc_date,
               title, summary, purpose, digest_path, verticals_json, full_text, status, duration_s, width, height, pages,
               created_at, timings_json) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (item_id, rel(dest), name, ext, mime, kind, len(data), int(mtime or time.time()), sha, "inbox", None, None,
             title, "", None, None, None, text[:200_000], "fenced" if fenced else "processing", dur, width, height, pages,
             store.now_iso(), None))
    _write_fts(item_id, title=title, refs=name, full_text=text[:200_000])

    # step 4: instant embedding (name + first 2k chars, image vector, audio windows)
    t = time.time()
    try:
        if not fenced:
            v = embed.texts([embed.doc_text(title, f"{name}\n{text[:2000]}")])[0]
            store.put_vectors(item_id, "text", [(v, 0, None, None)])
            if img_for_vec:
                store.put_vectors(item_id, "image", [(embed.media(img_for_vec), 0, None, None)])
    except Exception as e:
        log.warning("instant embedding failed for %s: %s", name, e)
    tm["instant_embed"] = round(time.time() - t, 3)
    tm["upload_total"] = round(time.time() - t0, 3)
    store.x("UPDATE files SET timings_json=? WHERE id=?", (json.dumps(tm), item_id))
    if page_texts and len(page_texts) > 1:
        store.tx([("INSERT INTO chunks VALUES (?,?,?,?,?,?)", (item_id, i, None, None, i + 1, pt[:20000]))
                  for i, pt in enumerate(page_texts)])
    status = "fenced" if fenced else "processing"
    events.publish({"id": item_id, "status": status, "title": title, "category": "inbox", "kind": kind})
    return {"id": item_id, "status": status, "title": title, "path": rel(dest), "kind": kind}, not fenced


def _write_fts(item_id: str, title: str = "", refs: str = "", entities: str = "", keywords: str = "", questions: str = "",
               summary: str = "", items: str = "", full_text: str = "") -> None:
    store.tx([("DELETE FROM files_fts WHERE id=?", (item_id,)),
              ("INSERT INTO files_fts (id, title, refs, entities, keywords, questions, summary, items, full_text) VALUES (?,?,?,?,?,?,?,?,?)",
               (item_id, title, refs, entities, keywords, questions, summary, items, full_text))])


# ---------------------------------------------------------------- steps 3 (slow), 5-9
def _vision(jpeg: bytes) -> tuple[str, dict]:
    """The 4B reads the image; on an error the caller falls back to Tesseract's text."""
    try:
        return extract.vision_transcribe(jpeg)
    except Exception as e:
        log.warning("vision failed, using Tesseract text: %s", e)
        return "", {"error": str(e)[:200]}


def process(item_id: str) -> None:
    row = store.get_file(item_id)
    if not row:
        return
    tm = json.loads(row.get("timings_json") or "{}")
    kind, name = row["kind"], row["name"]
    src = abspath(row["path"])
    text = row["full_text"] or ""
    segments: list[dict] = []
    events.publish({"id": item_id, "status": "reading", "title": row["title"], "kind": kind})

    # step 3, slow part: vision OCR, scanned PDFs, speech-to-text
    t = time.time()
    use_vision = False
    ocr_extra = ""  # Tesseract's reading of what the 4B also read: indexed for search only (a second chance at ids)
    if kind == "image":
        data = src.read_bytes()
        ocr_text, tm["ocr"] = media.ocr_image(data)
        jpeg, _, _ = media.image_for_model(data)
        vtext, tm["vision"] = _vision(jpeg)
        text = vtext or ocr_text  # the 4B is busy or down: Tesseract's text still gets filed
        use_vision = bool(vtext)
        ocr_extra = ocr_text if vtext else ""
    elif kind == "pdf" and len(media.pdf_text(src)[0].strip()) < 40:  # a scan: no text layer
        page_ocr, tm["ocr"] = media.ocr_pdf(src)  # every page, ~0.5 s each, 4 at a time
        png = media.pdf_page_png(src, 1, 150)
        vtext = ""
        if png:
            jpeg, _, _ = media.image_for_model(png)
            vtext, tm["vision"] = _vision(jpeg)  # the 4B reads page 1 (letterhead, sender, date) best
        page_texts = [vtext or (page_ocr[0] if page_ocr else "")] + page_ocr[1:]
        text = "\n\n".join(pt for pt in page_texts if pt)
        use_vision = bool(vtext)
        ocr_extra = page_ocr[0] if vtext and page_ocr else ""
        stmts = [("DELETE FROM chunks WHERE id=?", (item_id,))]
        if len(page_texts) > 1:
            stmts += [("INSERT INTO chunks VALUES (?,?,?,?,?,?)", (item_id, i, None, None, i + 1, pt[:20000]))
                      for i, pt in enumerate(page_texts)]
        store.tx(stmts)
    elif kind in ("audio", "video"):
        wav = config.WORK / f"{item_id}.16k.wav"
        if not wav.exists():
            wav = media.to_wav16k(src, item_id)
        ta = time.time()
        wins = media.audio_windows(wav)  # native audio vectors: 30 s windows, 5 s overlap
        store.put_vectors(item_id, "audio", [(embed.media(b), i, s0, e0) for i, (s0, e0, b) in enumerate(wins)])
        tm["audio_embed"] = round(time.time() - ta, 2)
        segments, lang = media.transcribe_auto(wav, item_id)
        tm["stt_lang"] = lang
        text = "\n".join(f"[{s['start_s']:.1f}s] {s['text']}" for s in segments)
        wav.unlink(missing_ok=True)
    tm["text_slow"] = round(time.time() - t, 2)

    # step 5: 20 verticals. The image was already read by the 4B on :8080 (vision, step 3); extraction is then
    # text-only on the 2B at :8081 (MODELS_READY: "2B for text that is already extracted"; 95 vs 50 tok/s).
    # PAPIERKRAM_IMAGE_EXTRACT_URL=http://127.0.0.1:8080 sends image extraction to the 4B instead.
    base = config.IMAGE_EXTRACT_URL if use_vision else config.EXTRACT_URL
    plain = re.sub(r"^\[\d+\.\d+s\] ", "", text, flags=re.M) if segments else text

    def on_card(card: dict) -> None:
        events.publish({"id": item_id, "status": "card", "title": card.get("title") or row["title"],
                        "category": card.get("category"), "summary": card.get("summary"), "kind": kind})

    t = time.time()
    v, info = extract.verticals(kind, name, plain, base, on_card=on_card)
    tm["extract"] = info
    tm["extract_total"] = round(time.time() - t, 2)
    status = info["status"]
    if not v.get("title"):
        v["title"] = row["title"]
    # step 5b: rules pass (rules.py): code checks the model's dates and amounts against the text, no model (V2_PLAN §3)
    v = rules.apply(v, plain, name)

    # step 6: brain path
    t = time.time()
    doc_date = v.get("doc_date")
    m = re.search(r"(20\d\d)-(\d\d)-(\d\d)", name)  # a date in the file name beats the upload time
    file_date = f"{m[1]}-{m[2]}-{m[3]}" if m else dt.date.fromtimestamp(row["mtime"] or time.time()).isoformat()
    if doc_date == dt.date.today().isoformat() and m:  # "today" in the prompt leaks into doc_date
        doc_date = v["doc_date"] = file_date
    date = doc_date or file_date
    category = v.get("category") or "other"
    if src.parent.resolve() == config.INBOX.resolve() or not src.exists():
        folder = config.BRAIN / category / date[:7]
        folder.mkdir(parents=True, exist_ok=True)
        base_name = f"{date}_{slugify(v['title'])}"
        dest = folder / f"{base_name}{row['ext']}"
        n = 2
        while dest.exists():
            dest = folder / f"{base_name}-{n}{row['ext']}"
            n += 1
        shutil.move(str(src), dest)  # the bytes are never changed (rule 8)
    else:
        dest = src  # re-ingest: keep the file where it is, write a new digest
    digest = dest.with_name(dest.stem + ".digest.md")
    tm["file"] = round(time.time() - t, 3)

    # step 7: digest + INDEX.md row
    t = time.time()
    digest.write_text(render_digest(item_id, dest, row, v, status, text), encoding="utf-8")
    _index_row(date, category, v["title"], dest, digest, status)
    tm["digest"] = round(time.time() - t, 3)

    # step 8: DB rows, FTS, facets, deadlines, chunks, re-embed the digest
    t = time.time()
    refs = list(v["reference_ids"])
    refs_field = " ".join(refs + [norm_id(r) for r in refs] + [name, dest.name])
    entities = " ".join([v.get("sender") or ""] + v["people"] + v["orgs"] + v["places"])
    stmts: list[tuple[str, tuple]] = [
        ("""UPDATE files SET path=?, category=?, year_month=?, doc_date=?, title=?, summary=?, purpose=?, digest_path=?,
            verticals_json=?, full_text=?, status=? WHERE id=?""",
         (rel(dest), category, date[:7], doc_date, v["title"], v["summary"], v.get("doc_type"), rel(digest),
          json.dumps(v, ensure_ascii=False), text[:200_000], status, item_id)),
        ("DELETE FROM facets WHERE id=?", (item_id,)),
        ("DELETE FROM deadlines WHERE id=?", (item_id,)),
    ]
    facet_vals = [("sender", v.get("sender"))] + [("people", p) for p in v["people"]] + [("orgs", o) for o in v["orgs"]] + \
        [("places", p) for p in v["places"]] + [("ref", r) for r in refs] + \
        [("money", f"{m.get('amount')} {m.get('currency', '')}".strip()) for m in v["money"]]
    for facet, val in facet_vals:
        if val:
            stmts.append(("INSERT INTO facets VALUES (?,?,?,?)", (item_id, facet, val, norm_id(val))))
    for d in v["deadlines"]:
        stmts.append(("INSERT INTO deadlines VALUES (?,?,?,?,0)", (item_id, d["date"], d.get("what", ""), v.get("sender"))))
    if segments:
        stmts.append(("DELETE FROM chunks WHERE id=?", (item_id,)))
        for i, s in enumerate(segments):
            stmts.append(("INSERT INTO chunks VALUES (?,?,?,?,?,?)", (item_id, i, s["start_s"], s["end_s"], None, s["text"])))
    store.tx(stmts)
    _write_fts(item_id, title=v["title"], refs=refs_field, entities=entities, keywords=" ".join(v["keywords"]),
               questions=" ".join(v["questions"]),
               summary=" ".join([v["summary"], v.get("doc_type") or ""] + v["actions"] + v["decisions"]),
               items=" ".join(i.get("name", "") for i in v["items"]),
               full_text=(text + ("\n\n" + ocr_extra if ocr_extra else ""))[:200_000])

    doc =" ".join([v["summary"], " ".join(v["keywords"]), " ".join(v["questions"]), plain[:1500]])
    store.put_vectors(item_id, "text", [(embed.texts([embed.doc_text(v["title"], doc)])[0], 0, None, None)])
    chunk_rows = store.q("SELECT chunk, start_s, end_s, page, text FROM chunks WHERE id=? ORDER BY chunk", (item_id,))
    if not chunk_rows and len(plain) > 2500:  # long text: 1,500-char windows
        win = [plain[i:i + 1500] for i in range(0, min(len(plain), 60000), 1300)]
        store.tx([("INSERT INTO chunks VALUES (?,?,?,?,?,?)", (item_id, i, None, None, None, w)) for i, w in enumerate(win)])
        chunk_rows = store.q("SELECT chunk, start_s, end_s, page, text FROM chunks WHERE id=? ORDER BY chunk", (item_id,))
    if chunk_rows:
        vecs = embed.texts([embed.doc_text(v["title"], r["text"]) for r in chunk_rows])
        store.put_vectors(item_id, "chunk", [(vec, r["chunk"], r["start_s"], r["end_s"]) for vec, r in zip(vecs, chunk_rows)])
    tm["reembed"] = round(time.time() - t, 3)
    store.x("UPDATE files SET timings_json=? WHERE id=?", (json.dumps(tm), item_id))

    # step 9
    memory.rebuild_quietly()  # links to the files already there (memory.py), before the UI hears 'ready'
    proactive.after_ingest_quietly(item_id)  # payment and checklist cards from code, not the model (proactive.py)
    events.publish({"id": item_id, "status": status, "title": v["title"], "category": category, "kind": kind,
                    "summary": v["summary"], "path": rel(dest)})


# ---------------------------------------------------------------- digest + INDEX.md
_IBAN = re.compile(r"\b[A-Z]{2}\d{2}(?:\s?[A-Z0-9]{4}){2,7}(?:\s?[A-Z0-9]{1,4})?\b")
_SECRET = re.compile(r"(?i)\b(passwor[dt]|kennwort|wlan[- ]?schl[üu]ssel|wifi[- ]?key|pin)\b(\s*[:=]\s*)(\S+)")


_PERSONAL = re.compile(r"(?i)(?<![\w])(\d{2} \d{3} \d{3} \d{3}|[A-Z]\d{9}|\d{2} ?\d{6} ?[A-Z] ?\d{3})(?![\w])|"
                       r"((?:steuer-?id|identifikationsnummer|idnr|versichertennummer|sv-?nummer|rentenversicherungsnummer)"
                       r"\W{0,20})([A-Z]?\d[\d ]{6,14}\d)")


def _mask_keep4(x: str) -> str:
    flat = x.replace(" ", "")
    return "•" * max(len(flat) - 4, 0) + flat[-4:]


def mask(s: str) -> str:
    """Rule 10: secret-shaped text (IBAN, passwords, Steuer-ID, Versichertennummer, SV-Nummer) is masked in digests,
    keeping the last 4 characters."""
    if not s:
        return s
    s = _PERSONAL.sub(lambda m: _mask_keep4(m[1]) if m[1] else m[2] + _mask_keep4(m[3]), s)
    s = _IBAN.sub(lambda m: "•" * max(len(m[0].replace(" ", "")) - 4, 0) + m[0].replace(" ", "")[-4:], s)
    return _SECRET.sub(lambda m: m[1] + m[2] + "•" * max(len(m[3]) - 4, 0) + m[3][-4:], s)


def _cell(s) -> str:
    return mask(str(s)).replace("|", "\\|").replace("\n", " ")


def render_digest(item_id: str, dest: Path, row: dict, v: dict, status: str, text: str) -> str:
    fm = ["---", f"id: {item_id}", f"file: {dest.name}", f"kind: {row['kind']}", f"category: {v['category']}",
          f"doc_date: {v.get('doc_date') or ''}", f"status: {status}", f"ingested: {store.now_iso()}",
          f"sha256: {row['sha256']}", "---", ""]
    dl = "; ".join(f"{d['date']}: {d.get('what', '')}" for d in v["deadlines"]) or "–"
    money = "; ".join(f"{m.get('amount')} {m.get('currency', '')} ({m.get('what', '')})" for m in v["money"]) or "–"
    rows = [("Type", v.get("doc_type") or "–"), ("Date", v.get("doc_date") or "–"), ("Sender", v.get("sender") or "–"),
            ("Deadlines", dl), ("Money", money), ("Reference ids", ", ".join(v["reference_ids"]) or "–"),
            ("People", ", ".join(v["people"]) or "–"), ("Organisations", ", ".join(v["orgs"]) or "–"),
            ("Places", ", ".join(v["places"]) or "–"), ("Actions", "; ".join(v["actions"]) or "–"),
            ("Decisions", "; ".join(v["decisions"]) or "–"),
            ("Items", "; ".join(f"{i.get('name')}{' ' + str(i['price']) if i.get('price') is not None else ''}" for i in v["items"]) or "–"),
            ("Keywords", ", ".join(v["keywords"]) or "–"), ("Language", ", ".join(v["language"]) or "–"),
            ("Urgency", v["urgency"]), ("Sensitivity", v["sensitivity"])]
    body = [f"# {_cell(v['title'])}", "", mask(v["summary"]), "", "| Vertical | Answer |", "|---|---|"]
    body += [f"| {k} | {_cell(val)} |" for k, val in rows]
    body += ["", "## Questions this file answers"] + [f"- {mask(qq)}" for qq in v["questions"]]
    if text.strip():
        excerpt = mask(text.strip()[:4000])
        body += ["", "## Text" if row["kind"] not in ("audio", "video") else "## Transcript", "", "```text", excerpt, "```"]
    body += ["", "<!-- verticals (machine-readable, for reindex) -->", "```json", mask(json.dumps(v, ensure_ascii=False)), "```", ""]
    return "\n".join(fm + body)


def _index_row(date: str, category: str, title: str, dest: Path, digest: Path, status: str) -> None:
    idx = config.BRAIN / "INDEX.md"
    if not idx.exists():
        idx.write_text("# Index\n\n| Date | Category | Title | File | Digest | Status |\n|---|---|---|---|---|---|\n")
    r_file = dest.relative_to(config.BRAIN)
    r_dig = digest.relative_to(config.BRAIN)
    line = f"| {date} | {category} | {_cell(title)} | [{dest.name}]({r_file}) | [digest]({r_dig}) | {status} |\n"
    with idx.open("a", encoding="utf-8") as f:
        f.write(line)


def requeue_unfinished() -> list[str]:
    """After a restart: items still 'processing' whose file exists get processed again."""
    ids = []
    for r in store.q("SELECT id, path FROM files WHERE status IN ('processing', 'reading')"):
        if abspath(r["path"]).exists():
            ids.append(r["id"])
    return ids


def vec_dim_ok() -> bool:
    r = store.q1("SELECT vec FROM vectors LIMIT 1")
    return r is None or len(np.frombuffer(r["vec"], dtype=np.float32)) == config.EMBED_DIM
