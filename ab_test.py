# /// script
# requires-python = ">=3.10"
# ///
"""Paired permutation test, A vs B. Usage: uv run ab_test.py [--a results/A.csv --b results/B.csv --out results/ab_prompt.md]"""
import argparse
import csv
import random
import statistics as st

N, SEED, ALPHA = 10_000, 0, 0.05


def load(path):
    return {(r["text"], r["noise"], float(r["level"])): r
            for r in csv.DictReader(open(path, encoding="utf-8"))}


def usable(r, metric):
    return r["meaning_preserved"] != "REFUSED" and r[metric] not in ("", None)


def test(a, b, metric):
    keys = sorted(k for k in a.keys() & b.keys() if usable(a[k], metric) and usable(b[k], metric))
    x, y = [float(a[k][metric]) for k in keys], [float(b[k][metric]) for k in keys]
    d = [q - p for p, q in zip(x, y)]
    obs = st.mean(d)
    rng = random.Random(SEED)
    hits = sum(st.mean([v if rng.random() < 0.5 else -v for v in d]) >= obs - 1e-12
               for _ in range(N))
    sd = st.stdev(d) if len(d) > 1 else 0.0
    return dict(metric=metric, n=len(d), mean_a=st.mean(x), mean_b=st.mean(y), diff=obs,
                p=(hits + 1) / (N + 1), effect=obs / sd if sd else float("nan"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", default="results/A.csv")
    ap.add_argument("--b", default="results/B.csv")
    ap.add_argument("--out", default="results/ab_prompt.md")
    g = ap.parse_args()
    a, b = load(g.a), load(g.b)
    res = [test(a, b, m) for m in ("judge_score", "cosine_sim")]
    md = ["# A/B test: is version B better than version A?\n",
          "**H0:** B is not better than A (mean paired difference B - A <= 0). "
          f"One-sided paired permutation test, {N:,} random sign flips, seed {SEED}.\n",
          "| metric | n pairs | mean A | mean B | mean diff (B-A) | p (one-sided) | effect size (diff/sd) |",
          "|---|---|---|---|---|---|---|"]
    md += [f"| {r['metric']} | {r['n']} | {r['mean_a']:.3f} | {r['mean_b']:.3f} | {r['diff']:+.3f} "
           f"| {r['p']:.4f} | {r['effect']:.2f} |" for r in res]
    j, c = res
    sig = [r["metric"] for r in res if r["p"] < ALPHA]
    concl = (f"B is significantly better than A on {' and '.join(sig)} (p < {ALPHA}), so we reject H0 for "
             "that metric." if sig else
             f"We cannot reject H0 at alpha={ALPHA}: no significant evidence that B beats A "
             f"(judge_score p={j['p']:.3f}, cosine_sim p={c['p']:.3f}).")
    md += ["", f"**Conclusion:** {concl}", ""]
    open(g.out, "w", encoding="utf-8").write("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
