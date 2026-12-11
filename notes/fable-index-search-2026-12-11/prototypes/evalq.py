"""Run demo questions through GET /search (and optionally POST /ask) on the scratch brain. Expected sources by file name."""
import json, sys, time, urllib.request, urllib.parse
API = "http://127.0.0.1:8767"
def get(p): return json.load(urllib.request.urlopen(API + p))
def post(p, body):
    r = urllib.request.Request(API + p, data=json.dumps(body).encode(), headers={"content-type": "application/json"})
    return json.load(urllib.request.urlopen(r, timeout=180))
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
sets = {"expat": EXPAT, "plus": PLUS}
which = sys.argv[1]; do_ask = len(sys.argv) > 2 and sys.argv[2] == "ask"; tag = sys.argv[3] if len(sys.argv) > 3 else which
names = {c["name"]: c["id"] for c in get("/items?limit=200")["items"]}
byid = {v: k for k, v in names.items()}
out = []
h1 = h3 = any3 = cov3 = cov5 = 0; tot_exp = 0
for q, exp in sets[which]:
    r = get("/search?" + urllib.parse.urlencode({"q": q, "limit": 10}))
    ids = [c["id"] for c in r["results"]]
    expids = [names.get(n, "?" + n) for n in exp]
    ranks = [ids.index(e) + 1 if e in ids else None for e in expids]
    p1 = ids[:1] and ids[0] in expids
    prim3 = ranks[0] is not None and ranks[0] <= 3
    a3 = any(x is not None and x <= 3 for x in ranks)
    c3 = sum(1 for x in ranks if x is not None and x <= 3); c5 = sum(1 for x in ranks if x is not None and x <= 5)
    h1 += bool(p1); h3 += prim3; any3 += a3; cov3 += c3; cov5 += c5; tot_exp += len(exp)
    rec = {"q": q, "mode": r["mode"], "reason": r["reason"], "parsed": {k: v for k, v in r["parsed"].items() if v}, "took_ms": r["took_ms"],
           "ranks": ranks, "top": [(byid.get(c["id"], c["id"])[:44], round(c["score"], 4), c["why"]) for c in r["results"][:5]]}
    print(f"\nQ: {q}\n  mode={r['mode']} ({r['reason']}) took={r['took_ms']}ms parsed={rec['parsed']}")
    print(f"  expected ranks: {list(zip([e[:36] for e in exp], ranks))}  top1_ok={bool(p1)} primary@3={prim3}")
    for t in rec["top"]:
        print("   ", t)
    if do_ask:
        t0 = time.time()
        a = post("/ask", {"question": q, "max_tokens": 400})
        rec["ask"] = {"answer": a["answer"], "sources": [byid.get(s["id"], s["id"]) for s in a["sources"]], "s": round(time.time() - t0, 1), "tps": a.get("tokens_per_s")}
        print(f"  ASK ({rec['ask']['s']}s, src={[s[:30] for s in rec['ask']['sources']]}):\n    " + a["answer"].replace("\n", "\n    "))
    out.append(rec)
n = len(sets[which])
print(f"\n== {tag}: top1 in expected {h1}/{n}; primary@3 {h3}/{n}; any expected@3 {any3}/{n}; coverage@3 {cov3}/{tot_exp}; coverage@5 {cov5}/{tot_exp}")
json.dump(out, open(f"/private/tmp/claude-501/s/410700427060/scratchpad/eval_{tag}.json", "w"), ensure_ascii=False, indent=1)
