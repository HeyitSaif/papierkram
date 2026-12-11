"""Rules pass v2 (prototype, zero LLM): verify-or-snap-or-drop for extracted deadlines. Reads the brain COPY only."""
import json, re, sqlite3, datetime as dt, sys, calendar
DB = "/private/tmp/fable-brain/exp/brain/.index/brain.sqlite"
c = sqlite3.connect(DB); c.row_factory = sqlite3.Row
MON = {"januar":1,"februar":2,"märz":3,"maerz":3,"april":4,"mai":5,"juni":6,"juli":7,"august":8,"september":9,"oktober":10,"november":11,"dezember":12,
       "january":1,"february":2,"march":3,"may":5,"june":6,"july":7,"october":10,"december":12}
NUM = {"einer":1,"eine":1,"einem":1,"one":1,"zwei":2,"two":2,"drei":3,"three":3,"vier":4,"four":4,"sechs":6,"six":6,"acht":8,"zehn":10,"vierzehn":14}
WD = {"monday":0,"montag":0,"tuesday":1,"dienstag":1,"wednesday":2,"mittwoch":2,"thursday":3,"donnerstag":3,"friday":4,"freitag":4,"saturday":5,"samstag":5,"sunday":6,"sonntag":6}
def mk(y, m, d):
    try: return dt.date(y, m, d)
    except ValueError: return None
def fill(y, m, d, ref):
    if y: return mk(y, m, d)
    cand = mk(ref.year, m, d)
    if cand and (cand - ref).days < -60: cand = mk(ref.year + 1, m, d)
    return cand
def explicit(text, ref):
    out = set()
    for d, m, y in re.findall(r"(?<![\d.,])(\d{1,2})\.\s?(\d{1,2})\.(?:\s?(\d{4}|\d{2})(?!\d))?", text):
        y = int(y) if y else None
        if y and y < 100: y += 2000
        if 1 <= int(m) <= 12: out.add(fill(y, int(m), int(d), ref))
    for y, m, d in re.findall(r"\b(20\d\d)-(\d\d)-(\d\d)\b", text): out.add(mk(int(y), int(m), int(d)))
    for d, mon, y in re.findall(r"\b(\d{1,2})(?:st|nd|rd|th)?\.?\s+(?:of\s+)?([A-Za-zäÄ]+)\s*(20\d\d)?", text):
        if mon.lower() in MON: out.add(fill(int(y) if y else None, MON[mon.lower()], int(d), ref))
    for mon, d, y in re.findall(r"\b([A-Za-z]+)\s+(\d{1,2})(?:st|nd|rd|th)?,?\s*(20\d\d)?", text):
        if mon.lower() in MON: out.add(fill(int(y) if y else None, MON[mon.lower()], int(d), ref))
    for d in re.findall(r"\b(?:the|am|zum|bis zum)\s+(\d{1,2})(?:st|nd|rd|th|\.)(?!\s?\d)", text):   # "by the 18th": same or next month
        cand = mk(ref.year, ref.month, int(d))
        if cand and cand < ref: cand = mk(ref.year + (ref.month == 12), ref.month % 12 + 1, int(d))
        out.add(cand)
    for mon in re.findall(r"(?i)\b(?:ende|end of)\s+([A-Za-zä]+)", text):
        if mon.lower() in MON:
            m = MON[mon.lower()]; y = ref.year + (m < ref.month - 2)
            out.add(mk(y, m, calendar.monthrange(y, m)[1]))
    out.discard(None); return out
def add_months(d, n):
    m = d.month - 1 + n; y = d.year + m // 12; m = m % 12 + 1
    return mk(y, m, min(d.day, calendar.monthrange(y, m)[1]))
def relative(text, ref):
    out = set()
    anchor = ref
    m = re.search(r"(?i)(?:zugestellt am|zustellung am|einzug(?:sdatum)?(?: am)?:?|eingezogen am|ausgestellt am)\s*(\d{1,2})\.(\d{1,2})\.(\d{4})", text)
    if m: anchor = mk(int(m.group(3)), int(m.group(2)), int(m.group(1))) or ref
    for n, unit in re.findall(r"(?i)\b(?:binnen|innerhalb|within|in)\b(?:\s+einer\s+frist)?(?:\s+von)?\s+(\d{1,2}|[a-zäö]+)\s+(tag|day|woche|week|monat|month)", text):
        k = int(n) if n.isdigit() else NUM.get(n.lower())
        if not k: continue
        u = unit.lower()
        out.add(anchor + dt.timedelta(days=k) if u in ("tag", "day") else anchor + dt.timedelta(weeks=k) if u in ("woche", "week") else add_months(anchor, k))
    for w in re.findall(r"(?i)\b(?:by|bis|until|on|am|next|nächsten)\s+(monday|tuesday|wednesday|thursday|friday|saturday|sunday|montag|dienstag|mittwoch|donnerstag|freitag|samstag|sonntag)\b", text):
        delta = (WD[w.lower()] - ref.weekday()) % 7 or 7
        out.add(ref + dt.timedelta(days=delta))
    out.discard(None); return out
NOT_A_DEADLINE = re.compile(r"(?i)\b(start|begin|begins|effective|commence|beginn|vertragsbeginn)\b")
TRUTH_WRONG = {("mietvertrag", "2026-03-01"), ("mietvertrag", "2026-03-03"), ("dienstleistungsvertrag", "2026-04-01"), ("arbeitsvertrag", "2026-09-01"),
               ("wohnungsgeber", "2026-09-19"), ("anmeldebestaetigung", "2026-09-21"), ("steuer_id", "2026-09-22"), ("mitgliedsbescheinigung", "2026-09-25"),
               ("call_with_landlord", "2026-10-28"), ("gegenanwalt", "2026-12-11"), ("laborbefund", "2026-12-11"), ("kardiologie", "2026-12-19"),
               ("landgericht", "2026-12-17"), ("mandantengespraech", "2026-12-01"), ("akte_baufix", "2026-11-30")}
SHOULD_BE = {("wohnungsgeber", "2026-09-19"): "2026-09-15", ("landgericht", "2026-12-17"): "2026-12-23", ("mandantengespraech", "2026-12-01"): "2026-12-14",
             ("laborbefund", "2026-12-11"): "2027-02-28", ("kardiologie", "2026-12-19"): "2027-01-02"}
def is_wrong(name, due): return any(k in name and due == d for k, d in TRUTH_WRONG)
stats = dict(rows=0, wrong_before=0, right_kept=0, right_dropped=0, wrong_dropped=0, wrong_fixed=0, wrong_kept=0, wrong_misfixed=0)
for r in c.execute("SELECT id, name, kind, doc_date, full_text, verticals_json FROM files ORDER BY name"):
    v = json.loads(r["verticals_json"] or "{}"); text = r["full_text"] or ""
    fn = re.match(r"(\d{4})-(\d\d)-(\d\d)_", r["name"])
    ref = mk(*map(int, fn.groups())) if fn else dt.date.fromisoformat(r["doc_date"])     # file-name date beats the model's doc_date
    ex, rel = explicit(text, ref), relative(text, ref)
    used = set()
    if "-t" in sys.argv and ("wohnungsgeber" in r["name"] or "akte_baufix" in r["name"] or "umzug" in r["name"]): print("=====", r["name"]); print(text[:1500])
    for d in v.get("deadlines") or []:
        due = d.get("date") or d.get("due") or ""; what = d.get("what") or d.get("action") or ""
        try: dd = dt.date.fromisoformat(due)
        except Exception: continue
        stats["rows"] += 1; wrong = is_wrong(r["name"], due); stats["wrong_before"] += wrong
        if NOT_A_DEADLINE.search(what) and dd <= ref: verdict, new = "drop (start date, not a deadline)", None
        elif dd in rel or (dd in ex and dd != ref): verdict, new = "keep", dd
        elif rel - used - ex:
            new = min(rel - used - ex, key=lambda x: abs((x - dd).days)); verdict = f"fix -> {new}"
        else: verdict, new = ("drop (= document date)" if dd == ref else "drop (date not in the text)"), None
        if new: used.add(new)
        if not wrong: stats["right_kept" if new == dd else "right_dropped"] += 1
        elif new is None: stats["wrong_dropped"] += 1
        elif new == dd: stats["wrong_kept"] += 1
        else:
            want = next((s for (k, d0), s in SHOULD_BE.items() if k in r["name"] and d0 == due), None)
            stats["wrong_fixed" if want == new.isoformat() else "wrong_misfixed"] += 1
        if wrong or new != dd: print(f"  {'W' if wrong else 'R'} {r['name'][11:46]:35s} {due} {what[:34]:34s} -> {verdict}")
print(stats)
