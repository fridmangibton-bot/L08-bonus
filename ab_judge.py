# /// script
# requires-python = ">=3.10"
# ///
"""A/B test of the judge model (sonnet vs haiku). Usage: uv run ab_judge.py

H0: the haiku judge agrees with the human labels as well as the sonnet judge.
Test 1 (40 rows of human_full.csv): exact McNemar on per-row correctness vs human_a.
Test 2 (all ok rows): paired sign-flip permutation test (seed 0) on the judge_score difference.
Writes results/ab_judge.md.
"""
import csv
import json
import math
import random


def read(p):
    return list(csv.DictReader(open(p, encoding="utf-8-sig", newline="")))


def key(r):
    return (r["text"], r["noise"], float(r["level"]), int(r["seed"]))


full = {key(r): r for r in read("results/A_full.csv") if r["status"] == "ok"}
hk = {key(r): r for r in read("results/judge_haiku.csv")}
human = {r["id"]: r["human_a"].strip().lower() == "yes" for r in read("results/human_full.csv")}

# ---- cost / tokens / time of each judge (judge steps only) ----
def judge_usage(path, want_model=None):
    t = {"in": 0, "out": 0, "cost": 0.0, "secs": 0.0, "n": 0}
    for line in open(path, encoding="utf-8"):
        d = json.loads(line)
        if d.get("step") == "judge" and "tokens_in" in d:
            t["in"] += d["tokens_in"]; t["out"] += d["tokens_out"]
            t["cost"] += d["cost_usd"]; t["secs"] += d["seconds"]; t["n"] += 1
    return t


use = {"sonnet": judge_usage("runs/log-A_full.jsonl"), "haiku": judge_usage("runs/log-judge-haiku.jsonl")}
# sonnet CSV rows (161) vs log judge calls (also includes the first t1 run): use log as is

# ---- test 1: McNemar on the 40 human-labelled rows ----
rows = []
for k in read("results/human_key_full.csv"):
    kk = (k["text"], k["noise"], float(k["level"]), int(k["seed"]))
    h = human[k["id"]]
    s = full[kk]["meaning_preserved"] == "True"
    hv = hk[kk]["meaning_preserved"]
    hkp = hv == "True"
    rows.append({"id": k["id"], "human": h, "sonnet": s, "haiku": hkp,
                 "haiku_parsed": hv in ("True", "False") and hk[kk]["status"] == "ok"})
n = len(rows)
sc = [r["sonnet"] == r["human"] for r in rows]
hc = [r["haiku"] == r["human"] for r in rows]
b = sum(s and not h for s, h in zip(sc, hc))   # sonnet right, haiku wrong
c = sum(h and not s for s, h in zip(sc, hc))   # haiku right, sonnet wrong
m = b + c
p_mc = 1.0 if m == 0 else min(1.0, 2 * sum(math.comb(m, i) for i in range(0, min(b, c) + 1)) / 2 ** m)
acc_s, acc_h = sum(sc) / n, sum(hc) / n
unparsed = sum(not r["haiku_parsed"] for r in rows)

# ---- test 2: mean score difference over all ok rows ----
diffs, ks = [], sorted(full)
miss = 0
for kk in ks:
    a, bq = full[kk]["judge_score"], hk[kk]["judge_score"]
    if a in ("", None) or bq in ("", None):
        miss += 1
        continue
    diffs.append(float(bq) - float(a))
nd = len(diffs)
mean_d = sum(diffs) / nd
sd_d = (sum((x - mean_d) ** 2 for x in diffs) / (nd - 1)) ** 0.5
rng = random.Random(0)
perm = 20000
extreme = sum(abs(sum(x if rng.random() < .5 else -x for x in diffs) / nd) >= abs(mean_d) - 1e-12
              for _ in range(perm))
p_perm = (extreme + 1) / (perm + 1)
dz = mean_d / sd_d if sd_d else float("nan")
mean_s = sum(float(full[kk]["judge_score"]) for kk in ks if full[kk]["judge_score"]) / nd
mean_h = sum(float(hk[kk]["judge_score"]) for kk in ks if hk[kk]["judge_score"]) / nd
# verdict agreement of the two judges on all ok rows
same_v = sum((full[kk]["meaning_preserved"] == "True") == (hk[kk]["meaning_preserved"] == "True")
             for kk in ks)

p_txt = "p < 0.0001" if p_perm < 1e-4 else f"p = {p_perm:.4f}"
verdict = ("do not reject H0: the data show no significant difference in agreement with the human"
           if p_mc >= 0.05 else
           "reject H0: the two judges differ significantly in agreement with the human")
better = "haiku" if acc_h > acc_s else "sonnet" if acc_s > acc_h else "neither"
f = lambda t: f"{t['in']:,} in / {t['out']:,} out tokens, ${t['cost']:.3f}, {t['secs'] / 60:.1f} min of judge-call time ({t['n']} calls)"
md = f"""# A/B test 2: judge model (sonnet vs haiku)

**One change only:** the judge model. Same prompt (`versions/judge.md`), same inputs, no new
translations; haiku re-judged the final texts already in `runs/log-A_full.jsonl`.

**H0:** the haiku judge agrees with the human labels as well as the sonnet judge does.

## Agreement with the human (the {n} rows of `human_full.csv`, label `human_a`)

| judge | correct vs human | accuracy |
|---|---|---|
| sonnet | {sum(sc)}/{n} | {acc_s:.1%} |
| haiku | {sum(hc)}/{n} | {acc_h:.1%} |

- Paired exact McNemar test: sonnet-right/haiku-wrong = {b}, haiku-right/sonnet-wrong = {c}
  (discordant pairs: {m}). **p = {p_mc:.3f}** (two-sided; exact, so the seed does not matter).
- Effect size: accuracy difference haiku − sonnet = **{acc_h - acc_s:+.1%}**
  ({sum(hc) - sum(sc):+d} rows of {n}).
- Haiku replies that could not be parsed as a verdict (counted as wrong): {unparsed}.

## Score difference over all {nd} ok rows (haiku − sonnet, judge_score 1-5)

- Mean score: sonnet {mean_s:.2f}, haiku {mean_h:.2f}. Mean paired difference **{mean_d:+.3f}**
  (sd {sd_d:.3f}, Cohen's d_z = {dz:+.2f}).
- Paired sign-flip permutation test (seed 0, {perm:,} permutations): {p_txt}.
- The two judges give the same meaning_preserved verdict on {same_v}/{nd} rows ({same_v / nd:.1%}).
{f"- Rows skipped for a missing score: {miss}." if miss else ""}

## Tokens, cost, time (judge calls only)

| judge | usage |
|---|---|
| sonnet | {f(use['sonnet'])} |
| haiku | {f(use['haiku'])} |

Time is the sum of the individual call durations (4 calls ran in parallel). Token counts include cache reads, and cost and time depend on the prompt-cache state at the time, so they are not a strictly like-for-like comparison.

## Conclusion

Haiku matched the human on {acc_h:.0%} of the {n} labelled rows against sonnet's {acc_s:.1%} ({sum(hc) - sum(sc):+d} rows, exact McNemar p = {p_mc:.3f}), so H0 is {"not rejected" if p_mc >= 0.05 else "rejected"} at this sample size, but haiku also scores {abs(mean_d):.2f} points {"lower" if mean_d < 0 else "higher"} on average over all {nd} rows ({p_txt}) at about {use['haiku']['cost'] / use['sonnet']['cost']:.0%} of sonnet's judge cost.

*Caveat: only {n} labelled rows (one human rater), so the McNemar test has little power.*
"""
open("results/ab_judge.md", "w", encoding="utf-8").write(md)
print(md)
