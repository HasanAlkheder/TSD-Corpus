"""Cluster-robust re-test of the frozen 140-test family.
Unit of resampling = cluster (block of consecutive sentence IDs, or speaker). Paired differences are summed within cluster;
p = two-sided sign-flip (randomisation) test over cluster sums, 100,000 flips, fixed seed; Holm over the 140 tests.
usage: python3 cluster_stats.py block10|block20|character"""
import sys, csv, random
import numpy as np
sys.path.insert(0, '.')
import ext_analysis as ea, tsdlib
mode = sys.argv[1] if len(sys.argv) > 1 else 'block10'
A = ea.load("../outputs/main_syr"); B = ea.load("../outputs/extension_syr")
res = {**A, **B}; gold = {**ea.g_orig, **ea.g_ext}; by = ea.by; lex = ea.lex
def cluster(i):
    if mode == 'character': return by[i]['Character']
    k = int(mode.replace('block', '')); return (int(i) - 1) // k
def outcome(m, c, i, kind):
    o = res.get((m, c, i))
    g = tsdlib.detect_token(o, lex)
    if kind == "copy": return int(g == by[i]["Gender"] and gold[i] != by[i]["Gender"])
    return int(g == gold[i])
CONTR = [("S","SM"),("SM","SMN"),("SM","SMCN"),("SMN","SMCN"),("SMCN","SMI"),("SMN","SMI"),("SMI","SMA")]
OUT = [("copy","hard"),("right","hard"),("right","easy"),("right","all")]
rng = np.random.default_rng(20261129)
base = {(r['model'], r['c1'], r['c2'], r['outcome'], r['subset']): r for r in csv.DictReader(open('ext_mcnemar_holm.csv'))}
rows = []
for m in ea.MODELS:
    for c1, c2 in CONTR:
        for kind, sub in OUT:
            ids = [i for i in gold if (sub == "all" or (sub == "hard") == (gold[i] != by[i]["Gender"])) and (m,c1,i) in res and (m,c2,i) in res]
            d = {}
            for i in ids:
                d.setdefault(cluster(i), 0); d[cluster(i)] += outcome(m,c2,i,kind) - outcome(m,c1,i,kind)
            v = np.array(list(d.values()), float); obs = abs(v.sum())
            if obs == 0: p = 1.0
            else:
                S = rng.choice([-1., 1.], size=(100000, len(v))) @ v
                p = (1 + (np.abs(S) >= obs - 1e-9).sum()) / (100001)
            # cluster bootstrap CI for mean diff (pp)
            n = len(ids); cl = list(d.keys()); sizes = {}
            for i in ids: sizes[cluster(i)] = sizes.get(cluster(i), 0) + 1
            idx = rng.integers(0, len(cl), size=(5000, len(cl)))
            vv = np.array([d[c] for c in cl], float); ss = np.array([sizes[c] for c in cl], float)
            bs = 100 * vv[idx].sum(1) / ss[idx].sum(1)
            b0 = base[(m, c1, c2, kind, sub)]
            rows.append(dict(model=m, c1=c1, c2=c2, outcome=kind, subset=sub, n=n, clusters=len(cl),
                             diff_pp=round(100*v.sum()/n, 1), ci_lo=round(np.percentile(bs, 2.5), 1), ci_hi=round(np.percentile(bs, 97.5), 1),
                             p_cluster=p, p_holm_mcnemar=float(b0['p_holm'])))
order = sorted(range(len(rows)), key=lambda k: rows[k]['p_cluster']); M = len(rows); mx = 0
for r, k in enumerate(order):
    mx = max(mx, min(1.0, (M - r) * rows[k]['p_cluster'])); rows[k]['p_holm_cluster'] = mx
out = f'cluster_{mode}.csv'
with open(out, 'w', newline='', encoding='utf8') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
sig_m = {k for k, r in enumerate(rows) if r['p_holm_mcnemar'] < 0.05}; sig_c = {k for k, r in enumerate(rows) if r['p_holm_cluster'] < 0.05}
print(mode, 'tests', M, 'clusters(median)', int(np.median([r['clusters'] for r in rows])), '| McNemar sig', len(sig_m), '| cluster sig', len(sig_c),
      '| lost', len(sig_m - sig_c), '| gained', len(sig_c - sig_m))
for k in sorted(sig_m - sig_c): r = rows[k]; print('  lost:', r['model'], r['c1'], '->', r['c2'], r['outcome'], r['subset'], f"diff={r['diff_pp']} [{r['ci_lo']},{r['ci_hi']}] p_holm_cl={r['p_holm_cluster']:.3f} (McN {r['p_holm_mcnemar']:.3g})")
