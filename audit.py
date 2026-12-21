"""10/90 audit for the bonus, from the logs. Usage: uv run audit.py

Product = translator calls of the A_full loops. Testing = judge calls (sonnet in A_full,
haiku re-run), plus refused calls (no tokens/cost logged for those, so they are counted
and costed at the average of the 4 refusals whose cost the log recorded).
"""
import json
import re


def load(p):
    return [json.loads(l) for l in open(p, encoding="utf-8")]


full, hk = load("runs/log-A_full.jsonl"), load("runs/log-judge-haiku.jsonl")


def tot(recs):
    t = dict(n=0, i=0, o=0, c=0.0, s=0.0)
    for d in recs:
        t["n"] += 1; t["i"] += d["tokens_in"]; t["o"] += d["tokens_out"]
        t["c"] += d["cost_usd"]; t["s"] += d["seconds"]
    return t


has = lambda d: "tokens_in" in d
prod = tot(d for d in full if str(d.get("step", "")).startswith("translator-") and has(d))
sonnet = tot(d for d in full if d.get("step") == "judge" and has(d))
haiku = tot(d for d in hk if d.get("step") == "judge" and has(d))
errs = [d for d in full if "error" in d]
costs = [float(re.search(r'total_cost_usd":([\d.e-]+)', d["error"]).group(1)) for d in errs]
avg = sum(costs) / len(costs)
retry = sum(d.get("event") == "refused, retrying" for d in full)
twice = sum(d.get("event") == "REFUSED twice" for d in full)
nref = len(errs) + retry + twice
ref_cost = nref * avg
test_c = sonnet["c"] + haiku["c"] + ref_cost
all_c = prod["c"] + test_c
test_s = sonnet["s"] + haiku["s"]
all_s = prod["s"] + test_s
test_i, test_o = sonnet["i"] + haiku["i"], sonnet["o"] + haiku["o"]
all_i, all_o = prod["i"] + test_i, prod["o"] + test_o
row = lambda n, t: f"| {n} | {t['n']} | {t['i'] / 1e6:.2f}M | {t['o'] / 1e3:.0f}k | {t['s'] / 60:.1f} | ${t['c']:.3f} |"
print("| | calls | input tok | output tok | call-minutes | cost |\n|---|---|---|---|---|---|")
print(row("**Product:** translators (haiku)", prod))
print(row("Testing: judge, sonnet (A_full)", sonnet))
print(row("Testing: judge, haiku re-run", haiku))
print(f"| Testing: refused calls (est.) | {nref} | n/a | n/a | ~0 | ~${ref_cost:.3f} |")
print(f"| **Testing total** | {sonnet['n'] + haiku['n'] + nref} | {test_i / 1e6:.2f}M+ | {test_o / 1e3:.0f}k+ | "
      f"{test_s / 60:.1f} | ${test_c:.3f} |")
print(f"\nShare of testing: cost {test_c / all_c:.1%}, tokens {(test_i + test_o) / (all_i + all_o):.1%}, "
      f"call-minutes {test_s / all_s:.1%}")
print(f"refused calls: {len(errs)} first-run errors + {retry} 'retrying' + {twice} 'REFUSED twice'; avg {avg:.5f}/call")
