#!/usr/bin/env python3
"""
Two-stage pipeline (non-oracle): stage 1 infers the ADDRESSEE's gender from the dialogue context
(Turkish only, so it is run once per model and shared by both tracks); stage 2 translates with the
inferred addressee ("SMI"). If stage 1 answers Unknown, stage 2 falls back to the SMN prompt.
Only the public-subset gold sentences are sent to the APIs.

  python run_twostage.py --dry-run
  python run_twostage.py --track SYR --out results_v2_syr --inf-dir results_inf
  python run_twostage.py --track MSA --out results_v2_msa --inf-dir results_inf
Rerun the same command to retry failures.
"""
import argparse, json, os, sys, time, threading, datetime as dt
import concurrent.futures as cf
from pathlib import Path
import tsdlib, prompts
from run_experiments import MODELS, TEMPERATURE
lock = threading.Lock()

INF_SYSTEM = ("You are an expert in dialogue analysis for dubbing. Decide whether the person being ADDRESSED "
              "in the CURRENT line is female or male, using the dialogue context (names, titles, kinship terms, "
              "vocatives, and who speaks in the following turn). The speaker's own gender does NOT determine the "
              "addressee's gender. Answer with exactly one word: Female, Male, or Unknown.")

def inf_user(rows, i, lookahead):
    r = rows[i]; ctx = rows[max(0, i - 3):i]
    lines = [f"{c['Character']} ({c['Gender']}): {c['Turkish']}" for c in ctx]
    s = "Previous turns:\n" + ("\n".join(lines) if lines else "(none)")
    if lookahead and i + 1 < len(rows):
        n = rows[i + 1]; s += f"\n\nNext turn:\n{n['Character']} ({n['Gender']}): {n['Turkish']}"
    s += f"\n\nCURRENT line:\n{r['Character']} ({r['Gender']}): {r['Turkish']}\n\nWho is the CURRENT line addressed to? Female, Male, or Unknown:"
    return s

def parse(o):
    t = (o or "").strip().lower()
    if t.startswith("female") or ("female" in t and "male" not in t.replace("female", "")): return "Female"
    if t.startswith("male") or "male" in t.replace("female", ""): return "Male"
    return "Unknown"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", default="../../TSD-Corpus.csv")
    ap.add_argument("--gold", default="../gold/gold_original_234.csv")
    ap.add_argument("--track", choices=["SYR", "MSA"], default="SYR")
    ap.add_argument("--out", default="results_v2_syr")
    ap.add_argument("--inf-dir", default="results_inf")
    ap.add_argument("--models", nargs="+", default=list(MODELS))
    ap.add_argument("--lookahead", action="store_true", help="stage 1 also sees the NEXT turn (full dubbing script available)")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    lexf = "../../gender_lexicon_msa.csv" if a.track == "MSA" else "../../gender_lexicon_syrian_arabic.csv"
    prompts.set_track(a.track)
    allrows = tsdlib.load_corpus(a.corpus); lex = tsdlib.load_lexicon(lexf); gold = tsdlib.load_gold(a.gold)
    idx = {r["ID"]: k for k, r in enumerate(allrows)}
    ids = [r["ID"] for r in allrows if r["ID"] in gold]
    tag = "INFL" if a.lookahead else "INF"

    def stage2_msgs(i, g):
        r = allrows[i]; ctx = allrows[max(0, i - 3):i]
        s, u = prompts.build("SMA", r, ctx, lex, g) if g in ("Female", "Male") else prompts.build("SMN", r, ctx, lex)
        return [{"role": "system", "content": s}, {"role": "user", "content": u}]

    if a.dry_run:
        i = idx[ids[5]]
        print("===== STAGE 1 =====\n[system]\n" + INF_SYSTEM + "\n[user]\n" + inf_user(allrows, i, a.lookahead))
        for g in ("Female", "Unknown"):
            print(f"\n===== STAGE 2 (inferred={g}) =====")
            for m in stage2_msgs(i, g): print(f"[{m['role']}]\n{m['content']}\n")
        print(len(ids), "gold sentences;", len(ids) * len(a.models), "stage-1 requests per model set;", len(ids) * len(a.models), "stage-2 requests"); return

    from openai import OpenAI
    clients = {}
    for m in a.models:
        cfg = MODELS[m]; key = os.environ.get(cfg["key_env"])
        if not key: sys.exit(f"missing env var {cfg['key_env']} for {m}")
        clients[m] = OpenAI(api_key=key, base_url=cfg["base_url"])
    inf_dir = Path(a.inf_dir); inf_dir.mkdir(exist_ok=True); out = Path(a.out); out.mkdir(exist_ok=True)

    def call(m, messages):
        last = None
        for attempt in range(6):
            try:
                resp = clients[m].chat.completions.create(model=MODELS[m]["model"], messages=messages,
                                                          temperature=TEMPERATURE, max_tokens=MODELS[m]["max_tokens"])
                return (resp.choices[0].message.content or "").strip()
            except Exception as e:
                last = e; time.sleep(min(60, 2 ** attempt))
        print(f"FAILED: {last}", file=sys.stderr); return None

    def load_done(p):
        d = {}
        if p.exists():
            for line in p.read_text(encoding="utf-8").splitlines():
                j = json.loads(line); d[j["id"]] = j
        return d

    def append(p, rec):
        with lock, open(p, "a", encoding="utf-8") as f: f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    # stage 1
    def s1(job):
        m, rid = job; i = idx[rid]
        o = call(m, [{"role": "system", "content": INF_SYSTEM}, {"role": "user", "content": inf_user(allrows, i, a.lookahead)}])
        if o is None: return False
        append(inf_dir / f"{m}_{tag}.jsonl", dict(id=rid, model=m, output=o, inferred=parse(o), ts=dt.datetime.utcnow().isoformat() + "Z")); return True
    todo = [(m, rid) for m in a.models for rid in ids if rid not in load_done(inf_dir / f"{m}_{tag}.jsonl")]
    print(f"stage 1: {len(todo)} requests"); 
    with cf.ThreadPoolExecutor(a.workers) as ex: print("stage 1 ok:", sum(ex.map(s1, todo)))

    # stage 2
    inf = {m: load_done(inf_dir / f"{m}_{tag}.jsonl") for m in a.models}
    def s2(job):
        m, rid = job; g = inf[m][rid]["inferred"]
        o = call(m, stage2_msgs(idx[rid], g))
        if o is None: return False
        append(out / f"{m}_SMI{'L' if a.lookahead else ''}.jsonl", dict(id=rid, model=m, cond="SMI", inferred=g, output=o, ts=dt.datetime.utcnow().isoformat() + "Z")); return True
    cname = f"SMI{'L' if a.lookahead else ''}"
    todo2 = [(m, rid) for m in a.models for rid in ids if rid in inf[m] and rid not in load_done(out / f"{m}_{cname}.jsonl")]
    print(f"stage 2: {len(todo2)} requests")
    with cf.ThreadPoolExecutor(a.workers) as ex: print("stage 2 ok:", sum(ex.map(s2, todo2)))
    print("finished; rerun the same command to retry any failures")

if __name__ == "__main__":
    main()
