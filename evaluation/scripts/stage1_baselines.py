"""Stage-1 addressee inference (SMI): accuracy of the four main models and of two baselines that use no model.
Baselines: 'always opposite' (the gender opposite to the speaker's) and 'previous other speaker' (gender of the most
recent turn within the three previous turns whose character differs from the current one; Unknown if there is none).
Also reports the share of Female/Male answers that are opposite to the speaker's gender (four-model pool).
Run from this directory after unzipping outputs.zip. Writes stage1_baselines.csv."""
import csv, json, os
import ext_analysis as ea
G = {**ea.g_orig, **ea.g_ext}; by = ea.by
rows = ea.corpus; idx = {r["ID"]: k for k, r in enumerate(rows)}
spk = {i: by[i]["Gender"] for i in G}
hard = {i for i in G if G[i] != spk[i]}; easy = set(G) - hard
opp = {"Female": "Male", "Male": "Female"}
M4 = ["gpt4o", "kimi", "deepseek", "gemini"]

def prev_other(i, window=3):
    k = idx[i]; cur = rows[k]["Character"]
    for j in range(k - 1, max(-1, k - window - 1), -1):
        if rows[j]["Character"] != cur: return rows[j]["Gender"]
    return "Unknown"

preds = {"always opposite": {i: opp[spk[i]] for i in G},
         "previous other speaker": {i: prev_other(i) for i in G}}
for m in M4 + ["allam"]:
    p = {}
    for d in ("inference_stage1_main", "inference_stage1_extension"):
        f = f"../outputs/{d}/{m}_INF.jsonl"
        if os.path.exists(f):
            for l in open(f, encoding="utf-8"):
                r = json.loads(l); p[str(r["id"])] = r["inferred"]
    preds[m] = p

out = []
for name, p in preds.items():
    for lab, ids in (("all", set(G)), ("hard", hard), ("easy", easy)):
        ids = [i for i in ids if i in p]; n = len(ids)
        ans = [i for i in ids if p[i] in ("Female", "Male")]; ok = sum(p[i] == G[i] for i in ids)
        out.append(dict(method=name, subset=lab, n=n, correct=ok, answered=len(ans),
                        acc=round(100 * ok / n, 1), answered_share=round(100 * len(ans) / n, 1),
                        acc_given_answered=round(100 * sum(p[i] == G[i] for i in ans) / len(ans), 1) if ans else ""))
for lab in ("all", "hard", "easy"):
    sel = [o for o in out if o["subset"] == lab and o["method"] in M4]
    out.append(dict(method="four-model mean", subset=lab, n=sel[0]["n"], acc=round(sum(o["acc"] for o in sel) / 4, 1)))
ans = opp_n = 0
for m in M4:
    for i in G:
        v = preds[m].get(i)
        if v in ("Female", "Male"): ans += 1; opp_n += (v == opp[spk[i]])
out.append(dict(method="four-model pool: Female/Male answers opposite to speaker", subset="all", n=ans,
                correct=opp_n, acc=round(100 * opp_n / ans, 1)))
out.append(dict(method="share of sentences whose addressee is opposite to speaker (hard)", subset="all", n=len(G),
                correct=len(hard), acc=round(100 * len(hard) / len(G), 1)))
with open("stage1_baselines.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["method", "subset", "n", "correct", "answered", "acc", "answered_share", "acc_given_answered"])
    w.writeheader(); w.writerows(out)
for o in out: print(o)
