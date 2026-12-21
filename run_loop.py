# /// script
# requires-python = ">=3.10"
# dependencies = ["sentence-transformers", "rapidfuzz"]
# ///
"""Round-trip loop with noise, then judge.

English texts loop EN -> FR -> HE -> EN; Hebrew texts loop HE -> EN -> FR -> HE.

Usage:
    uv run run_loop.py --version A                 # original 5-condition run (seed 42)
    uv run run_loop.py --version A --full          # grid: char/word 0.0-0.5 x seeds 42-44
    uv run run_loop.py --version A --full --texts t1 --seeds 42   # a slice of the grid
--full writes results/A_full.csv and runs/log-A_full.jsonl and resumes safely:
rows already in the CSV are skipped, each finished row is appended immediately.
"""
import argparse
import csv
import json
import re
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import judge_tools
import noise
from llm import Refused, UsageLimit, call

SEED = 42
CONDITIONS = [("none", 0.0), ("char", 0.2), ("char", 0.4), ("word", 0.2), ("word", 0.4)]
STEPS = [("translator-fr", "haiku"), ("translator-he", "haiku"), ("translator-en", "haiku")]
STEPS_HE = [("translator-en", "haiku"), ("translator-fr", "haiku"), ("translator-he", "haiku")]
LEVELS = [0.1, 0.2, 0.3, 0.4, 0.5]
FULL_CONDITIONS = [("none", 0.0)] + [(k, lv) for k in ("char", "word") for lv in LEVELS]
FULL_SEEDS = [42, 43, 44]
FIELDS = ["text", "noise", "level", "cosine_sim", "levenshtein_sim", "judge_score",
          "meaning_preserved", "input_tokens", "output_tokens", "cost_usd", "seconds"]
FIELDS_FULL = ["text", "noise", "level", "seed"] + FIELDS[3:] + ["status"]
log_lock, metric_lock = threading.Lock(), threading.Lock()


def log(f, **rec):
    with log_lock:
        f.write(json.dumps({"ts": time.time(), **rec}, ensure_ascii=False) + "\n")
        f.flush()


def parse_json(s):
    m = re.search(r"\{.*\}", s, re.S)
    try:
        return json.loads(m.group(0)) if m else {}
    except json.JSONDecodeError:
        return {}


def is_hebrew(text):
    return sum("\u05d0" <= c <= "\u05ea" for c in text) > sum(c.isascii() and c.isalpha() for c in text)


def run_one(job, ver, prompts, logf):
    name, kind, level, original, seed = job
    key = dict(version=ver, text=name, noise=kind, level=level, seed=seed)
    tot = {"in": 0, "out": 0, "cost": 0.0, "secs": 0.0}

    def step(label, system, model, text):
        try:
            r = call(system, text, model)
        except Refused:  # retry once; a second refusal propagates and the loop is REFUSED
            log(logf, **key, step=label, model=model, input=text, event="refused, retrying")
            r = call(system, text, model)
        for k in tot:
            tot[k] += r[k]
        log(logf, **key, step=label, model=model, input=text, output=r["text"],
            tokens_in=r["in"], tokens_out=r["out"], cost_usd=r["cost"], seconds=r["secs"])
        return r["text"]

    text = original if kind == "none" else noise.apply(kind, original, level, seed)
    log(logf, **key, step="noised_input", output=text)
    refused = {"text": name, "noise": kind, "level": level, "seed": seed, "input_tokens": 0,
               "output_tokens": 0, "status": "REFUSED"}
    try:
        for label, model in (STEPS_HE if is_hebrew(original) else STEPS):
            refused["refused_at"] = label
            text = step(label, prompts[label], model, text)
    except Refused:
        log(logf, **key, step=refused["refused_at"], event="REFUSED twice")
        return {**refused, "input_tokens": tot["in"], "output_tokens": tot["out"],
                "cost_usd": round(tot["cost"], 6), "seconds": round(tot["secs"], 1)}
    with metric_lock:  # embedding model is loaded lazily, keep it single-threaded
        m = judge_tools.scores(original, text)
    jin = (f"ORIGINAL:\n{original}\n\nFINAL:\n{text}\n\n"
           f"METRICS (already computed, do not run tools): {json.dumps(m)}")
    v = parse_json(step("judge", prompts["judge"], "sonnet", jin))
    return {"text": name, "noise": kind, "level": level, "seed": seed, "cosine_sim": m["cosine_sim"],
            "levenshtein_sim": m["levenshtein_sim"], "judge_score": v.get("score"),
            "meaning_preserved": v.get("meaning_preserved"), "input_tokens": tot["in"],
            "output_tokens": tot["out"], "cost_usd": round(tot["cost"], 6),
            "seconds": round(tot["secs"], 1), "status": "ok"}


def main_full(args, ver, prompts):
    csv_path, log_path = Path(f"results/{ver}_full.csv"), Path(f"runs/log-{ver}_full.jsonl")
    want_texts = set(args.texts.split(",")) if args.texts else None
    seeds = [int(x) for x in args.seeds.split(",")] if args.seeds else FULL_SEEDS
    done = set()
    if csv_path.exists():
        with open(csv_path, encoding="utf-8", newline="") as f:
            old = list(csv.DictReader(f))
        if old and "status" not in old[0]:  # migrate rows written before the status column
            with open(csv_path, "w", encoding="utf-8", newline="") as f:
                w = csv.DictWriter(f, FIELDS_FULL, extrasaction="ignore")
                w.writeheader()
                w.writerows({**r, "status": "ok"} for r in old)
        with open(csv_path, encoding="utf-8", newline="") as f:
            done = {(r["text"], r["noise"], float(r["level"]), int(r["seed"]))
                    for r in csv.DictReader(f)}
    jobs = [(p.stem, k, lv, p.read_text(encoding="utf-8").strip(), sd)
            for p in sorted(Path("texts").glob("t*.txt"))
            if want_texts is None or p.stem in want_texts
            for sd in seeds for k, lv in FULL_CONDITIONS]
    todo = [j for j in jobs if (j[0], j[1], j[2], j[4]) not in done]
    print(f"{len(jobs)} loops in slice, {len(jobs) - len(todo)} already done, {len(todo)} to run",
          flush=True)
    new_file = not csv_path.exists() or csv_path.stat().st_size == 0
    t0, ok, limit_hit = time.time(), 0, False
    with open(log_path, "a", encoding="utf-8") as logf, \
            open(csv_path, "a", newline="", encoding="utf-8") as cf, \
            ThreadPoolExecutor(max_workers=4) as ex:
        w = csv.DictWriter(cf, FIELDS_FULL, extrasaction="ignore")
        if new_file:
            w.writeheader()
        futs = {ex.submit(run_one, j, ver, prompts, logf): j for j in todo}
        for f in as_completed(futs):
            j = futs[f]
            try:
                w.writerow(f.result())
                cf.flush()
                os.fsync(cf.fileno())
                ok += 1
                print(f"{'REFUSED' if f.result()['status'] == 'REFUSED' else 'done'} {j[0]} {j[1]} {j[2]} seed {j[4]}", flush=True)
            except UsageLimit as e:
                for g in futs:
                    g.cancel()
                print(f"USAGE LIMIT hit at {j[0]} {j[1]} {j[2]} seed {j[4]}: {e}\n"
                      f"Stopping; rerun the same command to resume.", flush=True)
                limit_hit = True
                break
            except Exception as e:  # not in the CSV, so a rerun retries it
                log(logf, version=ver, text=j[0], noise=j[1], level=j[2], seed=j[4], error=str(e))
                print(f"FAILED {j[0]} {j[1]} {j[2]} seed {j[4]}: {e}", flush=True)
    print(f"wrote {csv_path} ({ok}/{len(todo)} new rows, {(time.time() - t0) / 60:.1f} min wall)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", required=True, choices=["A", "B"])
    ap.add_argument("--only", help="rerun one loop, e.g. t1:word:0.4; appends to log and CSV")
    ap.add_argument("--full", action="store_true", help="the full noise x seed grid, resumable")
    ap.add_argument("--texts", help="with --full: comma list of texts, e.g. t1,t6 (default all)")
    ap.add_argument("--seeds", help="with --full: comma list of seeds (default 42,43,44)")
    args = ap.parse_args()
    ver, only = args.version, args.only
    vdir = Path("versions")
    prompts = {n: (vdir / ver / f"{n}.md").read_text(encoding="utf-8").strip()
               for n, _ in STEPS}
    prompts["judge"] = (vdir / "judge.md").read_text(encoding="utf-8").strip()
    Path("runs").mkdir(exist_ok=True)
    Path("results").mkdir(exist_ok=True)
    if args.full:
        return main_full(args, ver, prompts)
    jobs = [(p.stem, k, lv, p.read_text(encoding="utf-8").strip(), SEED)
            for p in sorted(Path("texts").glob("t*.txt")) for k, lv in CONDITIONS]
    if only:
        t, k, lv = only.split(":")
        jobs = [j for j in jobs if (j[0], j[1], j[2]) == (t, k, float(lv))]
    rows = []
    with open(f"runs/log-{ver}.jsonl", "a" if only else "w", encoding="utf-8") as logf, \
            ThreadPoolExecutor(max_workers=4) as ex:
        futs = [(j, ex.submit(run_one, j, ver, prompts, logf)) for j in jobs]
        for j, f in futs:
            try:
                rows.append(f.result())
                print(f"done {j[0]} {j[1]} {j[2]}", flush=True)
            except Exception as e:  # keep going; record the failure in the log
                log(logf, version=ver, text=j[0], noise=j[1], level=j[2], error=str(e))
                print(f"FAILED {j[0]} {j[1]} {j[2]}: {e}", flush=True)
    with open(f"results/{ver}.csv", "a" if only else "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, FIELDS, extrasaction="ignore")
        if not only:
            w.writeheader()
        w.writerows(rows)
    print(f"wrote results/{ver}.csv ({len(rows)}/{len(jobs)} rows)")


if __name__ == "__main__":
    main()
