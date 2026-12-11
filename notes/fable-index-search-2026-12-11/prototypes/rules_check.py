"""How much would a zero-LLM rules pass fix? Reads the COPY of the scratch brain only."""
import json, re, sqlite3, datetime as dt, collections
DB = "/private/tmp/fable-brain/exp/brain/.index/brain.sqlite"
c = sqlite3.connect(DB); c.row_factory = sqlite3.Row
MONTHS = {"januar":1,"februar":2,"märz":3,"maerz":3,"april":4,"mai":5,"juni":6,"juli":7,"august":8,"september":9,"oktober":10,"november":11,"dezember":12,
          "january":1,"february":2,"march":3,"may":5,"june":6,"july":7,"october":10,"december":12}
def dates_in(text):
    out = set()
    for d, m, y in re.findall(r"\b(\d{1,2})\.\s?(\d{1,2})\.\s?(\d{4}|\d{2})?\b", text):
        y = int(y) if y else None
        if y and y < 100: y += 2000
        out.add((y, int(m), int(d)))
    for y, m, d in re.findall(r"\b(20\d\d)-(\d\d)-(\d\d)\b", text): out.add((int(y), int(m), int(d)))
    for d, mon, y in re.findall(r"\b(\d{1,2})\.?\s+([A-Za-zäÄ]+)\s*(20\d\d)?", text):
        if mon.lower() in MONTHS: out.add((int(y) if y else None, MONTHS[mon.lower()], int(d)))
    for mon, d, y in re.findall(r"\b([A-Za-z]+)\s+(\d{1,2})(?:st|nd|rd|th)?,?\s*(20\d\d)?", text):
        if mon.lower() in MONTHS: out.add((int(y) if y else None, MONTHS[mon.lower()], int(d)))
    return out
AMT = re.compile(r"(?<![\d.,/])(\d{1,3}(?:\.\d{3})*,\d{2}|\d{1,3}(?:,\d{3})*\.\d{2}|\d+,\d{2})\s?(?:€|EUR|Euro)|(?:€|EUR)\s?(\d{1,3}(?:[.,]\d{3})*[.,]\d{2})")
TOTAL = re.compile(r"(?i)(gesamtbetrag|rechnungsbetrag|zu zahlen|zahlbetrag|offener betrag|gesamt|summe|total|amount due|betrag|auszahlung|netto|brutto)[^\n]{0,40}")
rows = c.execute("SELECT id, name, doc_date, full_text, verticals_json FROM files ORDER BY name").fetchall()
kept = dropped = 0; detail = []
money_llm = money_rx = 0
for r in rows:
    v = json.loads(r["verticals_json"] or "{}"); text = r["full_text"] or ""
    ds = dates_in(text)
    for d in v.get("deadlines") or []:
        due = d.get("date") or d.get("due") or ""
        try: y, m, dd = map(int, due.split("-"))
        except Exception: continue
        in_text = (y, m, dd) in ds or (None, m, dd) in ds
        same_as_doc = due == (r["doc_date"] or "")
        verdict = "keep" if (in_text and not same_as_doc) else "drop"
        detail.append((r["name"][:44], due, (d.get("what") or d.get("action") or "")[:38], "in text" if in_text else "NOT in text", "=doc_date" if same_as_doc else "", verdict))
    amts = [a or b for a, b in AMT.findall(text)]
    money_llm += bool(v.get("money")); money_rx += bool(amts)
    if "-m" in __import__("sys").argv:
        print(f"{r['name'][:46]:46s} llm={[(m.get('amount'), m.get('label','')[:14]) for m in (v.get('money') or [])][:3]}  regex={amts[:6]}")
print(f"files with money: LLM {money_llm}/{len(rows)}  regex on text {money_rx}/{len(rows)}")
for row in detail: print("  %-44s %s %-38s %-12s %-9s %s" % row)
print("deadline rows:", len(detail), " keep:", sum(1 for d in detail if d[5] == "keep"), " drop:", sum(1 for d in detail if d[5] == "drop"))
