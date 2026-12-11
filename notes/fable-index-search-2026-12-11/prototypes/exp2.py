import sys
sys.path.insert(0, "/private/tmp/claude-501/s/410700427060/scratchpad")
import exp_search as E
full = {"tok_fix": 1, "ngram_ids": 1, "fold_ids": 1, "image_mode": "photo_only", "soft_kind": 1, "single_needs_bm25": 1}
VAR = [
 ("V0 baseline", {}, True),
 ("B1 score fusion only (image list kept out of the score, as written)", {"score_fusion": 1}, False),
 ("B2 score fusion + tok fix + id n-grams/fold + soft kind, NO new synonyms", {**full, "score_fusion": 1}, True),
 ("B3 = B2 + synonyms (=V8)", {**full, "score_fusion": 1, "syn": 1}, True),
 ("B4 RRF k=10 + tok + ids + soft kind, image list kept, no synonyms", {"tok_fix": 1, "ngram_ids": 1, "fold_ids": 1, "soft_kind": 1, "k": 10}, False),
 ("B5 RRF k=60, image weight 0.2 (was 0.5) + tok + ids + soft kind", {"tok_fix": 1, "ngram_ids": 1, "fold_ids": 1, "soft_kind": 1, "weights": {**E.S.WEIGHTS, "image": 0.2}}, False),
 ("B6 RRF k=10, bm25 weight 1.5, image 0.3 + tok + ids + soft kind", {"tok_fix": 1, "ngram_ids": 1, "fold_ids": 1, "soft_kind": 1, "k": 10, "weights": {**E.S.WEIGHTS, "bm25": 1.5, "image": 0.3}}, False),
]
tot = {}
for name, cfg, verbose in VAR:
    E.reset_syn()
    if cfg.get("syn"): E.add_syn()
    print(f"\n{name}")
    agg = dict(top1=0, prim3=0, any3=0, n=0, c3=0, c5=0, t=0, wrong_single=0, singles=0)
    for sname, sset in (("expat", E.EXPAT), ("plus", E.PLUS), ("lookup", E.LOOKUP)):
        r = E.evaluate(sset, cfg, verbose)
        print(f"  {sname:7s}", r)
        for k in ("top1", "prim3", "any3", "n", "wrong_single", "singles"): agg[k] += r[k]
        a, b = r["cov3"].split("/"); agg["c3"] += int(a); agg["t"] += int(b); agg["c5"] += int(r["cov5"].split("/")[0])
    print(f"  TOTAL top1 {agg['top1']}/{agg['n']}  primary@3 {agg['prim3']}/{agg['n']}  any@3 {agg['any3']}/{agg['n']}  coverage@3 {agg['c3']}/{agg['t']}  coverage@5 {agg['c5']}/{agg['t']}  singles {agg['singles']} (wrong {agg['wrong_single']})")
