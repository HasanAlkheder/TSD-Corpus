"""chrF++ (SacreBLEU, word order 2) of the Syrian Arabic outputs against the Syrian reference on the 267 gold sentences
(main and extension runs), four main models x seven conditions. Descriptive only; no gender labels are used.
Run from this directory after unzipping outputs.zip. Writes chrf_gold.csv."""
import csv, json, os
from sacrebleu.metrics import CHRF
import ext_analysis as ea
by = ea.by
M4 = ["gpt4o", "kimi", "deepseek", "gemini"]; CONDS = ea.CONDS
chrf = CHRF(word_order=2)
def load(m, c):
    d = {}
    for sub in ("main_syr", "extension_syr"):
        f = f"../outputs/{sub}/{m}_{c}.jsonl"
        if os.path.exists(f):
            for l in open(f, encoding="utf-8"):
                r = json.loads(l); d[str(r["id"])] = (r["output"] or "").strip()
    return d
rows = []
for c in CONDS:
    sc = []
    for m in M4:
        d = load(m, c); ids = sorted(d)
        s = chrf.corpus_score([d[i] for i in ids], [[by[i]["Syrian_Arabic"] for i in ids]]).score
        sc.append(s); rows.append(dict(cond=c, model=m, n=len(ids), chrf_pp=round(s, 2)))
    rows.append(dict(cond=c, model="four-model mean", n="", chrf_pp=round(sum(sc) / 4, 2)))
with open("chrf_gold.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["cond", "model", "n", "chrf_pp"]); w.writeheader(); w.writerows(rows)
for r in rows: print(r)
