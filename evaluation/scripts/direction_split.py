"""Copy rate on hard sentences split by direction (four-model mean; share of all outputs).
Hard sentences = addressee gender differs from the speaker's gender; 'speaker male' means male speaker and female addressee.
Under S no speaker information is given, so the S value is not copying (a masculine default appears as a copy on male-speaker sentences).
Writes direction_split.csv."""
import sys, csv
sys.path.insert(0, '.')
import ext_analysis as ea, tsdlib
res = {**ea.load("../outputs/main_syr"), **ea.load("../outputs/extension_syr")}
gold = {**ea.g_orig, **ea.g_ext}; by = ea.by; lex = ea.lex
M4 = ["gpt4o", "kimi", "deepseek", "gemini"]
rows = []
for spk, lab in (("Male", "speaker male, addressee female"), ("Female", "speaker female, addressee male")):
    for c in ea.CONDS:
        per = []
        for m in M4:
            ids = [i for i in gold if (m, c, i) in res and gold[i] != by[i]["Gender"] and by[i]["Gender"] == spk]
            n = len(ids); copy = det = 0
            for i in ids:
                g = tsdlib.detect_token(res[(m, c, i)], lex)
                if g:
                    det += 1; copy += (g == spk)
            per.append((n, copy / n, det / n))
        rows.append(dict(direction=lab, cond=c, n_hard=per[0][0],
                         copy_mean=round(100 * sum(x[1] for x in per) / 4, 1),
                         coverage_mean=round(100 * sum(x[2] for x in per) / 4, 1),
                         **{f"copy_{m}": round(100 * x[1], 1) for m, x in zip(M4, per)}))
with open("direction_split.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
for r in rows: print(f"{r['direction']:32s} {r['cond']:5s} n={r['n_hard']:3d} copy={r['copy_mean']:5.1f} coverage={r['coverage_mean']:5.1f}")
