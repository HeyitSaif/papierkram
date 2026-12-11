"""Test a llama-server chat endpoint for Akte: speed, tool call, vision OCR, 20-field JSON schema.

Usage: python test_llm.py <port> [letter.png] [--only speed,tools,vision,json,parallel]
Prints one JSON line per test.
"""
import base64, json, sys, time, urllib.request, concurrent.futures as cf

PORT = sys.argv[1]
IMG = sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else None
ONLY = None
if "--only" in sys.argv:
    ONLY = set(sys.argv[sys.argv.index("--only") + 1].split(","))
URL = f"http://127.0.0.1:{PORT}/v1/chat/completions"
NOTHINK = {"chat_template_kwargs": {"enable_thinking": False}}


def post(body, timeout=600):
    req = urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json"})
    t = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        out = json.load(r)
    out["_wall"] = round(time.time() - t, 2)
    return out


def tim(o):
    t = o.get("timings", {})
    return {"gen_tps": round(t.get("predicted_per_second", 0), 1), "prompt_tps": round(t.get("prompt_per_second", 0), 1),
            "gen_tokens": t.get("predicted_n"), "draft_accepted": t.get("draft_n_accepted"), "draft_n": t.get("draft_n"),
            "wall_s": o["_wall"]}


def report(name, **kv):
    print(json.dumps({"test": name, **kv}, ensure_ascii=False), flush=True)


def want(n):
    return ONLY is None or n in ONLY


SPEED_PROMPT = "Explain in about 250 words how a German tax office reminder letter works and what a citizen should do."

if want("speed"):
    post({"messages": [{"role": "user", "content": "Hi"}], "max_tokens": 8, **NOTHINK})  # warm-up
    o = post({"messages": [{"role": "user", "content": SPEED_PROMPT}], "max_tokens": 400, "temperature": 0, **NOTHINK})
    report("speed", **tim(o))

if want("tools"):
    tools = [{"type": "function", "function": {
        "name": "search_files", "description": "Search the user's local brain of files.",
        "parameters": {"type": "object", "properties": {
            "query": {"type": "string"},
            "category": {"type": "string", "enum": ["letters", "bills", "food", "tax", "meetings", "other"]}},
            "required": ["query"]}}}]
    o = post({"messages": [{"role": "user", "content": "Bring me my food menus from last month"}],
              "tools": tools, "max_tokens": 200, "temperature": 0, **NOTHINK})
    m = o["choices"][0]["message"]
    tc = m.get("tool_calls") or []
    report("tools", ok=bool(tc), call=(tc[0]["function"] if tc else m.get("content")), **tim(o))

if want("vision") and IMG:
    b64 = base64.b64encode(open(IMG, "rb").read()).decode()
    q = ("Read this letter. Answer as JSON with keys: sender, date, aktenzeichen, steuernummer, deadline, "
         "penalty_amount, phone. Copy numbers exactly.")
    o = post({"messages": [{"role": "user", "content": [
        {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
        {"type": "text", "text": q}]}], "max_tokens": 300, "temperature": 0,
        "response_format": {"type": "json_object"}, **NOTHINK})
    txt = o["choices"][0]["message"]["content"]
    truth = ["27/123/45678", "ESt 2025-0815", "15. Januar 2027", "25,00", "030 9024-1234", "28.11.2026", "Finanzamt"]
    norm = txt.replace("\\n", " ")
    hits = [t for t in truth if t.replace(" ", "") in norm.replace(" ", "") or (t == "15. Januar 2027" and "2027-01-15" in norm) or (t == "28.11.2026" and "2026-11-28" in norm) or (t == "25,00" and ("25.00" in norm or "25 " in norm))]
    report("vision", score=f"{len(hits)}/{len(truth)}", missed=[t for t in truth if t not in hits], answer=txt, **tim(o))

LETTER_TEXT = """Finanzamt Berlin-Mitte/Tiergarten, Neue Jakobstraße 6-7, 10179 Berlin. Herrn Max Mustermann, Beispielweg 12, 10115 Berlin.
Steuernummer: 27/123/45678. Datum: 28.11.2026. Aktenzeichen: ESt 2025-0815.
Erinnerung: Abgabe der Einkommensteuererklärung 2025. Sehr geehrter Herr Mustermann, für das Kalenderjahr 2025 liegt uns Ihre
Einkommensteuererklärung noch nicht vor. Bitte reichen Sie die Erklärung bis spätestens 15. Januar 2027 über ELSTER ein.
Geht die Erklärung nicht fristgerecht ein, kann ein Verspätungszuschlag von mindestens 25,00 Euro je angefangenem Monat
festgesetzt werden (§ 152 AO). Rückfragen: Frau Schneider, Telefon 030 9024-1234. Mit freundlichen Grüßen, Im Auftrag, Schneider"""

S = {"type": "string"}
A = {"type": "array", "items": S}
SCHEMA = {"type": "object", "additionalProperties": False, "properties": {
    "title": S, "summary": S,
    "category": {"enum": ["letters", "bills", "contracts", "ids", "health", "tax", "work", "meetings", "food", "travel", "home", "receipts", "photos", "notes", "other"]},
    "doc_type": S, "doc_date": {"type": ["string", "null"]}, "sender": {"type": ["string", "null"]},
    "people": A, "orgs": A, "places": A,
    "deadlines": {"type": "array", "items": {"type": "object", "properties": {"date": S, "what": S}, "required": ["date", "what"]}},
    "money": {"type": "array", "items": {"type": "object", "properties": {"amount": {"type": "number"}, "currency": S, "what": S}, "required": ["amount", "currency", "what"]}},
    "reference_ids": A, "actions": A, "decisions": A,
    "items": {"type": "array", "items": {"type": "object", "properties": {"name": S, "price": {"type": ["number", "null"]}}, "required": ["name"]}},
    "keywords": A, "language": A,
    "urgency": {"enum": ["none", "low", "high", "overdue"]},
    "sensitivity": {"enum": ["public", "personal", "sensitive"]},
    "questions": A}}
SCHEMA["required"] = list(SCHEMA["properties"])
# Cap every list: small models otherwise loop inside arrays until max_tokens.
CAPS = {"keywords": 15, "questions": 5, "people": 8, "orgs": 8, "places": 6, "deadlines": 6, "money": 8,
        "reference_ids": 8, "actions": 6, "decisions": 6, "items": 40, "language": 3}
for k, n in CAPS.items():
    SCHEMA["properties"][k] = {**SCHEMA["properties"][k], "maxItems": n}
EXTRACT_MSG = [{"role": "system", "content": "You fill in 20 fields about a document. Dates in ISO format. Keywords in German and English. Today is 2026-12-11.\n"
                "category is exactly one of: letters, bills, contracts, ids, health, tax, work, meetings, food, travel, home, receipts, photos, notes, other "
                "(a letter from the tax office is tax). urgency: none|low|high|overdue. sensitivity: public|personal|sensitive."},
               {"role": "user", "content": LETTER_TEXT}]


def extract():
    return post({"messages": EXTRACT_MSG, "max_tokens": 1200, "temperature": 0,
                 "response_format": {"type": "json_schema", "json_schema": {"name": "verticals", "schema": SCHEMA, "strict": True}}, **NOTHINK})


if want("json"):
    o = extract()
    txt = o["choices"][0]["message"]["content"]
    try:
        j = json.loads(txt)
        missing = [k for k in SCHEMA["required"] if k not in j]
        checks = {"category_tax_or_letters": j.get("category") in ("tax", "letters"),
                  "deadline_2027-01-15": any("2027-01-15" in d.get("date", "") for d in j.get("deadlines", [])),
                  "aktenzeichen": any("2025-0815" in r for r in j.get("reference_ids", [])),
                  "money_25": any(abs(m.get("amount", 0) - 25) < 0.01 for m in j.get("money", []))}
        report("json_schema", valid=True, missing=missing, checks=checks, sample={k: j[k] for k in ("title", "category", "deadlines", "urgency") if k in j}, **tim(o))
    except Exception as e:
        report("json_schema", valid=False, error=str(e), raw=txt[:300])

if want("parallel"):
    # one extraction + one chat at the same time: does chat stay fast?
    with cf.ThreadPoolExecutor(2) as ex:
        t = time.time()
        fe = ex.submit(extract)
        time.sleep(0.5)
        fc = ex.submit(post, {"messages": [{"role": "user", "content": SPEED_PROMPT}], "max_tokens": 300, "temperature": 0, **NOTHINK})
        c, e = fc.result(), fe.result()
    report("parallel", chat=tim(c), extract=tim(e), total_wall=round(time.time() - t, 1))
