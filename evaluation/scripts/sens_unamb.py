"""Link-risk analysis: which detected forms could refer to someone other than the addressee?
H (homographic) = masculine past -t forms (also 1st person singular), masculine b-t imperfect (also 3rd feminine), and btiji (2ms/2fs/3fs).
U (unambiguous second-person) = pronouns (inte/ente), feminine past -ti forms, feminine -i imperfect forms except btiji.
Reports: share of detected markers that are H, and the four-model results when only U forms are used (lower bound on coverage/copy)."""
import sys, re
sys.path.insert(0, '.')
import numpy as np, pandas as pd
import ext_analysis as ea, tsdlib
res = {**ea.load("../outputs/main_syr"), **ea.load("../outputs/extension_syr")}; gold = {**ea.g_orig, **ea.g_ext}; by = ea.by; lex = ea.lex
lx = pd.read_csv('../../gender_lexicon_syrian_arabic.csv', encoding='utf-8-sig')
def cls(r):
    if r.category == 'pronoun': return 'U'
    if r.gender == 'feminine' and r.category == 'past_verb': return 'U'
    if r.gender == 'feminine' and r.category == 'present_verb' and r.form != 'بتيجي': return 'U'
    return 'H'
C = {r.form: cls(r) for r in lx.itertuples()}
print('forms: U', sum(v == 'U' for v in C.values()), 'H', sum(v == 'H' for v in C.values()))
lexU = {f: g for f, g in lex.items() if C[f] == 'U'}
M4 = ['gpt4o', 'kimi', 'deepseek', 'gemini']; CONDS = ['S', 'SM', 'SMN', 'SMCN', 'SMI', 'SMA']
hard = [i for i in gold if gold[i] != by[i]['Gender']]; easy = [i for i in gold if gold[i] == by[i]['Gender']]
def first_tok(text, L):
    if not isinstance(text, str): return None
    for tok in text.split():
        t = tsdlib._strip(tok)
        if t in L: return t
    return None
rows = []
for c in CONDS:
    r = dict(cond=c); 
    for name, L in (('all', lex), ('U', lexU)):
        cov, mt, cp = [], [], []
        for m in M4:
            ids = [i for i in hard if (m, c, i) in res]
            toks = [first_tok(res[(m, c, i)], L) for i in ids]
            d = [(t, i) for t, i in zip(toks, ids) if t]
            cov.append(100 * len(d) / len(ids)); mt.append(100 * np.mean([L[t] == gold[i] for t, i in d]) if d else np.nan)
            cp.append(100 * np.mean([(t is not None and L[t] == by[i]['Gender']) for t, i in zip(toks, ids)]))
        r.update({f'cov_{name}': round(np.nanmean(cov), 1), f'match_{name}': round(np.nanmean(mt), 1), f'copy_{name}': round(np.nanmean(cp), 1)})
    # share of detected (all-lexicon) markers on hard sentences that are H, by detected gender
    tot = {'Female': [0, 0], 'Male': [0, 0]}
    for m in M4:
        for i in hard:
            if (m, c, i) not in res: continue
            t = first_tok(res[(m, c, i)], lex)
            if t: tot[lex[t]][0] += 1; tot[lex[t]][1] += (C[t] == 'H')
    r['H_share_F'] = round(100 * tot['Female'][1] / max(tot['Female'][0], 1), 1); r['H_share_M'] = round(100 * tot['Male'][1] / max(tot['Male'][0], 1), 1)
    r['n_det_F'] = tot['Female'][0]; r['n_det_M'] = tot['Male'][0]
    rows.append(r)
d = pd.DataFrame(rows); d.to_csv('sens_unamb.csv', index=False); pd.set_option('display.width', 250); print(d.to_string(index=False))
# reference markers: H share
tot = [0, 0]
for i in gold:
    t = first_tok(by[i]['Syrian_Arabic'], lex)
    if t: tot[0] += 1; tot[1] += (C[t] == 'H')
print('reference markers (gold sentences): H share', round(100 * tot[1] / tot[0], 1), tot)
