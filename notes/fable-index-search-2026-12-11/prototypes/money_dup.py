import json, re, sqlite3, itertools, numpy as np
c = sqlite3.connect("/private/tmp/fable-brain/exp/brain/.index/brain.sqlite"); c.row_factory = sqlite3.Row
AMT = r"(\d{1,3}(?:\.\d{3})+,\d{2}|\d{1,3}(?:,\d{3})+\.\d{2}|\d+[.,]\d{2})"
CUR = re.compile(AMT + r"\s?(?:€|EUR|Euro)\b|(?:€|EUR)\s?" + AMT)
KEY = re.compile(r"(?i)(gesamtbetrag|rechnungsbetrag|zu zahlen|zahlbetrag|offener betrag|gesamtforderung|gesamt|summe|total|amount due|auszahlung|auszahlungsbetrag|jahresbeitrag|zu überweisen|betrag)")
def val(s):
    s = s.replace(" ", "")
    if re.search(r",\d{2}$", s): s = s.replace(".", "").replace(",", ".")
    else: s = s.replace(",", "")
    return float(s)
def total(text):
    best = None; allv = []
    for line in text.splitlines():
        vals = [val(a or b) for a, b in CUR.findall(line)]
        if not vals and KEY.search(line): vals = [val(x) for x in re.findall(r"(?<![\d.,/])" + AMT + r"(?![\d.,/]|\s?%)", line)]
        allv += vals
        if vals and KEY.search(line): best = max(vals) if best is None else max(best, max(vals))
    return best if best is not None else (max(allv) if allv else None), allv
EXP = {"rundfunkbeitrag_zahlungs": 63.08, "mahnung_stadtwerke": 133.40, "netzplus_internet": 44.99, "heizung_meyer": 386.75, "rechnung_umzug": 1240.0,
       "lena_park": 1250.0, "kfz_versicherung": 612.30, "buchhandlung": 89.70, "gegenanwalt_roth": 8400.0, "bahnticket": 49.90, "it_support": 390.0,
       "rundfunkbeitrag_anmeldung": 55.08, "auslaenderbehoerde": 100.0, "gehaltsabrechnung": 3346.48, "akte_baufix": 6900.0}
ok = llm_ok = 0
for r in c.execute("SELECT name, full_text, verticals_json FROM files ORDER BY name"):
    k = next((k for k in EXP if k in r["name"]), None)
    if not k: continue
    t, allv = total(r["full_text"] or "")
    v = json.loads(r["verticals_json"] or "{}"); lm = [m.get("amount") for m in v.get("money") or []]
    good = t is not None and abs(t - EXP[k]) < 0.005; ok += good; llm_ok += any(a is not None and abs(float(a) - EXP[k]) < 0.005 for a in lm)
    print(f"  {r['name'][11:50]:40s} expected {EXP[k]:>9.2f}  regex-total {t}  {'OK' if good else 'MISS'}   llm={lm}")
print(f"main amount right: regex {ok}/{len(EXP)}  LLM {llm_ok}/{len(EXP)}")

# near-duplicate signals: word 5-shingle Jaccard on text, image-vector cosine
def sh(t):
    w = re.findall(r"\w+", re.sub(r"IMAGE:.*", "", (t or "").lower())); return {" ".join(w[i:i + 5]) for i in range(max(0, len(w) - 4))}
F = {r["id"]: (r["name"], sh(r["full_text"])) for r in c.execute("SELECT id, name, full_text FROM files")}
img = {r["id"]: np.frombuffer(r["vec"], dtype=np.float32) for r in c.execute("SELECT id, vec FROM vectors WHERE modality='image' AND chunk=0")}
txt = {r["id"]: np.frombuffer(r["vec"], dtype=np.float32) for r in c.execute("SELECT id, vec FROM vectors WHERE modality='text'")}
rows = []
for a, b in itertools.combinations(F, 2):
    A, B = F[a][1], F[b][1]
    j = len(A & B) / max(1, len(A | B)) if A and B else 0
    rows.append((j, float(img[a] @ img[b]) if a in img and b in img else None, float(txt[a] @ txt[b]) if a in txt and b in txt else None, F[a][0][11:40], F[b][0][11:40]))
print("\ntop 6 pairs by text shingle Jaccard:")
for j, ic, tc, x, y in sorted(rows, key=lambda r: -r[0])[:6]: print(f"   J={j:.2f} img={ic if ic is None else round(ic, 3)} txt={tc if tc is None else round(tc, 3)}  {x} | {y}")
print("top 6 pairs by image cosine:")
for j, ic, tc, x, y in sorted([r for r in rows if r[1] is not None], key=lambda r: -r[1])[:6]: print(f"   img={ic:.3f} J={j:.2f} txt={tc:.3f}  {x} | {y}")
ics = [r[1] for r in rows if r[1] is not None]
print(f"image cosine between different documents: median {np.median(ics):.3f}, p95 {np.percentile(ics, 95):.3f}, max {max(ics):.3f}  (n={len(ics)})")
