"""Zero-LLM linking prototype on a copy of the scratch brain: canonical ids (regex + folded), org/person normalisation,
text mentions, hub suppression. Compares against today's `related` (exact facet norm)."""
import json, math, re, sqlite3, sys, itertools, collections
import numpy as np
DB = "/private/tmp/fable-brain/exp/brain/.index/brain.sqlite"
c = sqlite3.connect(DB); c.row_factory = sqlite3.Row
files = {r["id"]: dict(r) for r in c.execute("SELECT id, name, kind, category, doc_date, title, full_text, verticals_json FROM files")}
N = len(files)
def norm(s): return re.sub(r"[^0-9a-z]", "", (s or "").lower())
def fold(n): return n.replace("o", "0").replace("l", "1").replace("i", "1")
UML = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"})
def ntext(s): return re.sub(r"[^0-9a-z]+", " ", (s or "").lower().translate(UML)).strip()

# ---------------------------------------------------------------- 1. reference ids
LABEL = r"(?:Beitragsnummer|Versichertennummer|Kundennummer|Rechnungsnummer|Rechnung\s+Nr\.?|Rechnung|Vertragskonto|Aktenzeichen|Az\.?|Vorgangsnummer|Versicherungsschein|Steuer-ID|Identifikationsnummer(?:\s+lautet)?|Steuernummer|Personalnummer|Auftragsnummer|Unser\s+Zeichen|Ihr\s+Zeichen|INVOICE\s*#|Invoice\s*#|Verwendungszweck|SV-Nummer|Kassenzeichen|Fahrzeug)"
ID = r"([A-Z0-9][A-Za-z0-9./-]*(?:[ ][A-Z0-9][A-Za-z0-9./-]*){0,5})"
AZ = re.compile(r"\b(\d{1,3}\s?[A-Z0O]{1,2}\s?\d{1,5}/\d{2})\b")
IBAN = re.compile(r"\b([A-Z]{2}\d{2}(?:\s?[A-Z0-9]{4}){2,7}(?:\s?[A-Z0-9]{1,4})?)\b")
def good_id(raw):
    n = norm(raw)
    if len(n) < 5 or not re.search(r"\d", n): return None
    if re.fullmatch(r"(19|20)\d\d", n) or re.fullmatch(r"\d{1,2}\.\d{1,2}\.\d{2,4}", raw.strip()): return None
    if re.fullmatch(r"\d{5}", n): return None                      # postcode
    if re.search(r"\d+,\d\d\b", raw): return None                   # amount
    return n
def ids_from_text(text):
    out = {}
    for m in re.finditer(LABEL + r"\s*[:#]?\s*" + ID, text or ""):
        raw = re.split(r"\s{2,}|\n", m.group(1))[0].strip(" .,;")
        # cut trailing words that are not id-like (e.g. "492 718 305 Frau")
        toks = raw.split(" "); keep = []
        for t in toks:
            if re.search(r"\d", t) or (len(t) <= 3 and t.isupper()): keep.append(t)
            else: break
        raw = " ".join(keep)
        n = good_id(raw)
        if n: out[fold(n)] = raw
    for m in AZ.finditer(text or ""):
        out[fold(norm(m.group(1)))] = m.group(1)
    for m in IBAN.finditer(text or ""):
        n = norm(m.group(1))
        if len(n) >= 15: out["iban" + fold(n)] = "IBAN …" + n[-4:].upper()
    return out
def ids_from_llm(refs):
    out = {}
    for r in refs or []:
        raw = r.split(":")[-1].strip() if ":" in r else r
        m = AZ.search(raw)
        if m: out[fold(norm(m.group(1)))] = m.group(1); continue
        raw2 = " ".join(t for t in re.split(r"\s+", raw) if re.search(r"\d", t) or (len(t) <= 3 and t.isupper()))
        n = good_id(raw2 or raw)
        if n and not raw.lower().startswith(("iban", "§")): out[fold(n)] = raw2 or raw
    return out

# ---------------------------------------------------------------- 2. orgs / people
LEGAL = {"gmbh", "ag", "ug", "mbh", "mbb", "kg", "ev", "se", "co", "und", "partner", "the", "der", "die", "das", "fuer", "of", "demo", "fiktiv", "fiktive"}
GENERIC = {"hausverwaltung", "krankenkasse", "kanzlei", "praxis", "service", "bank", "versicherung", "buchhandlung", "labor", "klinik",
           "klinikum", "landgericht", "amt", "buergeramt", "finanzamt", "markt", "software", "recht", "rechtsanwaelte", "berlin", "musterstadt",
           "medizinisches", "versorgungszentrum", "hausarztpraxis", "gehalt", "deutschkurs", "immobilien", "kundenservice", "sachverstaendiger"}
TITLES = {"frau", "herr", "herrn", "mr", "mrs", "ms", "dr", "med", "prof", "dipl", "ing", "ia", "i", "a", "rechtsanwalt", "rechtsanwaeltin", "richterin"}
def org_key(s):
    s = re.sub(r"\([^)]*\)", " ", s or "")
    toks = [t for t in ntext(s).split() if t not in LEGAL and not t.isdigit()]
    return tuple(toks)
def person_key(s):
    if re.search(r"\d", s or ""): return None
    toks = [t for t in ntext(s).split() if t not in TITLES]
    if not toks or toks[-1] in ("user", "speaker", "colleague"): return None
    sur = toks[-1]; ini = toks[0][0] if len(toks) > 1 else ""
    return (sur, ini)
def looks_org(s): return bool(re.search(r"(?i)\b(gmbh|ug|ag|kanzlei|design|labs|versicherung|bank|praxis)\b", s or ""))

ent = collections.defaultdict(lambda: collections.defaultdict(set))   # type -> key -> {file ids}
disp = {}
for fid, f in files.items():
    v = json.loads(f["verticals_json"] or "{}")
    for k, raw in {**ids_from_llm(v.get("reference_ids")), **ids_from_text(f["full_text"])}.items():
        ent["ref"][k].add(fid); disp[("ref", k)] = raw
    orgs = list(v.get("orgs") or []) + ([v["sender"]] if v.get("sender") else []) + [p for p in v.get("people") or [] if looks_org(p)]
    for o in orgs:
        if person_key(o) and re.match(r"(?i)^(dr|prof|herr|frau|mr|mrs)\b", o.strip()):   # "Dr. med. S. Krüger" filed as an org
            continue
        k = org_key(o)
        if k and any(len(t) >= 4 for t in k): ent["org"][k].add(fid); disp[("org", k)] = o
    for p in (v.get("people") or []) + [o for o in orgs if re.match(r"(?i)^(dr|prof|herr|frau|mr|mrs)\b", o.strip())]:
        if looks_org(p): continue
        k = person_key(p)
        if k and len(k[0]) >= 4: ent["person"][k].add(fid); disp[("person", k)] = p

# merge org keys: token-set containment on a distinctive token; STT-tolerant (edit distance 1) for audio sources
def distinctive(k): return {t for t in k if len(t) >= 5 and t not in GENERIC}
def ed1(a, b):
    if abs(len(a) - len(b)) > 1: return False
    if a == b: return True
    i = 0
    while i < min(len(a), len(b)) and a[i] == b[i]: i += 1
    return a[i + 1:] == b[i + 1:] or a[i:] == b[i + 1:] or a[i + 1:] == b[i:]
keys = list(ent["org"]); parent = {k: k for k in keys}
def find(k):
    while parent[k] != k: k = parent[k]
    return k
audio = {fid for fid, f in files.items() if f["kind"] in ("audio", "video")}
for a, b in itertools.combinations(keys, 2):
    da, db = distinctive(a), distinctive(b)
    same = bool(da and db and (da <= set(b) or db <= set(a)))
    if not same and (ent["org"][a] <= audio or ent["org"][b] <= audio):
        same = any(ed1(x, y) for x in da for y in db)
    if same: parent[find(a)] = find(b)
org2 = collections.defaultdict(set)
for k in keys:
    org2[find(k)] |= ent["org"][k]
    if len(" ".join(k)) < len(" ".join(find(k))) or ("org", find(k)) not in disp: pass
ent["org"] = org2
# merge people: same surname, compatible initials
pk = list(ent["person"]); pparent = {k: k for k in pk}
def pfind(k):
    while pparent[k] != k: k = pparent[k]
    return k
for a, b in itertools.combinations(pk, 2):
    if a[0] == b[0] and (a[1] == b[1] or not a[1] or not b[1]): pparent[pfind(a)] = pfind(b)
per2 = collections.defaultdict(set)
for k in pk: per2[pfind(k)] |= ent["person"][k]
ent["person"] = per2

# ---------------------------------------------------------------- 3. mentions in other files' text
texts = {fid: " " + ntext(f["full_text"]) + " " for fid, f in files.items()}
compact = {fid: norm(f["full_text"]) for fid, f in files.items()}
mention = collections.defaultdict(lambda: collections.defaultdict(set))
for k, fs in ent["org"].items():
    for t in distinctive(k):
        for fid in files:
            if fid not in fs and (f" {t} " in texts[fid] or (len(t) >= 8 and t in compact[fid])): mention["org"][k].add(fid)
for k, fs in ent["person"].items():
    for fid in files:
        if fid not in fs and f" {k[0]} " in texts[fid] and len(k[0]) >= 5: mention["person"][k].add(fid)
for k, fs in ent["ref"].items():
    if k.startswith("iban"): continue
    for fid in files:
        if fid not in fs and len(k) >= 6 and k in fold(compact[fid]): mention["ref"][k].add(fid)

# ---------------------------------------------------------------- 4. edges
HUB = max(5, 0.25 * N)
W = {"ref": 3.0, "org": 1.5, "person": 1.5}
edge = collections.defaultdict(float); why = collections.defaultdict(list)
for typ in ("ref", "org", "person"):
    for k, fs in ent[typ].items():
        allf = fs | mention[typ].get(k, set())
        df = len(allf)
        if df < 2 or df > HUB: continue
        idf = math.log(1 + N / df)
        for a, b in itertools.combinations(sorted(allf), 2):
            m = 0.5 if (a not in fs or b not in fs) else 1.0
            if a not in fs and b not in fs: continue          # two mere mentions do not link each other
            edge[(a, b)] += W[typ] * idf * m
            why[(a, b)].append(f"{typ}:{disp.get((typ, k), k)}{'~' if m < 1 else ''}")
vecs = {r["id"]: np.frombuffer(r["vec"], dtype=np.float32) for r in c.execute("SELECT id, vec FROM vectors WHERE modality='text'")}

# ---------------------------------------------------------------- ground truth stories (from the generator scripts)
G = {
 "rundfunk": ["2026-10-05_rundfunkbeitrag_anmeldung.png", "2026-11-10_rundfunkbeitrag_zahlungserinnerung.pdf", "2026-12-09_kontoauszug_november.pdf"],
 "krankenkasse-spree": ["2026-09-25_krankenkasse_mitgliedsbescheinigung.pdf", "2026-12-02_krankenkasse_anforderung_einkommen_foto.jpg"],
 "wohnung-spreeblick": ["2026-09-08_wohnungsgeberbestaetigung_foto.jpg", "2026-10-28_voice_memo_call_with_landlord.m4a", "2026-11-26_hausverwaltung_handwerkertermin.png", "2026-12-09_kontoauszug_november.pdf"],
 "job-nordlicht": ["2026-09-01_arbeitsvertrag_auszug.pdf", "2026-11-30_gehaltsabrechnung_november.pdf", "2026-12-09_kontoauszug_november.pdf"],
 "steuer-id": ["2026-09-22_brief_steuer_id_foto.jpg", "2026-11-30_gehaltsabrechnung_november.pdf"],
 "mustermann": ["2026-11-20_entlassbrief_klinikum_fax.png", "2026-11-28_laborbefund_mustermann.pdf", "2026-12-05_ueberweisung_kardiologie.png", "2026-12-08_brief_krankenkasse_unterlagen.png", "2026-12-10_diktat_hausarzt_mustermann.m4a"],
 "baufix": ["2026-12-09_landgericht_verfuegung.png", "2026-11-25_schreiben_gegenanwalt_roth.pdf", "2026-12-04_akte_baufix_scan_3_seiten.pdf", "2026-12-10_mandantengespraech_schneider.m4a", "2026-12-11_teamrunde_kanzlei.md"],
 "kanzlei-vertraege": ["2026-03-01_mietvertrag_gewerbe_kanzlei.pdf", "2026-04-01_dienstleistungsvertrag_it_support.pdf", "2026-12-11_teamrunde_kanzlei.md"],
 "meyer": ["2026-12-06_rechnung_heizung_meyer.jpg", "2026-12-07_notizzettel_handschrift.png", "2026-12-11_haushalt_todo.md"],
 "netzplus": ["2026-12-03_rechnung_netzplus_internet.pdf", "2026-12-11_haushalt_todo.md"],
}
name2id = {f["name"]: fid for fid, f in files.items()}
truth = set()
for st, names in G.items():
    for a, b in itertools.combinations(sorted(name2id[n] for n in names), 2): truth.add((a, b))

# today's related: exact facet norm on ref/orgs/people, length >= 4
today = set()
for r in c.execute("""SELECT DISTINCT f1.id a, f2.id b FROM facets f1 JOIN facets f2 ON f1.norm=f2.norm AND f2.id<>f1.id
                      WHERE f1.facet IN ('ref','orgs','people') AND length(f1.norm)>=4"""):
    today.add(tuple(sorted((r["a"], r["b"]))))
def pr(pred, label):
    tp = len(pred & truth); print(f"{label:58s} pairs={len(pred):4d}  true pairs found {tp}/{len(truth)}  precision {tp / max(len(pred), 1):.2f}  recall {tp / len(truth):.2f}")
print(f"N={N} files, hub cutoff df>{HUB:.0f}; ground-truth same-matter pairs: {len(truth)}")
pr(today, "today: exact norm on ref/orgs/people")
# today's API also truncates to 6/10 without ranking: how many of a file's related are true?
for T in (1.5, 2.5, 4.0):
    pr({k for k, v in edge.items() if v >= T}, f"prototype: edge score >= {T}")
refonly = {k for k in edge if any(w.startswith("ref:") for w in why[k])}
pr(refonly, "prototype: shared/mentioned reference id only")
print("\nentities kept (df>=2, not hub):")
for typ in ("ref", "org", "person"):
    for k, fs in sorted(ent[typ].items(), key=lambda kv: -len(kv[1] | mention[typ].get(kv[0], set()))):
        allf = fs | mention[typ].get(k, set())
        if len(allf) >= 2:
            tag = " HUB(skipped)" if len(allf) > HUB else ""
            print(f"  {typ:6s} {str(disp.get((typ, k), k))[:38]:38s} files={len(fs)} +mentions={len(allf) - len(fs)}{tag}  -> {sorted(files[x]['name'][11:35] for x in allf)[:8]}")
if "-v" in sys.argv:
    print("\nmissed true pairs at T=1.5:")
    for a, b in sorted(truth - {k for k, v in edge.items() if v >= 1.5}):
        cs = float(vecs[a] @ vecs[b]) if a in vecs and b in vecs else 0
        print(f"   {files[a]['name'][:40]:40s} {files[b]['name'][:40]:40s} score={edge.get((a, b), 0):.2f} cos={cs:.2f}")
    print("\nfalse pairs at T=2.5 (top 15):")
    fp = sorted(((v, k) for k, v in edge.items() if v >= 2.5 and k not in truth), reverse=True)[:15]
    for v, (a, b) in fp: print(f"   {v:.2f} {files[a]['name'][:36]:36s} {files[b]['name'][:36]:36s} {why[(a, b)][:3]}")
    # cosine alone as a linker
    ids = sorted(vecs); pairs = [(float(vecs[a] @ vecs[b]), (a, b)) for a, b in itertools.combinations(ids, 2)]
    for T in (0.80, 0.85, 0.90):
        pr({k for s, k in pairs if s >= T}, f"text-vector cosine >= {T} alone")
    tcos = [s for s, k in pairs if k in truth]; fcos = [s for s, k in pairs if k not in truth]
    print(f"   cosine of true pairs: median {np.median(tcos):.3f} (min {min(tcos):.3f}); other pairs: median {np.median(fcos):.3f}, p95 {np.percentile(fcos, 95):.3f}")
