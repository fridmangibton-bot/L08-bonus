# /// script
# requires-python = ">=3.10"
# dependencies = ["matplotlib"]
# ///
"""Plot metrics vs noise level.

Usage: uv run plot.py [A | A_full]
  A       -> results/A.csv, means only, results/noise-A.png
  A_full  -> results/A_full.csv, mean +- sd over texts and seeds, REFUSED rows skipped
             and shown as a refusal-rate line, results/noise-A_full.png
"""
import csv
import statistics
import sys
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ver = sys.argv[1] if len(sys.argv) > 1 else "A"
full = ver.endswith("_full")
allrows = list(csv.DictReader(open(f"results/{ver}.csv", encoding="utf-8")))
refused = lambda r: r.get("status") == "REFUSED" or r["meaning_preserved"] == "REFUSED"
rows = [r for r in allrows if not refused(r) and r["cosine_sim"]]
METRICS = [("cosine_sim", "cosine_sim", 1), ("levenshtein_sim", "levenshtein_sim", 1),
           ("judge_score", "judge_score / 5", 5)]
acc = defaultdict(list)  # (kind, level, metric) -> values
tot, ref = defaultdict(int), defaultdict(int)  # (kind, level) -> loops / refused loops
for r in allrows:
    lv = float(r["level"])
    for kind in ("char", "word"):
        if r["noise"] in (kind, "none"):  # the no-noise baseline is the x=0 point of both
            key = (kind, lv if r["noise"] == kind else 0.0)
            tot[key] += 1
            ref[key] += refused(r)
            if not refused(r) and r["cosine_sim"]:
                for m, _, d in METRICS:
                    acc[key + (m,)].append(float(r[m]) / d)
mean = {k: sum(v) / len(v) for k, v in acc.items()}
sd = {k: statistics.stdev(v) if len(v) > 1 else 0.0 for k, v in acc.items()}

fig, axes = plt.subplots(1, 2, figsize=(11, 4.8), sharey=True)
for ax, kind in zip(axes, ("char", "word")):
    levels = sorted({l for (k, l, _) in mean if k == kind})
    xs = [l * 100 for l in levels]
    for i, (m, label, _) in enumerate(METRICS):
        off = (i - 1) * 0.6 if full else 0  # nudge so error bars don't overlap
        ys = [mean[(kind, l, m)] for l in levels]
        if full:
            ax.errorbar([x + off for x in xs], ys, yerr=[sd[(kind, l, m)] for l in levels],
                        marker="o", capsize=3, label=label)
        else:
            ax.plot(xs, ys, marker="o", label=label)
    if full:
        ax.plot(xs, [ref[(kind, l)] / tot[(kind, l)] for l in levels], color="gray",
                ls=":", marker="x", lw=1.5, label="refusal rate")
    ax.set(title=f"{kind.capitalize()} noise", xlabel="Noise level (%)", ylim=(0, 1.05),
           xticks=[0, 10, 20, 30, 40, 50] if full else [0, 20, 40])
    ax.grid(alpha=0.3)
axes[0].set_ylabel("Score / refusal rate" + (" (mean ± sd)" if full else " (mean over texts)"))
h, l = axes[1].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=4, fontsize=9, frameon=False)
if full:
    n_ok = len(rows)
    fig.suptitle(f"Round-trip quality vs noise, 6 texts × 3 seeds "
                 f"({n_ok} ok / {len(allrows) - n_ok} refused of {len(allrows)} loops)")
else:
    fig.suptitle(f"Round-trip EN→FR→HE→EN quality vs noise (version {ver})")
fig.tight_layout(rect=(0, 0.06, 1, 1))
fig.savefig(f"results/noise-{ver}.png", dpi=150)
print({f"{k[0]} {int(k[1]*100)}% {k[2]}": round(v, 3) for k, v in sorted(mean.items())})
if full:
    print({f"{k[0]} {int(k[1]*100)}%": f"{ref[k]}/{tot[k]}" for k in sorted(tot)})
