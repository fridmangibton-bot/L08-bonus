# /// script
# requires-python = ">=3.10"
# dependencies = ["sentence-transformers", "rapidfuzz"]
# ///
"""Re-run ONLY the judge with haiku on all ok rows of results/A_full.csv (no new translations).

Usage: uv run judge_haiku.py
Same prompt (versions/judge.md) and same input format as run_loop.py; the final text of each
loop is taken from runs/log-A_full.jsonl. Resumable: rows already in the CSV are skipped.
Writes results/judge_haiku.csv and runs/log-judge-haiku.jsonl.
"""
import csv
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import judge_tools
from llm import Refused, UsageLimit, call
from run_loop import log, metric_lock, parse_json

MODEL = "haiku"
FIELDS = ["text", "noise", "level", "seed", "judge_score", "meaning_preserved",
          "input_tokens", "output_tokens", "cost_usd", "seconds", "status"]
prompt = Path("versions/judge.md").read_text(encoding="utf-8").strip()

finals = {}
for line in open("runs/log-A_full.jsonl", encoding="utf-8"):
    d = json.loads(line)
    if str(d.get("step", "")).startswith("translator-") and "output" in d and "error" not in d:
        finals[(d["text"], d["noise"], float(d["level"]), int(d["seed"]))] = d["output"]
rows = [r for r in csv.DictReader(open("results/A_full.csv", encoding="utf-8")) if r["status"] == "ok"]
csv_path, log_path = Path("results/judge_haiku.csv"), Path("runs/log-judge-haiku.jsonl")
done = set()
if csv_path.exists():
    done = {(r["text"], r["noise"], float(r["level"]), int(r["seed"]))
            for r in csv.DictReader(open(csv_path, encoding="utf-8", newline=""))}
todo = [r for r in rows if (r["text"], r["noise"], float(r["level"]), int(r["seed"])) not in done]
print(f"{len(rows)} ok rows, {len(done)} already judged, {len(todo)} to judge", flush=True)


def judge(r, logf):
    key = (r["text"], r["noise"], float(r["level"]), int(r["seed"]))
    original = Path(f"texts/{r['text']}.txt").read_text(encoding="utf-8").strip()
    final = finals[key]
    with metric_lock:
        m = judge_tools.scores(original, final)
    jin = (f"ORIGINAL:\n{original}\n\nFINAL:\n{final}\n\n"
           f"METRICS (already computed, do not run tools): {json.dumps(m)}")
    status = "ok"
    try:
        try:
            res = call(prompt, jin, MODEL)
        except Refused:
            res = call(prompt, jin, MODEL)
    except Refused:
        res, status = {"text": "", "in": 0, "out": 0, "cost": 0.0, "secs": 0.0}, "REFUSED"
    v = parse_json(res["text"])
    log(logf, text=r["text"], noise=r["noise"], level=float(r["level"]), seed=int(r["seed"]),
        step="judge", model=MODEL, input=jin, output=res["text"], tokens_in=res["in"],
        tokens_out=res["out"], cost_usd=res["cost"], seconds=res["secs"], status=status)
    return {"text": r["text"], "noise": r["noise"], "level": r["level"], "seed": r["seed"],
            "judge_score": v.get("score"), "meaning_preserved": v.get("meaning_preserved"),
            "input_tokens": res["in"], "output_tokens": res["out"],
            "cost_usd": round(res["cost"], 6), "seconds": round(res["secs"], 1), "status": status}


t0, ok = time.time(), 0
new = not csv_path.exists() or csv_path.stat().st_size == 0
with open(log_path, "a", encoding="utf-8") as logf, \
        open(csv_path, "a", newline="", encoding="utf-8") as cf, \
        ThreadPoolExecutor(max_workers=4) as ex:
    w = csv.DictWriter(cf, FIELDS)
    if new:
        w.writeheader()
    futs = {ex.submit(judge, r, logf): r for r in todo}
    for f in as_completed(futs):
        r = futs[f]
        try:
            w.writerow(f.result())
            cf.flush()
            os.fsync(cf.fileno())
            ok += 1
        except UsageLimit as e:
            for g in futs:
                g.cancel()
            print(f"USAGE LIMIT: {e}\nStopping; rerun to resume.", flush=True)
            break
        except Exception as e:
            print(f"FAILED {r['text']} {r['noise']} {r['level']} seed {r['seed']}: {e}", flush=True)
print(f"wrote {csv_path} ({ok}/{len(todo)} new rows, {(time.time() - t0) / 60:.1f} min wall)")
