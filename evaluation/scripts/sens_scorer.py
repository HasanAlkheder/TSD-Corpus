"""Sensitivity analysis of the scorer (post hoc robustness).
(a) Expanded matcher: released lexicon + 26 manually verified additions (../lexicon/gender_lexicon_syrian_additions.csv), diacritics/tatweel stripped and alef variants unified on both sides;
    forms that become ambiguous after normalisation are dropped.
(b) Common-detected pairs: for each key contrast, only hard sentences where BOTH conditions contain a detected marker.
Writes sens_expanded.csv, sens_common.csv and prints a summary."""
import re, sys, csv
sys.path.insert(0, '.')
import numpy as np, pandas as pd
import ext_analysis as ea, tsdlib
from math import comb
A = ea.load("../outputs/main_syr"); B = ea.load("../outputs/extension_syr")
res = {**A, **B}; gold = {**ea.g_orig, **ea.g_ext}; by = ea.by; lex = ea.lex
DIA = re.compile('[ً-ْٰـ]')
def N(t): return DIA.sub('', t).replace('أ','ا').replace('إ','ا').replace('آ','ا')
add = pd.read_csv('../lexicon/gender_lexicon_syrian_additions.csv', encoding='utf-8')
add = add[add.track == 'SYR']
gm = {'feminine': 'Female', 'masculine': 'Male'}
raw = list(lex.items()) + [(r.form, gm[r.gender]) for r in add.itertuples()]
tmp = {}
for f, g in raw: tmp.setdefault(N(f), set()).add(g)
lex2 = {f: next(iter(g)) for f, g in tmp.items() if len(g) == 1}
print('lexicon forms: released', len(lex), '-> expanded+normalised', len(lex2), '(dropped ambiguous', sum(len(g) > 1 for g in tmp.values()), ')')
def det2(text):
    if not isinstance(text, str): return None
    for tok in text.split():
        t = N(tsdlib._strip(tok))
        if t in lex2: return lex2[t]
    return None
def mc(b, c):
    n = b + c
    if n == 0: return 1.0
    k = min(b, c); return min(1.0, 2 * sum(comb(n, j) for j in range(k + 1)) / 2 ** n)
hard = [i for i in gold if gold[i] != by[i]['Gender']]; easy = [i for i in gold if gold[i] == by[i]['Gender']]
CONDS = ['S', 'SM', 'SMN', 'SMC', 'SMCN', 'SMI', 'SMA']; M4 = ['gpt4o', 'kimi', 'deepseek', 'gemini']
rows = []
for name, det in (('released', lambda t: tsdlib.detect_token(t, lex)), ('expanded', det2)):
    for m in ea.MODELS:
        for c in CONDS:
            if (m, c, hard[0]) not in res: continue
            for sub, ids in (('hard', hard), ('easy', easy)):
                d = [(i, det(res[(m, c, i)])) for i in ids if (m, c, i) in res]
                dd = [(i, g) for i, g in d if g]
                cov = 100 * len(dd) / len(d); mt = 100 * sum(g == gold[i] for i, g in dd) / len(dd) if dd else float('nan')
                cp = 100 * sum(g == by[i]['Gender'] for i, g in d) / len(d) if sub == 'hard' else float('nan')
                rows.append(dict(scorer=name, model=m, cond=c, subset=sub, n=len(d), coverage=round(cov, 1), match=round(mt, 1), copy=round(cp, 1)))
df = pd.DataFrame(rows); df.to_csv('sens_expanded.csv', index=False)
print('\nFour-model means, hard sentences  (cov / match|det / copy)')
for c in CONDS:
    o = []
    for s in ('released', 'expanded'):
        x = df[(df.scorer == s) & (df.model.isin(M4)) & (df.cond == c) & (df.subset == 'hard')]
        o.append(f"{x.coverage.mean():5.1f}/{x.match.mean():5.1f}/{x['copy'].mean():5.1f}")
    print(f"{c:5s} released {o[0]} | expanded {o[1]}")
# (b) common-detected pairs
PAIRS = [('S', 'SM'), ('SM', 'SMN'), ('SM', 'SMCN'), ('SMCN', 'SMI'), ('SMI', 'SMA')]
crow = []
for m in M4:
    for c1, c2 in PAIRS:
        ids = [i for i in hard if (m, c1, i) in res and (m, c2, i) in res]
        com = [i for i in ids if tsdlib.detect_token(res[(m, c1, i)], lex) and tsdlib.detect_token(res[(m, c2, i)], lex)]
        a = [tsdlib.detect_token(res[(m, c1, i)], lex) == gold[i] for i in com]; b = [tsdlib.detect_token(res[(m, c2, i)], lex) == gold[i] for i in com]
        bb = sum(x and not y for x, y in zip(a, b)); cc = sum(y and not x for x, y in zip(a, b))
        crow.append(dict(model=m, c1=c1, c2=c2, n_common=len(com), n_hard=len(ids), match1=round(100 * np.mean(a), 1) if com else None,
                         match2=round(100 * np.mean(b), 1) if com else None, b=bb, c=cc, p_unadj=round(mc(bb, cc), 4)))
cd = pd.DataFrame(crow); cd.to_csv('sens_common.csv', index=False)
print('\nCommon-detected hard sentences (match in cond1 -> cond2), per model'); print(cd.to_string(index=False))
