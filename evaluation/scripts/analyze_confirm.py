#!/usr/bin/env python3
"""Confirmation analysis: the frozen analysis specification of the paper, applied unchanged to the new sentences.
Scorer: tsdlib.detect_token (whitespace tokens, punctuation stripped, exact lexicon match, first match wins).
Family: 7 contrasts x 4 models (GPT-4o, Kimi, DeepSeek, Gemini) x 4 outcomes = 112 exact two-sided paired McNemar tests, Holm over all 112. Kimi K2 was no longer served at run time, so the family is 7 x 3 x 4 = 84 (deviation, reported);
secondary: four-model mean difference with a sign-flip test (20,000 draws, seed 20261201). ALLaM is not run. Nothing else is tested.
usage (from evaluation/scripts/): python3 analyze_confirm.py --repo ../.. --gold ../gold/gold_confirmation_89.csv --res ../outputs/confirmation/syr --out confirm_out
[--ref-gold ../gold/gold_original_234.csv ../gold/gold_extension_85.csv --ref-res ../outputs/main_syr ../outputs/extension_syr]
(the optional --ref-* options load the earlier 267-sentence results to print the comparison of directions)"""
import argparse, json, csv, itertools
from pathlib import Path
import numpy as np
from scipy.stats import binomtest
import tsdlib
ap = argparse.ArgumentParser()
ap.add_argument("--repo", default="repo"); ap.add_argument("--gold", required=True); ap.add_argument("--res", required=True)
ap.add_argument("--ref-gold", nargs="*", default=[]); ap.add_argument("--ref-res", nargs="*", default=[])
ap.add_argument("--out", default="confirm_out"); a = ap.parse_args()
MODELS = ["gpt4o", "kimi", "deepseek", "gemini"]; CONDS = ["S", "SM", "SMN", "SMC", "SMCN", "SMI", "SMA"]
CONTRASTS = [("S", "SM"), ("SM", "SMN"), ("SM", "SMCN"), ("SMN", "SMCN"), ("SMCN", "SMI"), ("SMN", "SMI"), ("SMI", "SMA")]
OUTC = ["copy_hard", "right_hard", "right_easy", "right_all"]
corpus = tsdlib.load_corpus(f"{a.repo}/TSD-Corpus.csv"); by = {int(r["ID"]): r for r in corpus}
lex = tsdlib.load_lexicon(f"{a.repo}/gender_lexicon_syrian_arabic.csv")
def gold_of(paths):
    g = {}
    for p in paths: g.update({int(k): v for k, v in tsdlib.load_gold(p).items()})
    return g
def load(dirs):
    res = {}
    for d in dirs:
        for m in MODELS:
            for c in CONDS:
                p = Path(d) / f"{m}_{c}.jsonl"
                if p.exists():
                    for l in p.read_text(encoding="utf-8").splitlines():
                        j = json.loads(l)
                        if isinstance(j.get("output"), str): res[(m, c, int(j["id"]))] = j["output"]
    return res
def outcomes(res, gold, m, c, i):
    """per-sentence binary outcomes or None if no output. copy only defined on hard, right_hard/right_easy on their subsets."""
    o = res.get((m, c, i))
    if o is None: return None
    d = tsdlib.detect_token(o, lex); spk = by[i]["Gender"]; hard = gold[i] != spk; r = int(d == gold[i])
    return dict(det=int(d is not None), right=r, wrong=int(d is not None and d != gold[i]), hard=hard, copy=int(hard and d == spk))
def table(res, gold):
    rows = []; ids = sorted(gold)
    for m in MODELS:
        for c in CONDS:
            for sub in ("hard", "easy", "all"):
                O = [outcomes(res, gold, m, c, i) for i in ids if (sub == "all" or (sub == "hard") == (gold[i] != by[i]["Gender"]))]
                O = [x for x in O if x]
                if not O: continue
                n = len(O); det = sum(x["det"] for x in O)
                rows.append(dict(model=m, cond=c, subset=sub, n=n, coverage=100 * det / n, match=100 * sum(x["right"] for x in O) / det if det else float("nan"),
                                 wrong_of_n=100 * sum(x["wrong"] for x in O) / n, copy=100 * sum(x["copy"] for x in O) / n))
    return rows
def means(rows):
    out = {}
    for c in CONDS:
        for sub in ("hard", "easy", "all"):
            R = [r for r in rows if r["cond"] == c and r["subset"] == sub]
            if len(R) == len(MODELS): out[(c, sub)] = {k: float(np.mean([r[k] for r in R])) for k in ("coverage", "match", "wrong_of_n", "copy")} | {"n": R[0]["n"]}
    return out
def vec(res, gold, m, c, name):
    ids = [i for i in sorted(gold) if (m, c, i) in res and (name.endswith("all") or (name.endswith("hard")) == (gold[i] != by[i]["Gender"]))]
    return ids, [outcomes(res, gold, m, c, i) for i in ids]
def val(x, name): return x["copy"] if name == "copy_hard" else x["right"]
def mcnemar(res, gold, m, A, B, name):
    ia, oa = vec(res, gold, m, A, name); ib, ob = vec(res, gold, m, B, name)
    common = sorted(set(ia) & set(ib)); da = dict(zip(ia, oa)); db = dict(zip(ib, ob))
    b = sum(val(da[i], name) == 1 and val(db[i], name) == 0 for i in common); c_ = sum(val(da[i], name) == 0 and val(db[i], name) == 1 for i in common)
    p = 1.0 if b + c_ == 0 else binomtest(min(b, c_), b + c_, 0.5).pvalue
    return dict(model=m, A=A, B=B, outcome=name, n=len(common), only_A=b, only_B=c_, p=p)
def holm(ps):
    order = np.argsort(ps); adj = np.empty(len(ps)); run = 0
    for rank, k in enumerate(order): run = max(run, (len(ps) - rank) * ps[k]); adj[k] = min(1, run)
    return adj
def pooled(res, gold, A, B, name, rng):
    ids = [i for i in sorted(gold) if (name.endswith("all") or (name.endswith("hard")) == (gold[i] != by[i]["Gender"])) and all((m, c, i) in res for m in MODELS for c in (A, B))]
    if not ids: return None
    d = np.array([np.mean([val(outcomes(res, gold, m, A, i), name) - val(outcomes(res, gold, m, B, i), name) for m in MODELS]) for i in ids])
    obs = d.sum(); flips = rng.choice([-1, 1], size=(20000, len(d))); sims = np.abs((flips * d).sum(axis=1))
    return dict(A=A, B=B, outcome=name, n=len(ids), mean_diff_pts=100 * d.mean(), p=float((np.sum(sims >= abs(obs) - 1e-12) + 1) / 20001))
Path(a.out).mkdir(exist_ok=True)
gold = gold_of([a.gold]); res = load([a.res])
MODELS[:] = [m for m in MODELS if any(k[0] == m for k in res)]   # models actually run (Kimi K2 was no longer served at run time)
print('models analysed:', MODELS)
rows = table(res, gold); M = means(rows)
with open(f"{a.out}/confirm_scores.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows([{k: (round(v, 1) if isinstance(v, float) else v) for k, v in r.items()} for r in rows])
tests = [mcnemar(res, gold, m, A, B, o) for (A, B) in CONTRASTS for m in MODELS for o in OUTC]
adj = holm([t["p"] for t in tests])
for t, p in zip(tests, adj): t["p_holm"] = p
with open(f"{a.out}/confirm_tests.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(tests[0]) ); w.writeheader(); w.writerows(tests)
rng = np.random.default_rng(20261201); pl = [x for x in (pooled(res, gold, A, B, o, rng) for (A, B) in CONTRASTS for o in OUTC) if x]
with open(f"{a.out}/confirm_pooled.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(pl[0])); w.writeheader(); w.writerows(pl)
ng = sum(gold[i] != by[i]["Gender"] for i in gold)
print(f"confirmation gold: n={len(gold)} (hard {ng}, easy {len(gold)-ng}); family size {len(tests)}; significant after Holm: {sum(t['p_holm'] < .05 for t in tests)}")
print("four-model means, hard sentences  (coverage / match / copy):")
for c in CONDS:
    if (c, "hard") in M: x = M[(c, "hard")]; print(f"  {c:5s} {x['coverage']:5.1f} / {x['match']:5.1f} / {x['copy']:5.1f}")
print("four-model means, easy sentences  (match / wrong-of-n):")
for c in CONDS:
    if (c, "easy") in M: x = M[(c, "easy")]; print(f"  {c:5s} {x['match']:5.1f} / {x['wrong_of_n']:5.1f}")
# replication of direction: sign of four-model pooled difference in the confirmation set vs the earlier 267 set
if a.ref_gold and a.ref_res:
    rg = gold_of(a.ref_gold); rr = load(a.ref_res); rows_r = table(rr, rg); Mr = means(rows_r)
    print("\ndirection of every frozen contrast (hard copy-rate difference A-B, pts): earlier set | confirmation | same sign?")
    for A, B in CONTRASTS:
        if (A, "hard") in M and (B, "hard") in M and (A, "hard") in Mr and (B, "hard") in Mr:
            d1 = Mr[(A, "hard")]["copy"] - Mr[(B, "hard")]["copy"]; d2 = M[(A, "hard")]["copy"] - M[(B, "hard")]["copy"]
            flag = "n/a (earlier difference under 1 pt: no effect expected)" if abs(d1) < 1 else ("YES" if d1 * d2 > 0 else "NO")
            print(f"  {A}->{B}: {d1:+6.1f} | {d2:+6.1f} | {flag}")
