# /// script
# requires-python = ">=3.10"
# dependencies = ["matplotlib"]
# ///
"""Sweep cosine thresholds against the human labels. Usage: uv run threshold.py

Joins results/human_full.csv (human_a) with results/A_full.csv (cosine_sim) through
results/human_key_full.csv. Cosine says "kept" when cosine_sim >= threshold.
FP = cosine kept, human lost.  FN = cosine lost, human kept.
Writes results/threshold.png and results/threshold.md.
"""
import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def read(p):
    return list(csv.DictReader(open(p, encoding="utf-8-sig", newline="")))


human = {r["id"]: r["human_a"].strip().lower() == "yes" for r in read("results/human_full.csv")}
full = {(r["text"], r["noise"], float(r["level"]), int(r["seed"])): r
        for r in read("results/A_full.csv")}
data = []  # (cosine, human_kept)
for k in read("results/human_key_full.csv"):
    j = full[(k["text"], k["noise"], float(k["level"]), int(k["seed"]))]
    data.append((float(j["cosine_sim"]), human[k["id"]]))
n, n_kept, n_lost = len(data), sum(h for _, h in data), sum(not h for _, h in data)

table = []
for i in range(60, 96):
    t = i / 100
    fp = sum(c >= t and not h for c, h in data)
    fn = sum(c < t and h for c, h in data)
    table.append((t, fp, fn))

# FP is costlier: take the lowest threshold with the fewest FP (FP only falls and FN only
# rises as t grows, so this keeps FN as small as possible for that FP level).
min_fp = min(r[1] for r in table)
chosen = next(r for r in table if r[1] == min_fp)
ct, cfp, cfn = chosen

fig, ax = plt.subplots(figsize=(8, 4.5))
ts = [r[0] for r in table]
ax.plot(ts, [r[1] for r in table], marker="o", ms=3, color="tab:red",
        label="FP (cosine kept, human lost)")
ax.plot(ts, [r[2] for r in table], marker="s", ms=3, color="tab:blue",
        label="FN (cosine lost, human kept)")
ax.axvline(ct, color="gray", ls="--")
ax.annotate(f"chosen {ct:.2f}\nFP={cfp}, FN={cfn}", (ct, max(r[1:][0] for r in table) * 0.5 + 1),
            xytext=(6, 0), textcoords="offset points", fontsize=9)
ax.set(xlabel="Cosine threshold", ylabel="Number of rows (of 40)",
       title=f"Cosine threshold vs human labels ({n} rows: {n_kept} kept, {n_lost} lost)")
ax.grid(alpha=0.3)
ax.legend()
fig.tight_layout()
fig.savefig("results/threshold.png", dpi=150)

lost_max = max(c for c, h in data if not h)
n_hi = sum(c > 0.95 and not h for c, h in data)
fp90, fn90 = next((r[1], r[2]) for r in table if r[0] == 0.90)
md = f"""# Cosine threshold vs human labels

Data: the {n} rows of `human_full.csv` ({n_kept} judged kept by the human, {n_lost} lost),
joined to `A_full.csv` through `human_key_full.csv`. Cosine says *kept* when
`cosine_sim >= threshold`.

- **FP** = cosine says kept, human says lost.
- **FN** = cosine says lost, human says kept.

## Chosen threshold: {ct:.2f}  (FP = {cfp}, FN = {cfn})

Reasoning: FP is the costlier error for us. A translation that lost its meaning but passes
the check would reach readers, while an FN only means an extra manual check of a good
translation. FP can only fall and FN can only rise as the threshold goes up, so the rule is
the **lowest threshold that reaches the fewest FP** in the 0.60-0.95 range: it removes as much
of the costly error as cosine can, and keeps the extra checks (FN) as few as possible for that.

**No threshold in the range reaches FP = 0.** {n_hi} human-lost row(s) have a cosine of
{lost_max:.4f}, above 0.95: the translation changed the meaning but stayed close in embedding
space, so cosine cannot catch it at any threshold here. FP bottoms out at {cfp} from {ct:.2f}.
The price is high: FN = {cfn} of {n_kept} good translations would be re-checked. For
comparison, 0.90 gives FP = {fp90}, FN = {fn90}. Cosine alone is therefore not a safe gate; the
judge or a human check is still needed for that kind of loss.

Caveat: only {n} rows, so every count here moves by single rows.

![FP and FN vs threshold](threshold.png)

## Table

| threshold | FP | FN |
|---|---|---|
"""
for t, fp, fn in table:
    mark = " **←**" if t == ct else ""
    md += f"| {t:.2f}{mark} | {fp} | {fn} |\n"
open("results/threshold.md", "w", encoding="utf-8").write(md)
print(f"chosen {ct:.2f} FP={cfp} FN={cfn}; highest cosine among human-lost rows: {lost_max:.4f}")
print([r for r in table if r[0] in (0.6, 0.7, 0.8, 0.85, 0.9, 0.95)])
