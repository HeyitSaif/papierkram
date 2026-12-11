"""Offline re-ranking experiments on a COPY of the scratch brain. Re-implements search.search() with knobs.
Run: cd papierkram-api && PAPIERKRAM_BRAIN=/private/tmp/fable-brain/exp/brain uv run python <this> """
import json, re, sys, itertools
sys.path.insert(0, ".")
from papierkram import search as S, store, embed
from papierkram.ingest import norm_id

sys.path.insert(0, "/private/tmp/claude-501/s/410700427060/scratchpad")
import importlib.util
EXPAT = [
 ("What do I have to do before Christmas?", ["2026-11-10_rundfunkbeitrag_zahlungserinnerung.pdf","2026-11-26_hausverwaltung_handwerkertermin.png","2026-12-02_krankenkasse_anforderung_einkommen_foto.jpg","2026-12-10_voice_memo_todo_before_christmas.m4a"]),
 ("Did I pay the Rundfunkbeitrag?", ["2026-11-10_rundfunkbeitrag_zahlungserinnerung.pdf","2026-12-09_kontoauszug_november.pdf"]),
 ("What do I need for my Blue Card appointment, and what's missing?", ["2026-10-20_auslaenderbehoerde_einladung_foto.jpg"]),
 ("Why is my net salary lower than my colleague's?", ["2026-11-30_gehaltsabrechnung_november.pdf","2026-09-14_anmeldebestaetigung_buergeramt.pdf"]),
 ("What's my tax ID?", ["2026-09-22_brief_steuer_id_foto.jpg"]),
 ("What can I deduct in my tax return?", ["2026-12-07_rechnung_umzug.pdf","2026-12-05_chat_export_colleague_tips.txt","2026-12-09_kontoauszug_november.pdf"]),
 ("When does my probation end?", ["2026-09-01_arbeitsvertrag_auszug.pdf"]),
 ("What did the landlord say on the phone?", ["2026-10-28_voice_memo_call_with_landlord.m4a"]),
 ('Was heißt "Säumniszuschlag"?', ["2026-11-10_rundfunkbeitrag_zahlungserinnerung.pdf"]),
]
PLUS = [
 ("What do I have to pay in the next two weeks?", ["2026-12-03_rechnung_netzplus_internet.pdf","2026-12-02_mahnung_stadtwerke.png","2026-12-06_rechnung_heizung_meyer.jpg","2026-12-09_invoice_lena_park_design_scan.pdf"]),
 ("Is anything overdue?", ["2026-12-02_mahnung_stadtwerke.png"]),
 ("Did I get the internet bill twice?", ["2026-12-03_rechnung_netzplus_internet.pdf"]),
 ("Which invoices are already paid?", ["2026-11-15_rechnung_buchhandlung_bezahlt.pdf"]),
 ("Show Max Mustermann's timeline.", ["2026-11-20_entlassbrief_klinikum_fax.png","2026-11-28_laborbefund_mustermann.pdf","2026-12-05_ueberweisung_kardiologie.png","2026-12-08_brief_krankenkasse_unterlagen.png","2026-12-10_diktat_hausarzt_mustermann.m4a"]),
 ("Which medication was changed?", ["2026-11-20_entlassbrief_klinikum_fax.png"]),
 ("What does the health insurer need, and by when?", ["2026-12-08_brief_krankenkasse_unterlagen.png"]),
 ("When must we answer the court in 12 O 345/26?", ["2026-12-09_landgericht_verfuegung.png","2026-12-11_teamrunde_kanzlei.md"]),
 ("Who is the witness for the water damage?", ["2026-12-04_akte_baufix_scan_3_seiten.pdf","2026-12-10_mandantengespraech_schneider.m4a"]),
 ("Which contracts can we cancel, and by when?", ["2026-04-01_dienstleistungsvertrag_it_support.pdf","2026-03-01_mietvertrag_gewerbe_kanzlei.pdf"]),
 ("What did Mr Schneider say about paying?", ["2026-12-10_mandantengespraech_schneider.m4a"]),
 ("What is on my sticky note?", ["2026-12-07_notizzettel_handschrift.png"]),
]
# short keyword / id lookups a user or the 4B would type (not the demo sentences): a second, harder-to-overfit set
LOOKUP = [
 ("Beitragsnummer 492 718 305", ["2026-11-10_rundfunkbeitrag_zahlungserinnerung.pdf", "2026-10-05_rundfunkbeitrag_anmeldung.png"]),
 ("12 O 345/26", ["2026-12-09_landgericht_verfuegung.png", "2026-12-11_teamrunde_kanzlei.md", "2026-12-04_akte_baufix_scan_3_seiten.pdf"]),
 ("Aktenzeichen 12 O 345/26 Baufix", ["2026-12-09_landgericht_verfuegung.png", "2026-12-11_teamrunde_kanzlei.md", "2026-12-04_akte_baufix_scan_3_seiten.pdf"]),
 ("payslip", ["2026-11-30_gehaltsabrechnung_november.pdf"]),
 ("church tax", ["2026-11-30_gehaltsabrechnung_november.pdf", "2026-12-05_chat_export_colleague_tips.txt"]),
 ("broadcasting fee reminder", ["2026-11-10_rundfunkbeitrag_zahlungserinnerung.pdf"]),
 ("bank statement", ["2026-12-09_kontoauszug_november.pdf"]),
 ("Miete", ["2026-12-09_kontoauszug_november.pdf", "2026-03-01_mietvertrag_gewerbe_kanzlei.pdf"]),
 ("biometric photo", ["2026-10-20_auslaenderbehoerde_einladung_foto.jpg", "2026-12-10_voice_memo_todo_before_christmas.m4a"]),
 ("employment contract", ["2026-09-01_arbeitsvertrag_auszug.pdf"]),
 ("moving company invoice", ["2026-12-07_rechnung_umzug.pdf"]),
 ("plumber appointment", ["2026-11-26_hausverwaltung_handwerkertermin.png"]),
 ("Versichertennummer", ["2026-09-25_krankenkasse_mitgliedsbescheinigung.pdf", "2026-12-02_krankenkasse_anforderung_einkommen_foto.jpg"]),
 ("Stadtwerke Mahnung", ["2026-12-02_mahnung_stadtwerke.png"]),
 ("Ramipril", ["2026-11-20_entlassbrief_klinikum_fax.png", "2026-11-28_laborbefund_mustermann.pdf", "2026-12-07_notizzettel_handschrift.png"]),
 ("Petra Albers", ["2026-12-04_akte_baufix_scan_3_seiten.pdf", "2026-12-10_mandantengespraech_schneider.m4a"]),
 ("Kündigung IT-Vertrag", ["2026-04-01_dienstleistungsvertrag_it_support.pdf", "2026-12-11_teamrunde_kanzlei.md"]),
 ("car insurance", ["2026-12-01_beitragsrechnung_kfz_versicherung.pdf"]),
 ("train ticket Hamburg", ["2026-12-01_bahnticket_hamburg.png"]),
 ("Lena Park invoice", ["2026-12-09_invoice_lena_park_design_scan.pdf"]),
 ("Steuer-ID", ["2026-09-22_brief_steuer_id_foto.jpg", "2026-11-30_gehaltsabrechnung_november.pdf"]),
 ("Kirchensteuer", ["2026-11-30_gehaltsabrechnung_november.pdf", "2026-12-05_chat_export_colleague_tips.txt"]),
 ("health card photo", ["2026-09-25_krankenkasse_mitgliedsbescheinigung.pdf", "2026-12-02_krankenkasse_anforderung_einkommen_foto.jpg"]),
 ("Nebenkosten", ["2026-10-28_voice_memo_call_with_landlord.m4a", "2026-11-26_hausverwaltung_handwerkertermin.png", "2026-03-01_mietvertrag_gewerbe_kanzlei.pdf"]),
]
EXTRA_SYN = """payslip gehaltsabrechnung|payslip entgeltabrechnung|salary gehalt|salary slip gehaltsabrechnung|wage lohn|net netto|gross brutto|
church tax kirchensteuer|broadcasting fee rundfunkbeitrag|radio fee rundfunkbeitrag|tv licence rundfunkbeitrag|rundfunkbeitrag beitragsservice|
moving umzug|move umzug|relocation umzug|deduct absetzen|deductible absetzbar|tax id identifikationsnummer|tax id steuer-id|
health insurance krankenkasse|health insurer krankenkasse|insurer krankenkasse|insurer versicherung|health insurance krankenversicherung|
court gericht|court landgericht|lawsuit klage|witness zeugin|witness zeuge|hearing verhandlung|case number aktenzeichen|
probation probezeit|notice period kündigungsfrist|cancel kündigung|cancel kündigen|termination kündigung|employment contract arbeitsvertrag|
paid bezahlt|overdue mahnung|overdue überfällig|dunning mahnung|late fee säumniszuschlag|late fee mahngebühr|
medication medikation|medication medikament|drug medikament|referral überweisung|discharge entlassung|discharge letter entlassbrief|lab labor|
sticky note notizzettel|handwritten handschrift|plumber handwerker|plumber klempner|repair reparatur|key schlüssel|
registration anmeldung|residence permit aufenthaltstitel|blue card blaue karte|immigration office ausländerbehörde|passport reisepass|
bank statement kontoauszug|statement kontoauszug|transfer überweisung|direct debit lastschrift|water damage wasserschaden|roof dach|
expert report gutachten|car insurance kfz-versicherung|car kfz|train bahn|internet internet|lease mietvertrag|deposit kaution|
confirmation bestätigung|certificate bescheinigung|membership mitgliedschaft|income einkommen|proof nachweis|fee gebühr"""

def add_syn():
    for pair in EXTRA_SYN.replace("\n", "").split("|"):
        parts = pair.strip().split(" ")
        a, b = " ".join(parts[:-1]), parts[-1]
        if a and a != b:
            S.SYN.setdefault(a, set()).add(b); S.SYN.setdefault(b, set()).add(a)

BASE_SYN = {k: set(v) for k, v in S.SYN.items()}
def reset_syn():
    S.SYN.clear(); S.SYN.update({k: set(v) for k, v in BASE_SYN.items()})

def fold(n):  # OCR confusables for id matching only
    return n.replace("o", "0").replace("l", "1").replace("i", "1")

ALL = {r["id"]: dict(r) for r in store.q("SELECT id, name, kind, category, doc_date, created_at FROM files")}
NAME2ID = {r["name"]: i for i, r in ALL.items()}
REFS = [(r["id"], r["norm"]) for r in store.q("SELECT id, norm FROM facets WHERE facet='ref'")]

def run(q, cfg):
    q0 = q
    if cfg.get("tok_fix"):
        q = re.sub(r"[’`]", "'", q); q = re.sub(r"(\w)'s\b", r"\1", q); q = re.sub(r"\b(\w+)n't\b", r"\1", q)
    parsed = S.parse(q)
    terms = S.expand(parsed["terms"] or S.tokenize(q))
    if cfg.get("tok_fix"):
        terms = [t for t in terms if len(re.sub(r"\W", "", t)) > 1]
    lists, bm25 = {}, {}
    exact = []
    toks = S.tokenize(q)
    cands = [q] + toks
    if cfg.get("ngram_ids"):
        clean = [t.strip(".,;:!?()[]\"'") for t in toks]
        for n in range(2, 6):
            for i in range(len(clean) - n + 1):
                w = clean[i:i + n]
                if any(re.search(r"\d", x) for x in w) and not any(x.lower() in S.STOP for x in w):
                    cands.append(" ".join(w))
    for tok in cands:
        n = norm_id(tok)
        if len(n) >= 6 and re.search(r"\d", n):
            for fid, rn in REFS:
                hit = (rn == n or n in rn)
                if not hit and cfg.get("fold_ids"):
                    hit = fold(n) in fold(rn)
                if hit and fid not in exact:
                    exact.append(fid)
    fq = S.fts_query(terms)
    if cfg.get("star_fix"):
        base = [t.lower() for t in (parsed["terms"] or S.tokenize(q))]
        parts = []
        for t in terms:
            sub = re.findall(r"\w+", t)
            if not sub: continue
            ph = '"' + " ".join(sub) + '"'
            if base and t == base[-1] and len(sub) == 1 and len(sub[0]) >= 3:
                ph += "*"
            parts.append(ph)
        fq = " OR ".join(parts)
    if fq:
        try:
            rows = store.q(f"SELECT id, bm25(files_fts, {cfg.get('bm25_w', S.BM25_W)}) AS s FROM files_fts WHERE files_fts MATCH ? ORDER BY s LIMIT 50", (fq,))
        except Exception as e:
            rows = []
        for r in rows: bm25[r["id"]] = -float(r["s"])
        lists["bm25"] = [r["id"] for r in rows]
    qv = embed.query(q0)
    dense = {}
    for mod in ("text", "chunk", "image", "audio"):
        got = store.VECS.get(mod)
        if not got: continue
        mat, meta = got
        sims = mat @ qv
        best = {}
        for s, m in zip(sims.tolist(), meta):
            if m["id"] not in best or s > best[m["id"]][0]: best[m["id"]] = (s, m)
        dense[mod] = best
        top_s = max((s for s, _ in best.values()), default=0.0)
        fl = cfg.get("floors", S.FLOORS)[mod]; mg = cfg.get("margin", S.MARGIN)
        ranked = sorted(((s, i) for i, (s, _) in best.items() if s >= fl and s >= top_s - mg), reverse=True)[:50]
        L = [i for _, i in ranked]
        if mod == "image" and cfg.get("image_mode") == "photo_only":
            # image vectors only speak when the query asks for a picture, or for real photos (no text layer worth the name)
            L = L if parsed["kind"] == "image" else []
        lists[mod] = L
    ids = set(exact)
    for L in lists.values(): ids.update(L)
    rows = {i: ALL[i] for i in ids}
    soft_kind = cfg.get("soft_kind") and parsed["kind"] and not parsed["pure_filter"] and not parsed["plural"]
    def keep(r, use_kind=True, use_date=True):
        if use_kind and parsed["kind"] and not soft_kind and r["kind"] != parsed["kind"]: return False
        d = r["doc_date"] or (r["created_at"] or "")[:10]
        if use_date and parsed["from"] and d and d < parsed["from"]: return False
        if use_date and parsed["to"] and d and d > parsed["to"]: return False
        return True
    filtered = {i: r for i, r in rows.items() if keep(r)}
    if not filtered and rows:
        filtered = {i: r for i, r in rows.items() if keep(r, False, False)}
    if parsed["soft_category"] and not cfg.get("no_softcat"):
        lists["category"] = [i for i in lists.get("bm25", []) + list(filtered) if filtered.get(i, {}).get("category") == parsed["soft_category"]]
    W = cfg.get("weights", S.WEIGHTS); K = cfg.get("k", S.RRF_K)
    fused = {}
    for name, L in lists.items():
        seen = []
        for i in L:
            if i in filtered and i not in seen: seen.append(i)
        for rank, i in enumerate(seen):
            fused[i] = fused.get(i, 0.0) + W[name] / (K + rank + 1)
    if cfg.get("score_fusion"):
        # score-aware: normalised BM25 (share of the best) + dense margin over the floor, instead of ranks only
        fused = {}
        bmax = max(bm25.values(), default=0) or 1
        for i in filtered:
            sc = 1.0 * (bm25.get(i, 0) / bmax)
            for mod, w in (("text", 1.0), ("chunk", 0.7), ("audio", 0.5)):
                s = dense.get(mod, {}).get(i, (0, None))[0]
                fl = S.FLOORS[mod]
                if i in lists.get(mod, []): sc += w * min(1.0, max(0.0, (s - fl) / 0.15))
            if i in lists.get("category", []): sc += 0.15
            fused[i] = sc
    exact = [i for i in exact if i in filtered]
    for i in exact: fused[i] = fused.get(i, 0.0) + (10.0 if cfg.get("score_fusion") else 1.0)
    order = sorted(fused, key=lambda i: -fused[i])
    # mode (baseline logic, compact)
    def top_dense(mod): return sorted(((s, i) for i, (s, _) in dense.get(mod, {}).items() if i in filtered), reverse=True)
    mode = "many"
    if not order: mode = "none"
    elif exact and (len(exact) == 1 or sum(filtered[i]["kind"] in ("image", "pdf", "text", "email") for i in exact) == 1): mode = "single"
    elif exact: mode = "many"
    elif not parsed["plural"] and not parsed["pure_filter"]:
        b = [i for i in lists.get("bm25", []) if i in filtered]
        td, tc = top_dense("text"), top_dense("chunk")
        textd = sorted({i: max(s for s, j in td + tc if j == i) for _, i in td + tc}.items(), key=lambda kv: -kv[1])
        if len(order) == 1: mode = "single"
        elif b and textd and b[0] == order[0] and textd[0][0] == order[0]:
            lead = textd[0][1] - (textd[1][1] if len(textd) > 1 else 0)
            b2 = bm25.get(b[1], 0) if len(b) > 1 else 0
            if lead >= 0.05 and bm25.get(b[0], 0) >= 1.5 * b2: mode = "single"
        if mode == "many" and len(order) > 1 and fused[order[0]] >= 1.6 * fused[order[1]] and not cfg.get("score_fusion"):
            cos = max([s for s, i in td + tc + top_dense("audio") + top_dense("image") if i == order[0]] or [0])
            if cos >= 0.55 and (not cfg.get("single_needs_bm25") or order[0] in bm25): mode = "single"
    return order, mode, exact

def evaluate(sets, cfg, verbose=False):
    n = h1 = p3 = a3 = c3 = c5 = tot = singles = wrong_single = 0
    mrr = 0.0
    for q, exp in sets:
        order, mode, exact = run(q, cfg)
        e = [NAME2ID[x] for x in exp]
        ranks = [order.index(x) + 1 if x in order else None for x in e]
        n += 1; tot += len(e)
        h1 += bool(order[:1] and order[0] in e)
        p3 += ranks[0] is not None and ranks[0] <= 3
        a3 += any(r and r <= 3 for r in ranks)
        c3 += sum(1 for r in ranks if r and r <= 3); c5 += sum(1 for r in ranks if r and r <= 5)
        best = min([r for r in ranks if r] or [0]); mrr += (1 / best if best else 0)
        if mode == "single":
            singles += 1; wrong_single += not (order[0] in e)
        if verbose: print(f"   {mode:6s} {ranks} {q[:60]}")
    return dict(n=n, top1=h1, prim3=p3, any3=a3, cov3=f"{c3}/{tot}", cov5=f"{c5}/{tot}", mrr=round(mrr / n, 3), singles=singles, wrong_single=wrong_single)

VARIANTS = [
 ("V0 baseline (code today)", {}),
 ("V1 +tokenise fix (possessive 's, 1-char tokens)", {"tok_fix": 1}),
 ("V2 +id n-grams and O/0 fold", {"tok_fix": 1, "ngram_ids": 1, "fold_ids": 1}),
 ("V3 +image list only for image queries", {"tok_fix": 1, "ngram_ids": 1, "fold_ids": 1, "image_mode": "photo_only"}),
 ("V4 +kind word is a soft hint", {"tok_fix": 1, "ngram_ids": 1, "fold_ids": 1, "image_mode": "photo_only", "soft_kind": 1}),
 ("V5 +RRF k=10", {"tok_fix": 1, "ngram_ids": 1, "fold_ids": 1, "image_mode": "photo_only", "soft_kind": 1, "k": 10}),
 ("V6 +single needs a BM25 hit", {"tok_fix": 1, "ngram_ids": 1, "fold_ids": 1, "image_mode": "photo_only", "soft_kind": 1, "k": 10, "single_needs_bm25": 1}),
 ("V7 = V6 + 110 more DE/EN synonym pairs", {"tok_fix": 1, "ngram_ids": 1, "fold_ids": 1, "image_mode": "photo_only", "soft_kind": 1, "k": 10, "single_needs_bm25": 1, "syn": 1}),
 ("V8 = V7 but score-aware fusion instead of RRF", {"tok_fix": 1, "ngram_ids": 1, "fold_ids": 1, "image_mode": "photo_only", "soft_kind": 1, "single_needs_bm25": 1, "syn": 1, "score_fusion": 1}),
 ("A1 only: RRF k=10", {"k": 10}),
 ("A2 only: image list off for text queries", {"image_mode": "photo_only"}),
 ("A3 only: synonyms", {"syn": 1}),
 ("A4 only: id n-grams + fold", {"ngram_ids": 1, "fold_ids": 1}),
]
if __name__ == "__main__":
    verbose = len(sys.argv) > 1
    for name, cfg in VARIANTS:
        reset_syn()
        if cfg.get("syn"): add_syn()
        print(f"\n{name}")
        for sname, sset in (("expat", EXPAT), ("plus", PLUS), ("lookup", LOOKUP)):
            print(f"  {sname:7s}", evaluate(sset, cfg, verbose and name.startswith(("V0", "V7"))))
