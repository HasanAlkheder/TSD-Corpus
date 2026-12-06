import json,sys,csv
from pathlib import Path
from collections import defaultdict
import tsdlib
corpus=tsdlib.load_corpus("../../TSD-Corpus.csv");by={r["ID"]:r for r in corpus}
lex=tsdlib.load_lexicon("../../gender_lexicon_syrian_arabic.csv")
g_orig=tsdlib.load_gold("../gold/gold_original_234.csv");g_ext=tsdlib.load_gold("../gold/gold_extension_85.csv")
MODELS=["gpt4o","kimi","deepseek","gemini","allam"];CONDS=["S","SM","SMN","SMC","SMCN","SMI","SMA"]
def load(d):
    out={}
    for m in MODELS:
        for c in CONDS:
            p=Path(d)/f"{m}_{c}.jsonl"
            if not p.exists():continue
            for l in p.read_text(encoding="utf-8").splitlines():
                j=json.loads(l);out[(m,c,j["id"])]=j.get("output")
    return out
def metrics(res,gold,m,c,subset):
    ids=[i for i in gold if (m,c,i) in res and (subset=="all" or (subset=="hard")==(gold[i]!=by[i]["Gender"]))]
    n=len(ids);det=right=wrong=copy=0
    for i in ids:
        g=tsdlib.detect_token(res[(m,c,i)],lex)
        if g:
            det+=1;right+=g==gold[i];wrong+=g!=gold[i]
            if g==by[i]["Gender"] and gold[i]!=by[i]["Gender"]:copy+=1
    return dict(n=n,cov=det/n if n else 0,match=right/det if det else float("nan"),right=right/n if n else 0,copy_hard=copy/n if n else 0)
if __name__=="__main__":
    A=load(sys.argv[1]);B=load(sys.argv[2]) if len(sys.argv)>2 else {}
    sets={"orig182":(A,g_orig),"ext85":(B,g_ext)}
    comb={**A,**B};gc={**g_orig,**g_ext}
    sets["combined267"]=(comb,gc)
    w=csv.writer(open("ext_scores.csv","w",newline="",encoding="utf-8"));w.writerow(["set","model","cond","subset","n","coverage","match_among_detected","right_of_n","hard_copy_of_n"])
    for sn,(res,gold) in sets.items():
        if not res:continue
        for m in MODELS:
            for c in CONDS:
                for sub in ("all","hard","easy"):
                    r=metrics(res,gold,m,c,sub)
                    if r["n"]:w.writerow([sn,m,c,sub,r["n"],round(100*r["cov"],1),round(100*r["match"],1) if r["match"]==r["match"] else "",round(100*r["right"],1),round(100*r["copy_hard"],1)])
    print("done")
