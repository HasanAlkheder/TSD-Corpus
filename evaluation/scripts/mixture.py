"""Corpus-level mixture estimate (post hoc). Share of wrong markers among ALL outputs for marker-bearing sentences, as a function of the share h of hard sentences.
wrong_all(c,h) = h*wrong_hard(c) + (1-h)*wrong_easy(c); wrong_hard = copy rate on hard; wrong_easy = detected marker differs from addressee (= speaker, gender is binary).
h estimated from the random audit: 37 hard of 85 marker-bearing sentences outside the original set (Wilson 95% CI). Also: marker-bearing prevalence outside the original set 86-88/150."""
import sys, math, csv
sys.path.insert(0, '.')
import numpy as np
import ext_analysis as ea, tsdlib
A = ea.load("../outputs/main_syr"); B = ea.load("../outputs/extension_syr")
res = {**A, **B}; gold = {**ea.g_orig, **ea.g_ext}; by = ea.by; lex = ea.lex
hard = [i for i in gold if gold[i] != by[i]['Gender']]; easy = [i for i in gold if gold[i] == by[i]['Gender']]
M4 = ['gpt4o', 'kimi', 'deepseek', 'gemini']; CONDS = ['S', 'SM', 'SMN', 'SMC', 'SMCN', 'SMI', 'SMA']
def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h
rows = {}; rrows = {}  # rrows: right-over-all (detected marker equals the addressee, share of all outputs)
for c in CONDS:
    wh = []; we = []; rh = []; re_ = []
    for m in M4:
        ih = [i for i in hard if (m, c, i) in res]; ie = [i for i in easy if (m, c, i) in res]
        wh.append(100 * np.mean([tsdlib.detect_token(res[(m, c, i)], lex) == by[i]['Gender'] for i in ih]))
        we.append(100 * np.mean([(lambda g: g is not None and g != gold[i])(tsdlib.detect_token(res[(m, c, i)], lex)) for i in ie]))
        rh.append(100 * np.mean([tsdlib.detect_token(res[(m, c, i)], lex) == gold[i] for i in ih]))
        re_.append(100 * np.mean([tsdlib.detect_token(res[(m, c, i)], lex) == gold[i] for i in ie]))
    rows[c] = (np.mean(wh), np.mean(we)); rrows[c] = (np.mean(rh), np.mean(re_))
h_aud = 37 / 85; a_lo, a_hi = wilson(37, 85)
# corpus-level mix: 182 gold sentences (95 hard) + marker-bearing share p of the 766 sentences without a lexicon-detected reference marker (audit frame), hard share h among them
p = 87 / 150
def corpus_h(h): return (95 + 766 * p * h) / (182 + 766 * p)
h0 = corpus_h(h_aud); lo = corpus_h(a_lo); hi = corpus_h(a_hi)
out = []
for c in CONDS:
    wh, we = rows[c]
    out.append(dict(cond=c, wrong_hard=round(wh, 1), wrong_easy=round(we, 1), at_h=round(h0 * wh + (1 - h0) * we, 1),
                    at_lo=round(lo * wh + (1 - lo) * we, 1), at_hi=round(hi * wh + (1 - hi) * we, 1),
                    right_hard=round(rrows[c][0], 1), right_easy=round(rrows[c][1], 1),
                    right_at_h=round(h0 * rrows[c][0] + (1 - h0) * rrows[c][1], 1),
                    right_at_lo=round(lo * rrows[c][0] + (1 - lo) * rrows[c][1], 1), right_at_hi=round(hi * rrows[c][0] + (1 - hi) * rrows[c][1], 1)))
def breakeven(a, b):  # h where wrong_all(a)=wrong_all(b)
    (ha, ea_), (hb, eb) = rows[a], rows[b]
    den = (ha - ea_) - (hb - eb)
    return (eb - ea_) / den if abs(den) > 1e-9 else float('nan')
be = {f"{a}_{b}": round(breakeven(a, b), 3) for a, b in [('SMI', 'SMCN'), ('SMI', 'SM'), ('SMI', 'S'), ('SMI', 'SMN'), ('SMCN', 'SM'), ('SMCN', 'S')]}
meta = dict(h=round(h0, 3), h_lo=round(lo, 3), h_hi=round(hi, 3), h_aud=round(h_aud, 3), h_aud_lo=round(a_lo, 3), h_aud_hi=round(a_hi, 3), pm_lo=round(wilson(86, 150)[0], 3), pm_hi=round(wilson(88, 150)[1], 3), pm=round(88 / 150, 3), pm_low=round(86 / 150, 3))
with open('mixture.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
import json; json.dump(dict(breakeven=be, meta=meta), open('mixture_meta.json', 'w'), indent=1)
for o in out: print(o)
print(be); print(meta)
