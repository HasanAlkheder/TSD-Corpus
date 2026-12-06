#!/usr/bin/env python3
"""
Re-run TR->SYR experiments: 5 models x {S, SM, SMC} on all 1000 sentences, plus SMA (oracle
addressee) on the sentences whose professional reference contains a gender marker.
Resumable (JSONL per model/condition), logged, and writes a run manifest.

  pip install openai
  export OPENAI_API_KEY=... GEMINI_API_KEY=... OPENROUTER_API_KEY=... TOGETHER_API_KEY=... GROQ_API_KEY=...
  python run_experiments.py --dry-run                      # print prompts, no API calls
  python run_experiments.py --models gpt4o --limit 20      # small smoke test
  python run_experiments.py                                # everything
"""
import argparse, json, os, platform, sys, threading, time, datetime as dt
import concurrent.futures as cf
from pathlib import Path
import tsdlib, prompts

MODELS = {
    "gpt4o":    dict(base_url="https://openrouter.ai/api/v1", key_env="OPENROUTER_API_KEY", model="openai/gpt-4o", max_tokens=150),
    "gemini":   dict(base_url="https://openrouter.ai/api/v1", key_env="OPENROUTER_API_KEY", model="google/gemini-2.5-flash", max_tokens=1024),
    "kimi":     dict(base_url="https://openrouter.ai/api/v1", key_env="OPENROUTER_API_KEY", model="moonshotai/kimi-k2", max_tokens=1024),
    "deepseek": dict(base_url="https://api.deepseek.com", key_env="DEEPSEEK_API_KEY", model="deepseek-chat", max_tokens=1024),
    "allam":    dict(base_url="https://api.groq.com/openai/v1", key_env="GROQ_API_KEY", model="allam-2-7b", max_tokens=512),
}
TEMPERATURE = 0.3
lock = threading.Lock()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", default="../../TSD-Corpus.csv")
    ap.add_argument("--lexicon", default="../../gender_lexicon_syrian_arabic.csv")
    ap.add_argument("--out", default="results")
    ap.add_argument("--models", nargs="+", default=list(MODELS))
    ap.add_argument("--conds", nargs="+", default=["S", "SM", "SMC", "SMA"])
    ap.add_argument("--limit", type=int, default=0, help="only first N sentences (smoke test)")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--track", choices=["SYR","MSA"], default="SYR")
    ap.add_argument("--gold", default="../gold/gold_original_234.csv", help="consensus addressee gold (ID,referent)")
    ap.add_argument("--subset-only", action="store_true", help="run only the consensus-gold sentences (matched subset)")
    a = ap.parse_args()

    if a.track == "MSA" and a.lexicon.endswith("syrian_arabic.csv"): a.lexicon = "../../gender_lexicon_msa.csv"
    prompts.set_track(a.track)
    rows = tsdlib.load_corpus(a.corpus); lex = tsdlib.load_lexicon(a.lexicon)
    gold = tsdlib.load_gold(a.gold)
    allrows = rows; pos = {r["ID"]: k for k, r in enumerate(allrows)}   # context ALWAYS comes from the full corpus order
    if a.subset_only: rows = [r for r in rows if r["ID"] in gold]
    if a.limit: rows = rows[:a.limit]
    out = Path(a.out); out.mkdir(exist_ok=True)

    jobs = []   # (model, cond, idx)
    for m in a.models:
        for c in a.conds:
            for i, r in enumerate(rows):
                if c == "SMA" and r["ID"] not in gold: continue
                jobs.append((m, c, i))
    print(f"{len(jobs)} requests planned")

    def messages(cond, i):
        r = rows[i]; k = pos[r["ID"]]; ctx = allrows[max(0, k - 3):k]
        addr = gold.get(r["ID"]) if cond == "SMA" else None
        s, u = prompts.build(cond, r, ctx, lex, addr)
        return ([{"role": "system", "content": s}] if s else []) + [{"role": "user", "content": u}]

    if a.dry_run:
        for c in a.conds:
            i = next((k for k, r in enumerate(rows) if c != "SMA" or r["ID"] in gold), 0)
            print(f"\n===== {c} (sentence ID {rows[i]['ID']}) =====")
            for msg in messages(c, i): print(f"[{msg['role']}]\n{msg['content']}\n")
        return

    from openai import OpenAI
    clients = {}
    for m in a.models:
        cfg = MODELS[m]; key = os.environ.get(cfg["key_env"])
        if not key: sys.exit(f"missing env var {cfg['key_env']} for {m}")
        clients[m] = OpenAI(api_key=key, base_url=cfg["base_url"])

    manifest = dict(started=dt.datetime.utcnow().isoformat() + "Z", python=platform.python_version(),
                    temperature=TEMPERATURE, models={m: MODELS[m] for m in a.models},
                    conditions=a.conds, n_sentences=len(rows), prompts_file="prompts.py")
    (out / "run_manifest.json").write_text(json.dumps(manifest, indent=2))

    done = set()
    for m in a.models:
        for c in a.conds:
            p = out / f"{m}_{c}.jsonl"
            if p.exists():
                for line in p.read_text(encoding="utf-8").splitlines():
                    d = json.loads(line); done.add((m, c, d["id"]))
    todo = [(m, c, i) for (m, c, i) in jobs if (m, c, rows[i]["ID"]) not in done]
    print(f"{len(done)} already done, {len(todo)} to run")

    def run(job):
        m, c, i = job; cfg = MODELS[m]
        for attempt in range(6):
            try:
                resp = clients[m].chat.completions.create(
                    model=cfg["model"], messages=messages(c, i),
                    temperature=TEMPERATURE, max_tokens=cfg["max_tokens"])
                ch = resp.choices[0]
                rec = dict(id=rows[i]["ID"], model=m, cond=c, output=(ch.message.content or "").strip(),
                           finish=ch.finish_reason, model_returned=getattr(resp, "model", None),
                           ts=dt.datetime.utcnow().isoformat() + "Z")
                with lock, open(out / f"{m}_{c}.jsonl", "a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                return True
            except Exception as e:
                time.sleep(min(60, 2 ** attempt))
                last = e
        print(f"FAILED {m} {c} id={rows[i]['ID']}: {last}", file=sys.stderr); return False

    ok = 0
    with cf.ThreadPoolExecutor(a.workers) as ex:
        for n, r in enumerate(ex.map(run, todo), 1):
            ok += bool(r)
            if n % 200 == 0: print(f"{n}/{len(todo)} done ({ok} ok)")
    print("finished; rerun the same command to retry any failures")

if __name__ == "__main__":
    main()
