import sys,csv,itertools
from math import comb
sys.path.insert(0,'.')
import ext_analysis as ea, tsdlib
A=ea.load("../outputs/main_syr");B=ea.load("../outputs/extension_syr")
res={**A,**B};gold={**ea.g_orig,**ea.g_ext};by=ea.by;lex=ea.lex
def outcome(m,c,i,kind):
    o=res.get((m,c,i))
    if o is None:return None
    g=tsdlib.detect_token(o,lex)
    if kind=="copy":return int(g==by[i]["Gender"] and gold[i]!=by[i]["Gender"])
    return int(g==gold[i])
def mcnemar(b,c):
    n=b+c
    if n==0:return 1.0
    k=min(b,c);p=sum(comb(n,j) for j in range(0,k+1))/2**n*2
    return min(1.0,p)
CONTR=[("S","SM"),("SM","SMN"),("SM","SMCN"),("SMN","SMCN"),("SMCN","SMI"),("SMN","SMI"),("SMI","SMA")]
OUT=[("copy","hard"),("right","hard"),("right","easy"),("right","all")]
MODELS=ea.MODELS
rows=[]
for m in MODELS:
    for c1,c2 in CONTR:
        for kind,sub in OUT:
            ids=[i for i in gold if (sub=="all" or (sub=="hard")==(gold[i]!=by[i]["Gender"]))]
            ids=[i for i in ids if (m,c1,i) in res and (m,c2,i) in res]
            b=c=0;s1=s2=0
            for i in ids:
                x=outcome(m,c1,i,kind);y=outcome(m,c2,i,kind);s1+=x;s2+=y
                if x==1 and y==0:b+=1
                if x==0 and y==1:c+=1
            rows.append(dict(model=m,c1=c1,c2=c2,outcome=kind,subset=sub,n=len(ids),rate1=round(100*s1/len(ids),1),rate2=round(100*s2/len(ids),1),b=b,c=c,p=mcnemar(b,c)))
# Holm
order=sorted(range(len(rows)),key=lambda k:rows[k]["p"]);mx=0;M=len(rows)
for r,k in enumerate(order):
    adj=min(1.0,(M-r)*rows[k]["p"]);mx=max(mx,adj);rows[k]["p_holm"]=mx
with open("ext_mcnemar_holm.csv","w",newline="",encoding="utf-8") as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0].keys()));w.writeheader();w.writerows(rows)
print("tests:",M,"significant after Holm (<0.05):",sum(r["p_holm"]<0.05 for r in rows))
def show(c1,c2,kind,sub):
    print(f"\n{c1}->{c2} [{kind},{sub}]")
    for r in rows:
        if r["c1"]==c1 and r["c2"]==c2 and r["outcome"]==kind and r["subset"]==sub:
            print(" ",r["model"].ljust(9),f"{r['rate1']:>5} -> {r['rate2']:>5}  b={r['b']} c={r['c']}  p_holm={r['p_holm']:.4g}",("*" if r["p_holm"]<0.05 else ""))
show("S","SM","copy","hard");show("SM","SMN","copy","hard");show("SMN","SMCN","copy","hard")
show("SMCN","SMI","right","hard");show("SMCN","SMI","right","easy");show("SMCN","SMI","right","all");show("SMI","SMA","right","hard")
