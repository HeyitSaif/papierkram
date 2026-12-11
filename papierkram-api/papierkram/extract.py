"""The 20 verticals (VERTICALS.md) via llama-server JSON-schema extraction, plus vision transcription.

Tested recipe (MODELS_READY.md, mandatory):
  1. list the enum values (category, urgency, sensitivity) in the system prompt too;
  2. give every array a maxItems;
  3. thinking off; response_format json_schema; temperature 0.
Two calls on one cached prefix (system + document first, task last): a fast "card", then the "details".
"""
from __future__ import annotations

import base64
import datetime as dt
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor

import httpx

from . import config

NOTHINK = {"chat_template_kwargs": {"enable_thinking": False}}
_clients: dict[str, httpx.Client] = {}


def client(base: str) -> httpx.Client:
    if base not in _clients:
        _clients[base] = httpx.Client(base_url=base, timeout=httpx.Timeout(300, connect=5))
    return _clients[base]


def chat(base: str, messages: list, max_tokens: int, schema: dict | None = None, temperature: float = 0) -> tuple[str, str, dict]:
    body: dict = {"messages": messages, "max_tokens": max_tokens, "temperature": temperature, **NOTHINK}
    if schema is not None:
        body["response_format"] = {"type": "json_schema", "json_schema": {"name": "verticals", "schema": schema, "strict": True}}
    r = client(base).post("/v1/chat/completions", json=body)
    r.raise_for_status()
    o = r.json()
    ch = o["choices"][0]
    return ch["message"].get("content") or "", ch.get("finish_reason") or "", o.get("timings", {})


# ---------------------------------------------------------------- schema
S = {"type": "string"}
NS = {"type": ["string", "null"]}
A = {"type": "array", "items": S}
ENUMS = {
    "category": config.CATEGORIES,
    "urgency": ["none", "low", "high", "overdue"],
    "sensitivity": ["public", "personal", "sensitive"],
}
PROPS = {
    "title": S,
    "summary": S,
    "category": {"enum": ENUMS["category"]},
    "doc_type": S,
    "doc_date": NS,
    "sender": NS,
    "people": A, "orgs": A, "places": A,
    "deadlines": {"type": "array", "items": {"type": "object", "additionalProperties": False,
                                             "properties": {"date": S, "what": S}, "required": ["date", "what"]}},
    "money": {"type": "array", "items": {"type": "object", "additionalProperties": False,
                                         "properties": {"amount": {"type": "number"}, "currency": S, "what": S},
                                         "required": ["amount", "currency", "what"]}},
    "reference_ids": A, "actions": A, "decisions": A,
    "items": {"type": "array", "items": {"type": "object", "additionalProperties": False,
                                         "properties": {"name": S, "price": {"type": ["number", "null"]}}, "required": ["name", "price"]}},
    "keywords": A, "language": A,
    "urgency": {"enum": ENUMS["urgency"]},
    "sensitivity": {"enum": ENUMS["sensitivity"]},
    "questions": A,
}
CAPS = {"keywords": 15, "questions": 5, "people": 8, "orgs": 8, "places": 6, "deadlines": 6, "money": 8,
        "reference_ids": 8, "actions": 6, "decisions": 6, "items": 40, "language": 3}
for _k, _n in CAPS.items():
    PROPS[_k] = {**PROPS[_k], "maxItems": _n}

# Fable review: the card is what the UI needs first; summary before category helps the model decide.
CARD_KEYS = ["title", "summary", "category", "doc_type", "doc_date", "sender", "deadlines", "money", "urgency", "sensitivity"]
DETAIL_KEYS = ["people", "orgs", "places", "reference_ids", "actions", "decisions", "items", "keywords", "language", "questions"]
ALL_KEYS = CARD_KEYS + DETAIL_KEYS


def schema_for(keys: list[str]) -> dict:
    return {"type": "object", "additionalProperties": False, "properties": {k: PROPS[k] for k in keys}, "required": keys}


def system_prompt(today: str) -> str:
    return (
        "You read one document from the user's private files and fill in fields about it as JSON.\n"
        f"Today is {today}. Dates are ISO YYYY-MM-DD. A date without a year means the next such date after the document date.\n"
        "category is exactly one of: letters, bills, contracts, ids, health, tax, work, meetings, food, travel, home, receipts, photos, notes, other "
        "(a letter from the tax office / Finanzamt is tax; a restaurant menu or Speisekarte is food; meeting notes and meeting recordings are meetings; "
        "an invoice is bills; a letter from the landlord or Hausverwaltung about rent or Nebenkosten is home; a letter from an office or "
        "authority (Behörde, Amt, Landesamt, Bürgeramt) is letters; a personal voice memo or idea is notes unless its topic clearly fits "
        "another category).\n"
        "urgency is exactly one of: none, low, high, overdue. sensitivity is exactly one of: public, personal, sensitive "
        "(sensitive = tax ids, IBANs, passwords, health data).\n"
        "Keep names, ids, amounts and quotes exactly as written in the original language. Never invent facts: use null or [] when missing.\n"
        "title: at most 8 words, in English, built from this document only: <who it is from> <what kind of document> when the text "
        "names a sender, else 'Voice memo: <its topic>' or 'Note: <its topic>' with its topic as the text states it. Every name in "
        "the title must appear in the text or the file name. If the text is empty or makes no sense, use the words of the file name. "
        "summary: 2 sentences in English. sender: the issuing organisation if there is one, else the person.\n"
        "keywords: 8-15 search words in German AND English with synonyms (e.g. Steuer, tax, Finanzamt, tax office).\n"
        "reference_ids: only identifiers such as Steuernummer, Aktenzeichen, Vorgangsnummer, invoice/customer numbers, exactly as written; "
        "never dates, times, names or addresses; for IBANs only the last 4 characters.\n"
        "money: amounts as numbers; German format 1.680,00 means 1680.00. Leave money empty if no amount is named.\n"
        "items: every menu dish or invoice line with its full name exactly as printed, including notes in brackets such as (vegan), (vegetarisch) or (scharf), and its price as a number (null if none). Section headings are not items.\n"
        "deadlines: each date by which something must be done; what = the action due by then in plain words. A possible "
        "extension (Fristverlängerung bis …) is its own entry whose what says it is the extended deadline if an extension is granted.\n"
        "questions: 5 questions a person would ask that this document answers."
    )


def _doc_block(kind: str, name: str, text: str) -> str:
    text = text or ""
    if len(text) > 10000:  # head + tail: the end of letters holds deadlines and signatures
        text = text[:8000] + "\n[…]\n" + text[-2000:]
    return f"Document (kind: {kind}, file name: {name}):\n<<<\n{text.strip() or '(no text could be read)'}\n>>>\n\n"


def _messages(kind: str, name: str, text: str, keys: list[str]) -> list:
    today = dt.date.today().isoformat()
    task = "Fill in these fields as JSON: " + ", ".join(keys) + "."
    return [{"role": "system", "content": system_prompt(today)},
            {"role": "user", "content": _doc_block(kind, name, text) + task}]


def _call(base: str, kind: str, name: str, text: str, keys: list[str], max_tokens: int) -> tuple[dict | None, dict]:
    schema = schema_for(keys)
    info: dict = {}
    for attempt in range(2):  # retry once
        t = time.time()
        try:
            content, finish, timings = chat(base, _messages(kind, name, text, keys), max_tokens + attempt * 600, schema)
        except httpx.HTTPError as e:
            info = {"error": str(e)}
            continue
        info = {"s": round(time.time() - t, 2), "finish": finish, "gen_tps": round(timings.get("predicted_per_second", 0), 1),
                "attempt": attempt + 1}
        if finish == "length":
            continue
        try:
            return json.loads(content), info
        except json.JSONDecodeError:
            continue
    return None, info


def _date(v) -> str | None:
    if not isinstance(v, str):
        return None
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", v)
    if m:
        try:
            return dt.date(int(m[1]), int(m[2]), int(m[3])).isoformat()
        except ValueError:
            return None
    m = re.search(r"(\d{1,2})\.(\d{1,2})\.(\d{4})", v)
    if m:
        try:
            return dt.date(int(m[3]), int(m[2]), int(m[1])).isoformat()
        except ValueError:
            return None
    return None


def normalize(v: dict) -> dict:
    """Coerce whatever parsed into the 20-field shape (VERTICALS.md)."""
    out: dict = {}
    for k in ALL_KEYS:
        val = v.get(k)
        p = PROPS[k]
        if "enum" in p:
            val = val if val in p["enum"] else ("other" if k == "category" else p["enum"][0])
        elif p.get("type") == "array":
            val = val if isinstance(val, list) else []
            val = val[: CAPS.get(k, 50)]
            if p["items"].get("type") == "string":
                val = [str(s).strip() for s in val if isinstance(s, (str, int, float)) and str(s).strip()]
                seen: set = set()
                val = [s for s in val if not (s.lower() in seen or seen.add(s.lower()))]
            else:
                val = [x for x in val if isinstance(x, dict)]
        elif k == "doc_date":
            val = _date(val)
        else:
            val = val.strip() if isinstance(val, str) and val.strip() else (None if p is NS or k == "sender" else "")
        out[k] = val
    if (out["sender"] or "").lower() in ("unknown", "none", "n/a", "null", "-", "unbekannt"):
        out["sender"] = None
    for d in out["deadlines"]:
        d["date"] = _date(d.get("date")) or str(d.get("date", ""))
    out["deadlines"] = [d for d in out["deadlines"] if re.match(r"\d{4}-\d{2}-\d{2}$", d["date"] or "")]
    # "bis Ende Februar" in a December document means next February: a deadline far before the document date gets
    # the following year (the memo of 8 Dec 2026 had its extension stored as 2026-02-28).
    ref = out["doc_date"] or dt.date.today().isoformat()
    for d in out["deadlines"]:
        try:
            due, base = dt.date.fromisoformat(d["date"]), dt.date.fromisoformat(ref)
        except ValueError:
            continue
        if (base - due).days > 60:
            try:
                d["date"] = due.replace(year=due.year + 1).isoformat()
            except ValueError:  # 29 Feb
                d["date"] = due.replace(year=due.year + 1, day=28).isoformat()
    if out["category"] == "food":  # a menu's "valid from" date is not something the user has to do (Fable review D5)
        out["deadlines"] = []
    out["money"] = [m for m in out["money"] if isinstance(m.get("amount"), (int, float)) and m["amount"] != 0]
    refs = []
    for r in out["reference_ids"]:
        iban = re.fullmatch(r"[A-Z]{2}\d{2}[\s0-9A-Z]{10,}", r.replace(" ", " "))
        if iban:
            r = "IBAN …" + r.replace(" ", "")[-4:]
        if not re.search(r"\d", r) or _date(r) or re.search(r"(?i)\b(uhr|januar|februar|märz|april|mai|juni|juli|august|september|"
                                                        r"oktober|november|dezember|january|february|march|june|july|october|december)\b", r):
            continue
        refs.append(r)
    out["reference_ids"] = refs
    return out


def verticals(kind: str, name: str, text: str, base: str, on_card=None) -> tuple[dict, dict]:
    """Two-call extraction, both calls at once on the server's two slots (agy, 11 Dec: 8.9 s -> 4.2 s per file, same
    checks). The card still arrives first and fires on_card. Returns (normalised verticals, info incl. timings and status)."""
    info: dict = {"server": base}
    with ThreadPoolExecutor(max_workers=1) as pool:
        later = pool.submit(_call, base, kind, name, text, DETAIL_KEYS, 1500)
        card, ci = _call(base, kind, name, text, CARD_KEYS, 700)
        info["card"] = ci
        merged = dict(card or {})
        if card and on_card:
            c = normalize(merged)
            c["title"] = checked_title(c["title"], text, name)
            on_card(c)
        details, di = later.result()
    info["details"] = di
    merged.update(details or {})
    info["status"] = "ready" if card and details else "needs_review"
    out = normalize(merged)
    out["title"] = checked_title(out["title"], text, name)
    return out, info


# Names the system prompt uses in its category rules. A title that carries one the document does not contain was copied
# from the prompt: on 11 Dec a German dictation heard as English nonsense came back titled "Voice memo: call with the
# Finanzamt", the prompt's own example then.
_PROMPT_NAMES = ("finanzamt", "trattoria", "luna", "speisekarte", "hausverwaltung", "nebenkosten", "behörde", "landesamt",
                 "bürgeramt", "steuernummer", "aktenzeichen", "vorgangsnummer", "fristverlängerung")


def title_from_name(name: str) -> str:
    """'2026-12-10_diktat_hausarzt_mustermann.m4a' -> 'Diktat hausarzt mustermann'."""
    stem = re.sub(r"\.[A-Za-z0-9]{1,5}$", "", name)
    stem = re.sub(r"^\d{4}-\d{2}-\d{2}[_\- ]*", "", stem)
    words = re.sub(r"[_\-]+", " ", stem).strip()
    return (words[:1].upper() + words[1:]) if words else name


def checked_title(title: str, text: str, name: str) -> str:
    """The model's title, or one made from the file name when the text has nothing to title (empty or a few characters)
    or the title borrows a name from the prompt that this document does not contain."""
    words = re.findall(r"\w{2,}", text or "")
    if len(words) < 3 or not (title or "").strip():
        return title_from_name(name)
    have = f"{text} {name}".lower()
    if any(n in title.lower() and n not in have for n in _PROMPT_NAMES):
        return title_from_name(name)
    return title


# ---------------------------------------------------------------- vision
VISION_PROMPT = ("Transcribe all text visible in this image exactly as written, line by line. Keep numbers, ids, names, "
                 "dates and prices exactly. Do not translate. Then add one final line starting with 'IMAGE:' that describes "
                 "the image in one English sentence (what it is, e.g. a letter from the tax office, a restaurant menu, a photo of a bike).")


def vision_transcribe(jpeg: bytes, base: str | None = None) -> tuple[str, dict]:
    base = base or config.CHAT_URL
    b64 = base64.b64encode(jpeg).decode()
    msgs = [{"role": "user", "content": [
        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}},
        {"type": "text", "text": VISION_PROMPT}]}]
    t = time.time()
    content, finish, timings = chat(base, msgs, 1500)
    return content.strip(), {"s": round(time.time() - t, 2), "finish": finish, "gen_tps": round(timings.get("predicted_per_second", 0), 1)}
