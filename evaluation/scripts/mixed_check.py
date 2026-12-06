"""How much does the first-match rule matter? Outputs that contain detected forms of BOTH genders ("mixed"), and the effect of alternative resolution rules.
rules: first (used in the paper), last, unanimous (mixed -> unresolved). Tracks: SYR (extended 267 set), MSA (original 182, MSA lexicon)."""
import sys, csv
sys.path.insert(0, '.')
import numpy as np
import ext_analysis as ea, tsdlib
from pathlib import Path
import json
by = ea.by
def tokens_g(text, lex):
    if not isinstance(text, str): return []
    return [lex[t] for t in (tsdlib._strip(x) for x in text.split()) if t in lex]
def pick(gs, rule):
    if not gs: return None
    if rule == 'first': return gs[0]
    if rule == 'last': return gs[-1]
    return gs[0] if len(set(gs)) == 1 else 'MIXED'
def loadd(d, models, conds):
    out = {}
    for m in models:
        for c in conds:
            p = Path(d)/f"{m}_{c}.jsonl"
            if p.exists():
                for l in p.read_text(encoding='utf-8').splitlines():
                    j = json.loads(l); out[(m, c, j['id'])] = j.get('output')
    return out
M4 = ['gpt4o', 'kimi', 'deepseek', 'gemini']; CONDS = ['S', 'SM', 'SMN', 'SMCN', 'SMI', 'SMA']
tracks = {
 'SYR': ({**ea.load("../outputs/main_syr"), **ea.load("../outputs/extension_syr")}, {**ea.g_orig, **ea.g_ext}, ea.lex),
 'MSA': (loadd("../outputs/main_msa", M4, CONDS), ea.g_orig, tsdlib.load_lexicon("../../gender_lexicon_msa.csv")),
}
rows = []
for tr, (res, gold, lex) in tracks.items():
    hard = [i for i in gold if gold[i] != by[i]['Gender']]
    for c in CONDS:
        r = dict(track=tr, cond=c)
        det = mixed = n = 0; vals = {k: [] for k in ('first', 'last', 'unanimous')}
        cov = {k: [] for k in vals}; cp = {k: [] for k in vals}; mt = {k: [] for k in vals}
        for m in M4:
            ids = [i for i in gold if (m, c, i) in res]
            if not ids: continue
            for rule in vals:
                gg = [pick(tokens_g(res[(m, c, i)], lex), rule) for i in ids]
                d = [(g, i) for g, i in zip(gg, ids) if g in ('Female', 'Male')]
                cov[rule].append(100 * len(d) / len(ids))
                mt[rule].append(100 * np.mean([g == gold[i] for g, i in d]) if d else np.nan)
                hid = [(g, i) for g, i in zip(gg, ids) if i in set(hard)]
                cp[rule].append(100 * np.mean([g == by[i]['Gender'] for g, i in hid]) if hid else np.nan)
            allg = [tokens_g(res[(m, c, i)], lex) for i in ids]
            mixed += sum(len(set(g)) > 1 for g in allg); n += len(ids); det += sum(len(g) > 0 for g in allg)
        if n == 0: continue
        r['n'] = n; r['mixed_pct_of_outputs'] = round(100 * mixed / n, 2); r['mixed_pct_of_detected'] = round(100 * mixed / max(det, 1), 2)
        for rule in vals:
            r[f'cov_{rule}'] = round(np.nanmean(cov[rule]), 1); r[f'match_{rule}'] = round(np.nanmean(mt[rule]), 1); r[f'copy_{rule}'] = round(np.nanmean(cp[rule]), 1)
        rows.append(r)
import pandas as pd
d = pd.DataFrame(rows); d.to_csv('mixed_check.csv', index=False)
pd.set_option('display.width', 250); print(d.to_string(index=False))
