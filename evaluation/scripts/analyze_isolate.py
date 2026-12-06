"""Isolation experiment (S, SO, LO, SM). Run from evaluation/scripts/:  python3 analyze_isolate.py
Reads outputs/isolation/iso (SO, LO) and outputs/repeats/rep2, rep3 (S, SM). Writes iso_summary.csv and iso_tests.csv."""
import sys, json, math
from pathlib import Path
import numpy as np, pandas as pd, tsdlib
REPO = sys.argv[1] if len(sys.argv) > 1 else "../.."
corpus = tsdlib.load_corpus(f"{REPO}/TSD-Corpus.csv"); by = {r['ID']: r for r in corpus}
lex = tsdlib.load_lexicon(f"{REPO}/gender_lexicon_syrian_arabic.csv"); gold = tsdlib.load_gold("../gold/gold_267.csv")
MODELS = ['gpt4o', 'deepseek', 'gemini', 'geminilite']
def load(d, conds):
    out = {}
    for m in MODELS:
        for c in conds:
            p = Path(d) / f"{m}_{c}.jsonl"
            if p.exists():
                for l in p.read_text(encoding='utf-8').splitlines():
                    j = json.loads(l); out[(m, c, j['id'])] = j.get('output') or ''
    return out
iso = load("../outputs/isolation/iso/syr", ["SO", "LO"]); r2 = load("../outputs/repeats/rep2/syr", ["S", "SM"]); r3 = load("../outputs/repeats/rep3/syr", ["S", "SM"])
lite = load("../outputs/isolation/iso_lite/syr", ["S", "SM", "SO", "LO"])           # Gemini 2.5 Flash-Lite: all four conditions run together in the same batch
iso.update({k: v for k, v in lite.items() if k[1] in ("SO", "LO")}); r2.update({k: v for k, v in lite.items() if k[1] in ("S", "SM")}); r3.update({k: v for k, v in lite.items() if k[1] in ("S", "SM")})
M3 = [m for m in MODELS if all((m, c, i) in iso for c in ('SO', 'LO') for i in gold)]
print('models with complete SO/LO:', M3)
ids = sorted(gold, key=int); hard = [i for i in ids if gold[i] != by[i]['Gender']]; easy = [i for i in ids if gold[i] == by[i]['Gender']]
for m in M3:
    for c in ("SO", "LO"): assert all((m, c, i) in iso for i in ids), f"missing {m} {c}"
def pick(c, base): return iso if c in ("SO", "LO") else base
def st(c, base, m, i): return tsdlib.detect_token(pick(c, base)[(m, c, i)], lex)
def metr(c, base, m, sub, kind):
    g = [(st(c, base, m, i), i) for i in sub]
    if kind == 'cov': return 100 * np.mean([x is not None for x, _ in g])
    if kind == 'copy': return 100 * np.mean([x == by[i]['Gender'] for x, i in g])
    d = [(x, i) for x, i in g if x]; return 100 * np.mean([x == gold[i] for x, i in d]) if d else float('nan')
rows = []
for c in ("S", "SO", "LO", "SM"):
    for m in M3 + ['mean']:
        ms = M3 if m == 'mean' else [m]
        rows.append(dict(cond=c, model=m, copy_hard=np.mean([metr(c, r2, x, hard, 'copy') for x in ms]), cov_hard=np.mean([metr(c, r2, x, hard, 'cov') for x in ms]),
                         match_hard=np.mean([metr(c, r2, x, hard, 'match') for x in ms]), match_easy=np.mean([metr(c, r2, x, easy, 'match') for x in ms]),
                         copy_hard_run3=np.mean([metr(c, r3, x, hard, 'copy') for x in ms])))
S = pd.DataFrame(rows).round(1); S.to_csv("iso_summary.csv", index=False); print(S.to_string(index=False))
def mcnemar(b, c):
    n = b + c
    if n == 0: return 1.0
    k = min(b, c); return min(1.0, 2 * sum(math.comb(n, j) for j in range(k + 1)) / 2 ** n)
T = []
for base_name, base in (("run2", r2), ("run3", r3)):
    for a, b in (("SO", "S"), ("LO", "S"), ("SM", "SO"), ("SM", "LO")):
        for m in M3:
            xa = {i: st(a, base, m, i) == by[i]['Gender'] for i in hard}; xb = {i: st(b, base, m, i) == by[i]['Gender'] for i in hard}
            n10 = sum(xa[i] and not xb[i] for i in hard); n01 = sum(xb[i] and not xa[i] for i in hard)
            T.append(dict(baseline=base_name, contrast=f"{a} vs {b}", model=m, diff=round(100 * (np.mean(list(xa.values())) - np.mean(list(xb.values()))), 1), a_only=n10, b_only=n01, p=mcnemar(n10, n01)))
T = pd.DataFrame(T)
for bn, g in T.groupby("baseline"):                                   # Holm over the 12 tests of each baseline
    order = g.p.sort_values().index.tolist(); k = len(order); run = 0
    for r, ix in enumerate(order):
        run = max(run, min(1.0, (k - r) * T.loc[ix, "p"])); T.loc[ix, "p_holm"] = run
T["p"] = T.p.round(4); T["p_holm"] = T.p_holm.round(4); T.to_csv("iso_tests.csv", index=False); print(); print(T.to_string(index=False))
long_ = {(m, c): sum(len(iso[(m, c, i)]) > 300 for i in ids) for m in M3 for c in ("SO", "LO")}; print("\noutputs longer than 300 characters:", long_)
