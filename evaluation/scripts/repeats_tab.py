"""Stability across three identical runs (Nov run 1; 1 Dec repeats 2 and 3), status changes between identical runs vs between conditions, and the MM minimal-prompt control (1 Dec).
Three models (GPT-4o, DeepSeek Flash, Gemini 2.5 Flash; Kimi K2 no longer served), 267 gold sentences, final scorer. Run from rerun/. Writes repeats_tab.csv, repeats_mm.csv, repeats_meta.json."""
import sys, json, itertools
from pathlib import Path
sys.path.insert(0, '.')
import numpy as np, pandas as pd, tsdlib
corpus = tsdlib.load_corpus("../../TSD-Corpus.csv"); by = {r['ID']: r for r in corpus}
lex = tsdlib.load_lexicon("../../gender_lexicon_syrian_arabic.csv"); gold = tsdlib.load_gold("../gold/gold_267.csv")
M3 = ['gpt4o', 'deepseek', 'gemini']; C5 = ['S', 'SM', 'SMN', 'SMCN', 'SMI']
def load(dirs):
    out = {}
    for d in dirs:
        for m in M3:
            for c in C5 + ['MM']:
                p = Path(d) / f"{m}_{c}.jsonl"
                if p.exists():
                    for l in p.read_text(encoding='utf-8').splitlines():
                        j = json.loads(l); out[(m, c, j['id'])] = j.get('output')
    return out
runs = [load(["../outputs/main_syr", "../outputs/extension_syr"]), load(["../outputs/repeats/rep2/syr"]), load(["../outputs/repeats/rep3/syr"])]
import re
_ar = re.compile(r'[\u0600-\u06FF]')
def first_translation(t):
    """Gemini answers the minimal prompt with several options and explanations. Score its first Arabic bold/quoted line (option 1); fallback: the whole text."""
    for ln in (t or '').splitlines():
        s_ = ln.strip()
        if _ar.search(s_) and (s_.startswith('>') or s_.startswith('**')) and not s_.startswith('*   '):
            s_ = re.sub(r'[*>#]', '', s_); s_ = re.sub(r'\(.*?\)', '', s_); return s_.strip()
    return t
mm_full = load(["../outputs/repeats/mm"])
mm = {k: (first_translation(v) if k[0] == 'gemini' else v) for k, v in mm_full.items()}
n_extracted = sum(1 for k in mm if k[0] == 'gemini' and mm[k] != mm_full[k])
ids = sorted(gold, key=int); hard = [i for i in ids if gold[i] != by[i]['Gender']]; easy = [i for i in ids if gold[i] == by[i]['Gender']]
for r in runs: assert all((m, c, i) in r for m in M3 for c in C5 for i in ids), "run incomplete"
def st(res, m, c, i): return tsdlib.detect_token(res[(m, c, i)], lex)          # Female / Male / None
def metr(res, m, c, sub, kind):
    g = [(st(res, m, c, i), i) for i in sub]
    if kind == 'cov': return 100 * np.mean([x is not None for x, _ in g])
    if kind == 'copy': return 100 * np.mean([x == by[i]['Gender'] for x, i in g])
    d = [(x, i) for x, i in g if x]; return 100 * np.mean([x == gold[i] for x, i in d]) if d else float('nan')
rows = []
for c in C5:
    for kind, sub, lab in (('copy', hard, 'copy_hard'), ('match', hard, 'match_hard'), ('cov', hard, 'cov_hard'), ('match', easy, 'match_easy')):
        v = [np.mean([metr(r, m, c, sub, kind) for m in M3]) for r in runs]
        rows.append(dict(cond=c, measure=lab, run1=v[0], run2=v[1], run3=v[2], mean=np.mean(v), sd=np.std(v, ddof=1), rng=max(v) - min(v)))
# status changes between identical runs (all 267 sentences, status in {Female, Male, none}), mean over model and run pairs
flip_within = {c: 100 * np.mean([np.mean([st(runs[a], m, c, i) != st(runs[b], m, c, i) for i in ids]) for m in M3 for a, b in itertools.combinations(range(3), 2)]) for c in C5}
flip_between = {f"{a}_{b}": 100 * np.mean([np.mean([st(r, m, a, i) != st(r, m, b, i) for i in ids]) for m in M3 for r in runs]) for a, b in (('S', 'SM'), ('SM', 'SMN'), ('SMN', 'SMCN'), ('SMCN', 'SMI'))}
KEY = [('S', 'SM', 'copy', +1), ('SM', 'SMN', 'copy', -1), ('SM', 'SMCN', 'copy', -1), ('SMCN', 'SMI', 'copy', -1), ('SMCN', 'SMI', 'match', +1)]
ok = tot = 0
for c1, c2, kind, s in KEY:
    for r in runs:
        for m in M3:
            d = metr(r, m, c2, hard, kind) - metr(r, m, c1, hard, kind)
            if d == d: tot += 1; ok += int(np.sign(d) == s)
pd.DataFrame(rows).round(2).to_csv("repeats_tab.csv", index=False)
mmrows = []
for m in M3:
    mmrows.append(dict(model=m, mm_cov=metr(mm, m, 'MM', hard, 'cov'), mm_match=metr(mm, m, 'MM', hard, 'match'), mm_copy=metr(mm, m, 'MM', hard, 'copy'),
                       s_copy=metr(runs[0], m, 'S', hard, 'copy'), sm_copy=metr(runs[0], m, 'SM', hard, 'copy'), sm_match=metr(runs[0], m, 'SM', hard, 'match'), mm_full_cov=metr(mm_full, m, 'MM', hard, 'cov'), mm_full_match=metr(mm_full, m, 'MM', hard, 'match'), mm_full_copy=metr(mm_full, m, 'MM', hard, 'copy'), mm_easy_match=metr(mm, m, 'MM', easy, 'match'), sm_easy_match=metr(runs[0], m, 'SM', easy, 'match')))
pd.DataFrame(mmrows).round(1).to_csv("repeats_mm.csv", index=False)
trunc = sum(1 for d in ("../outputs/repeats/rep2/syr", "../outputs/repeats/rep3/syr", "../outputs/repeats/mm") for f in Path(d).glob("*.jsonl") for l in f.read_text(encoding='utf-8').splitlines() if json.loads(l).get('finish') == 'length')
d = pd.DataFrame(rows)
meta = dict(n=len(ids), n_hard=len(hard), n_easy=len(easy), sd_max_hard=float(d[d.measure.isin(['copy_hard', 'match_hard', 'cov_hard'])].sd.max()), sd_max_all=float(d.sd.max()),
            range_max_hard=float(d[d.measure.isin(['copy_hard', 'match_hard', 'cov_hard'])].rng.max()), sign_ok=int(ok), sign_tot=int(tot), truncated=int(trunc),
            flip_within_min=min(flip_within.values()), flip_within_max=max(flip_within.values()), flip_between=flip_between, flip_within=flip_within, mm_gemini_extracted=int(n_extracted), mm_long_outputs={m: int(sum(1 for i in ids if len(mm_full[(m,'MM',i)] or '')>300)) for m in M3})
json.dump(meta, open("repeats_meta.json", "w"), indent=1); print(json.dumps(meta, indent=1)); print(pd.DataFrame(mmrows).round(1).to_string())
