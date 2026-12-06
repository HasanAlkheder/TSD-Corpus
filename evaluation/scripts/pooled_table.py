"""Four-model pooled main table (equal weight per model) on the 267 gold sentences.
Run from evaluation/scripts/:  python3 pooled_table.py
Prints, per condition: coverage, match among detected markers, and copy rate (hard sentences), plus easy-sentence match."""
import ext_analysis as ea
M4 = ["gpt4o", "kimi", "deepseek", "gemini"]
res = {**ea.load("../outputs/main_syr"), **ea.load("../outputs/extension_syr")}
gold = {**ea.g_orig, **ea.g_ext}
mean = lambda xs: 100 * sum(xs) / len(xs)
print(f"{'cond':5} {'hard cov':>9} {'hard match':>11} {'hard copy':>10} {'easy match':>11}")
for c in ea.CONDS:
    h = [ea.metrics(res, gold, m, c, "hard") for m in M4]; e = [ea.metrics(res, gold, m, c, "easy") for m in M4]
    print(f"{c:5} {mean([x['cov'] for x in h]):9.1f} {mean([x['match'] for x in h]):11.1f} {mean([x['copy_hard'] for x in h]):10.1f} {mean([x['match'] for x in e]):11.1f}")
