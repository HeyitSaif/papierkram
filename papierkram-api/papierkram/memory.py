"""Links between files, without a model (V2_PLAN.md §3 step 2, row 8b). Port of Fable's linker prototype
(notes/fable-index-search-2026-12-11/prototypes/link_proto.py): on the 37 demo files it finds 40 of 41 same-matter
pairs at precision 0.66, where the old "any shared facet" join found 19 at 0.22.

What links two files (weight x idf, idf = ln(1 + N / files with it)):
  ref     the same reference number (Beitragsnummer, Aktenzeichen, Versichertennummer, IBAN, ...), from the text and the
          model, folded (O->0, l/i->1) so OCR slips still match                                          3.0
  fact    the same fact under different labels: "Religion: römisch-katholisch (rk)" = "Konfession: rk"   3.0
  org     the same organisation, by a distinctive word ("Spreeblick"), one typo allowed for voice memos   1.5
  person  the same surname + initial                                                                        1.5
  term    a rare topic word in both ("Kirchensteuer", "Rundfunkbeitrag")                                   1.0
A file that only MENTIONS something in its text counts half. Anything in more than max(5, 25 %) of the files is
a hub (the owner's own name) and links nothing. Pairs scoring >= 1.5 are stored with the reason and the line that shows it.

    rebuild()            recompute the links table (ms for hundreds of files; runs after each ingest)
    linked(id, limit)    [{id, title, category, doc_date, why, weight, passage}], strongest first
"""
from __future__ import annotations

import collections
import itertools
import json
import logging
import math
import re
import threading

from . import store

log = logging.getLogger("papierkram.memory")
_lock = threading.Lock()
MIN_SCORE = 1.5
W = {"ref": 3.0, "fact": 3.0, "org": 1.5, "person": 1.5, "term": 1.0}
UML = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"})

LABEL = (r"(?:Beitragsnummer|Versichertennummer|Kundennummer|Rechnungsnummer|Rechnung\s+Nr\.?|Vertragskonto|Aktenzeichen|"
         r"Az\.?|Vorgangsnummer|Versicherungsschein|Steuer-ID|Identifikationsnummer(?:\s+lautet)?|Steuernummer|"
         r"Personalnummer|Auftragsnummer|Unser\s+Zeichen|Ihr\s+Zeichen|INVOICE\s*#|Invoice\s*#|Verwendungszweck|"
         r"SV-Nummer|Kassenzeichen|Mitgliedsnummer|Vertragsnummer)")
ID = r"([A-Z0-9][A-Za-z0-9./-]*(?:[ ][A-Z0-9][A-Za-z0-9./-]*){0,5})"
AZ = re.compile(r"\b(\d{1,3}\s?[A-Z0O]{1,2}\s?\d{1,5}/\d{2})\b")
IBAN = re.compile(r"\b([A-Z]{2}\d{2}(?:\s?[A-Z0-9]{4}){2,7}(?:\s?[A-Z0-9]{1,4})?)\b")
LEGAL = {"gmbh", "ag", "ug", "mbh", "mbb", "kg", "ev", "se", "co", "und", "partner", "the", "der", "die", "das", "fuer",
         "of", "demo", "fiktiv", "fiktive"}
GENERIC = {"hausverwaltung", "krankenkasse", "kanzlei", "praxis", "service", "bank", "versicherung", "buchhandlung",
           "labor", "klinik", "klinikum", "landgericht", "amt", "buergeramt", "finanzamt", "markt", "software", "recht",
           "rechtsanwaelte", "berlin", "musterstadt", "medizinisches", "versorgungszentrum", "hausarztpraxis", "gehalt",
           "deutschkurs", "immobilien", "kundenservice", "sachverstaendiger"}
TITLES = {"frau", "herr", "herrn", "mr", "mrs", "ms", "dr", "med", "prof", "dipl", "ing", "ia", "i", "a", "rechtsanwalt",
          "rechtsanwaeltin", "richterin"}
# facts that mean the same under different labels; value -> canonical value
FACTS = {"religion": (re.compile(r"(?i)\b(Religion(?:szugehörigkeit)?|Konfession|Kirchensteuermerkmal|KiSt-Merkmal)\s*:\s*([^\n|]{1,40})"),
                      lambda v: "rk" if re.search(r"(?i)\brk\b|katholisch", v) else "ev" if re.search(r"(?i)\bev\b|evangelisch", v)
                      else "none" if re.search(r"(?i)keine|ohne|--|\bvd\b", v) else re.sub(r"\W+", "", v.lower())[:12])}
TERMS = {"kirchensteuer": "church tax (Kirchensteuer)", "rundfunkbeitrag": "Rundfunkbeitrag", "beitragsservice": "Beitragsservice",
         "blaue karte": "Blue Card", "blue card": "Blue Card", "umzug": "moving (Umzug)", "saeumniszuschlag": "late fee"}


def _norm(s: str) -> str:
    return re.sub(r"[^0-9a-z]", "", (s or "").lower())


def _fold(n: str) -> str:
    return n.replace("o", "0").replace("l", "1").replace("i", "1")


def _ntext(s: str) -> str:
    return re.sub(r"[^0-9a-z]+", " ", (s or "").lower().translate(UML)).strip()


def _good_id(raw: str) -> str | None:
    n = _norm(raw)
    if len(n) < 5 or not re.search(r"\d", n) or re.fullmatch(r"(19|20)\d\d", n) or re.fullmatch(r"\d{5}", n):
        return None
    if re.fullmatch(r"\d{1,2}\.\d{1,2}\.\d{2,4}", raw.strip()) or re.search(r"\d+,\d\d\b", raw):
        return None  # a date or an amount
    return n


def _ids_from_text(text: str) -> dict[str, str]:
    out = {}
    for m in re.finditer(LABEL + r"\s*[:#]?\s*" + ID, text or ""):
        raw = re.split(r"\s{2,}|\n", m.group(1))[0].strip(" .,;")
        keep = []
        for t in raw.split(" "):  # cut trailing words: "492 718 305 Frau" -> "492 718 305"
            if re.search(r"\d", t) or (len(t) <= 3 and t.isupper()):
                keep.append(t)
            else:
                break
        raw = " ".join(keep)
        if n := _good_id(raw):
            out[_fold(n)] = raw
    for m in AZ.finditer(text or ""):
        out[_fold(_norm(m.group(1)))] = m.group(1)
    for m in IBAN.finditer(text or ""):
        n = _norm(m.group(1))
        if len(n) >= 15:
            out["iban" + _fold(n)] = "IBAN …" + n[-4:].upper()
    return out


def _ids_from_llm(refs: list) -> dict[str, str]:
    out = {}
    for r in refs or []:
        r = str(r)
        raw = r.split(":")[-1].strip() if ":" in r else r
        if m := AZ.search(raw):
            out[_fold(_norm(m.group(1)))] = m.group(1)
            continue
        raw2 = " ".join(t for t in re.split(r"\s+", raw) if re.search(r"\d", t) or (len(t) <= 3 and t.isupper()))
        n = _good_id(raw2 or raw)
        if n and not raw.lower().startswith(("iban", "§")):
            out[_fold(n)] = raw2 or raw
    return out


def _org_key(s: str) -> tuple:
    s = re.sub(r"\([^)]*\)", " ", s or "")
    return tuple(t for t in _ntext(s).split() if t not in LEGAL and not t.isdigit())


def _person_key(s: str):
    if re.search(r"\d", s or ""):
        return None
    toks = [t for t in _ntext(s).split() if t not in TITLES]
    if not toks or toks[-1] in ("user", "speaker", "colleague"):
        return None
    return (toks[-1], toks[0][0] if len(toks) > 1 else "")


def _looks_org(s: str) -> bool:
    return bool(re.search(r"(?i)\b(gmbh|ug|ag|kanzlei|design|labs|versicherung|bank|praxis)\b", s or ""))


_STREET = re.compile(r"(?i)\b[\wäöüß.-]*(?:straße|strasse|str\.|weg|allee|platz|ufer|damm|ring|gasse|chaussee)\s+\d+|\b\d{5}\s+[A-ZÄÖÜ][\wäöüß-]+")


def _address_blocks(text: str) -> str:
    """The lines of a text that belong to an address block or letterhead: a line with a street or a postcode, and the two
    non-empty lines above it (name, company). Normalised and space-padded, for whole-word tests."""
    lines = [ln for ln in text.splitlines() if ln.strip()][:60]
    keep: set[int] = set()
    for i, ln in enumerate(lines):
        if _STREET.search(ln):
            keep |= {i, i - 1, i - 2}
    return " " + _ntext(" \n ".join(lines[i] for i in sorted(keep) if i >= 0)) + " "


def _distinctive(k: tuple) -> set[str]:
    return {t for t in k if len(t) >= 5 and t not in GENERIC}


def _ed1(a: str, b: str) -> bool:
    if abs(len(a) - len(b)) > 1:
        return False
    if a == b:
        return True
    i = 0
    while i < min(len(a), len(b)) and a[i] == b[i]:
        i += 1
    return a[i + 1:] == b[i + 1:] or a[i:] == b[i + 1:] or a[i + 1:] == b[i:]


def _line_with(text: str, needles: list[str]) -> str | None:
    """The first line of text that contains one of the needles (case- and space-insensitive), for the link's proof."""
    for ln in (text or "").splitlines():
        flat = _norm(ln)
        if any(n and (_norm(n) in flat or _fold(_norm(n)) in _fold(flat)) for n in needles):
            return re.sub(r"^\[\d+\.\d+s\]\s*", "", ln.strip())[:200]
    return None


# ---------------------------------------------------------------- rebuild
def rebuild() -> int:
    with _lock:
        files = {r["id"]: dict(r) for r in store.q(
            "SELECT id, name, kind, title, full_text, verticals_json FROM files WHERE status IN ('ready','needs_review')")}
        n = len(files)
        if n < 2:
            store.x("DELETE FROM links")
            return 0
        ent: dict[str, dict] = {t: collections.defaultdict(set) for t in W}
        disp: dict[tuple, str] = {}
        for fid, f in files.items():
            v = json.loads(f["verticals_json"] or "{}")
            text = f["full_text"] or ""
            for k, raw in {**_ids_from_llm(v.get("reference_ids")), **_ids_from_text(text)}.items():
                ent["ref"][k].add(fid)
                disp[("ref", k)] = raw
            orgs = list(v.get("orgs") or []) + ([v["sender"]] if v.get("sender") else []) + \
                [p for p in v.get("people") or [] if _looks_org(p)]
            for o in orgs:
                if _person_key(o) and re.match(r"(?i)^(dr|prof|herr|frau|mr|mrs)\b", o.strip()):
                    continue
                k = _org_key(o)
                if k and any(len(t) >= 4 for t in k):
                    ent["org"][k].add(fid)
                    disp.setdefault(("org", k), o)
            for p in (v.get("people") or []) + [o for o in orgs if re.match(r"(?i)^(dr|prof|herr|frau|mr|mrs)\b", o.strip())]:
                if _looks_org(p):
                    continue
                k = _person_key(p)
                if k and len(k[0]) >= 4:
                    ent["person"][k].add(fid)
                    disp.setdefault(("person", k), p)
            for key, (rx, canon) in FACTS.items():
                for m in rx.finditer(text):
                    k = (key, canon(m.group(2)))
                    ent["fact"][k].add(fid)
                    disp[("fact", k)] = f"{key}: {k[1]}"
            low = " " + _ntext(text) + " "
            for term, label in TERMS.items():
                if f" {term} " in low or (len(term) >= 9 and term.replace(" ", "") in low.replace(" ", "")):
                    ent["term"][label].add(fid)
                    disp[("term", label)] = label
        # merge organisations that share a distinctive word (one typo allowed when one side is only from audio)
        audio = {fid for fid, f in files.items() if f["kind"] in ("audio", "video")}
        keys = list(ent["org"])
        parent = {k: k for k in keys}

        def find(k):
            while parent[k] != k:
                k = parent[k]
            return k
        for a, b in itertools.combinations(keys, 2):
            da, db = _distinctive(a), _distinctive(b)
            same = bool(da and db and (da <= set(b) or db <= set(a)))
            if not same and (ent["org"][a] <= audio or ent["org"][b] <= audio):
                same = any(_ed1(x, y) for x in da for y in db)
            if same:
                parent[find(a)] = find(b)
        merged = collections.defaultdict(set)
        for k in keys:
            merged[find(k)] |= ent["org"][k]
            disp.setdefault(("org", find(k)), disp.get(("org", k), " ".join(k)))
        ent["org"] = merged
        # the brain's owner (the person the letters are addressed to) is in most files: never a link
        owner = collections.Counter()
        for f in files.values():
            seen = set()
            for m in re.finditer(r"(?m)^\s*(?:Frau|Herrn?|Mr\.?|Mrs\.?|Ms\.?|Kontoinhaber(?:in)?:)\s+([^,\n]{3,40})", f["full_text"] or ""):
                if k := _person_key(m.group(1)):
                    seen.add(k[0])
            # "Erika Beispiel, Lindenallee 7, 10405 Musterstadt" or the name on the line above the street: an addressee
            lines = [ln.strip() for ln in (f["full_text"] or "").splitlines() if ln.strip()][:40]
            for i, ln in enumerate(lines):
                name = re.match(r"^(?:Frau |Herrn? )?([A-ZÄÖÜ][a-zäöüß]+(?: [A-ZÄÖÜ][a-zäöüß-]+){1,2})(?:,|$)", ln)
                if name and (_STREET.search(ln) or any(_STREET.search(x) for x in lines[i + 1:i + 3])) and not _looks_org(ln):
                    if k := _person_key(name.group(1)):
                        seen.add(k[0])
            for s in seen:
                owner[s] += 1
        for k in [k for k in ent["person"] if owner[k[0]] >= 2]:
            del ent["person"][k]
        # the brain's own office (the firm or practice whose files these are) stands in the address block or letterhead of
        # most files, as the addressee or as a party: like the owner's name it would link everything to everything
        # (USE_CASES G12: "same org Kanzlei Hartmann" tied the IT contract and the lease to the court case). The other side
        # has an address block only in its own letters.
        blocks = {fid: _address_blocks(f["full_text"] or "") for fid, f in files.items()}
        padded = {fid: " " + _ntext(f["full_text"] or "") + " " for fid, f in files.items()}
        selfwords: set[str] = set()
        for k in list(ent["org"]):
            d = _distinctive(k)
            if not d:
                continue
            in_blocks = sum(1 for b in blocks.values() if any(f" {t} " in b for t in d))
            present = len(ent["org"][k] | {fid for fid, x in padded.items() if any(f" {t} " in x for t in d)})
            if in_blocks >= 2 and present >= max(3, 0.5 * n):
                selfwords |= d
                del ent["org"][k]
        for k in [k for k in ent["person"] if k[0] in selfwords]:
            del ent["person"][k]
        pk = list(ent["person"])
        pparent = {k: k for k in pk}

        def pfind(k):
            while pparent[k] != k:
                k = pparent[k]
            return k
        for a, b in itertools.combinations(pk, 2):
            if a[0] == b[0] and (a[1] == b[1] or not a[1] or not b[1]):
                pparent[pfind(a)] = pfind(b)
        pmerged = collections.defaultdict(set)
        for k in pk:
            pmerged[pfind(k)] |= ent["person"][k]
            disp.setdefault(("person", pfind(k)), disp.get(("person", k), k[0]))
        ent["person"] = pmerged
        # mentions in other files' text count half
        texts = {fid: " " + _ntext(f["full_text"]) + " " for fid, f in files.items()}
        compact = {fid: _norm(f["full_text"]) for fid, f in files.items()}
        mention: dict[str, dict] = {t: collections.defaultdict(set) for t in W}
        for k, fs in ent["org"].items():
            for t in _distinctive(k):
                for fid in files:
                    if fid not in fs and (f" {t} " in texts[fid] or (len(t) >= 8 and t in compact[fid])):
                        mention["org"][k].add(fid)
        for k, fs in ent["person"].items():
            for fid in files:
                if fid not in fs and len(k[0]) >= 5 and f" {k[0]} " in texts[fid]:
                    mention["person"][k].add(fid)
        for k, fs in ent["ref"].items():
            if not k.startswith("iban") and len(k) >= 6:
                for fid in files:
                    if fid not in fs and k in _fold(compact[fid]):
                        mention["ref"][k].add(fid)
        # edges
        hub = max(5, 0.25 * n)
        score: dict[tuple, float] = collections.defaultdict(float)
        why: dict[tuple, list] = collections.defaultdict(list)
        best: dict[tuple, tuple] = {}
        for typ in W:
            for k, fs in ent[typ].items():
                allf = fs | mention[typ].get(k, set())
                df = len(allf)
                if df < 2 or df > hub:
                    continue
                idf = math.log(1 + n / df)
                for a, b in itertools.combinations(sorted(allf), 2):
                    if a not in fs and b not in fs:
                        continue  # two mere mentions do not link each other
                    w = W[typ] * idf * (1.0 if (a in fs and b in fs) else 0.5)
                    score[(a, b)] += w
                    label = disp.get((typ, k), str(k))
                    why[(a, b)].append(f"same {typ if typ != 'ref' else 'reference'} {label}")
                    if w > best.get((a, b), (0, None, None))[0]:
                        best[(a, b)] = (w, typ, k)
        rows = []
        for (a, b), s in score.items():
            if s < MIN_SCORE:
                continue
            _, typ, k = best[(a, b)]
            needles = [disp.get((typ, k), "")] if typ in ("ref", "term") else \
                [k[1]] if typ == "fact" else list(_distinctive(k)) if typ == "org" else [k[0]] if typ == "person" else []
            if typ == "ref" and str(disp.get((typ, k), "")).startswith("IBAN"):
                needles = [k[4:][-8:]]
            if typ == "fact":
                needles = [m.group(0) for m in FACTS[k[0]][0].finditer(files[b]["full_text"] or "")][:1] or needles
            why_txt = "; ".join(dict.fromkeys(why[(a, b)]))[:200]
            for src, dst in ((a, b), (b, a)):
                nd = needles
                if typ == "fact":
                    nd = [m.group(0) for m in FACTS[k[0]][0].finditer(files[dst]["full_text"] or "")][:1] or needles
                rows.append((src, dst, typ, why_txt, round(s, 2), _line_with(files[dst]["full_text"], nd)))
        store.tx([("DELETE FROM links", ())] + [("INSERT OR REPLACE INTO links VALUES (?,?,?,?,?,?)", r) for r in rows])
        return len(rows) // 2


def linked(item_id: str, limit: int = 5) -> list[dict]:
    out = []
    for r in store.q("SELECT dst, kind, why, weight, passage FROM links WHERE src=? ORDER BY weight DESC LIMIT ?",
                     (item_id, limit)):
        f = store.get_file(r["dst"])
        if f:
            out.append({"id": f["id"], "title": f["title"], "category": f["category"], "doc_date": f["doc_date"],
                        "why": r["why"], "weight": r["weight"], "passage": r["passage"]})
    return out


def rebuild_quietly() -> None:
    try:
        n = rebuild()
        log.info("links rebuilt: %d pairs", n)
    except Exception:  # links are a bonus: never fail an ingest over them
        log.exception("links rebuild failed")


def superseded(item_id: str, doc_date: str | None, today) -> bool:
    """True if a file linked by the same reference number is newer and still has an open date from today on
    (the reminder replaces the first bill; the old date is not a second debt)."""
    for x in store.q("""SELECT f.id, f.doc_date FROM links l JOIN files f ON f.id=l.dst
                        WHERE l.src=? AND l.kind='ref'""", (item_id,)):
        if (x["doc_date"] or "") > (doc_date or "") and store.q1(
                "SELECT 1 FROM deadlines WHERE id=? AND done=0 AND due>=?", (x["id"], today.isoformat())):
            return True
    return False
