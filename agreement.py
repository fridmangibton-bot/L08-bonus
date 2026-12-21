# /// script
# requires-python = ">=3.10"
# ///
"""Agreement between the human labels and the judge. Usage: uv run agreement.py

Joins results/human_full.csv (human_a) with results/A_full.csv (judge meaning_preserved)
through results/human_key_full.csv and writes results/agreement.md.
"""
import csv
from collections import Counter


def read(p):
    return list(csv.DictReader(open(p, encoding="utf-8-sig", newline="")))


human = {r["id"]: r for r in read("results/human_full.csv")}
full = {(r["text"], r["noise"], float(r["level"]), int(r["seed"])): r
        for r in read("results/A_full.csv")}
rows = []
for k in read("results/human_key_full.csv"):
    h, j = human[k["id"]], full[(k["text"], k["noise"], float(k["level"]), int(k["seed"]))]
    assert j["status"] == "ok"
    rows.append({**k, "human": h["human_a"].strip().lower() == "yes",
                 "judge": j["meaning_preserved"] == "True", "score": j["judge_score"],
                 "cosine": j["cosine_sim"], "final": h["final"], "original": h["original"]})

n = len(rows)
cm = Counter((r["human"], r["judge"]) for r in rows)
agree = cm[(True, True)] + cm[(False, False)]
po = agree / n
ph, pj = sum(r["human"] for r in rows) / n, sum(r["judge"] for r in rows) / n
pe = ph * pj + (1 - ph) * (1 - pj)
kappa = (po - pe) / (1 - pe) if pe < 1 else float("nan")
band = ("poor" if kappa < 0 else "slight" if kappa <= .2 else "fair" if kappa <= .4 else
        "moderate" if kappa <= .6 else "substantial" if kappa <= .8 else "almost perfect")
dis = [r for r in rows if r["human"] != r["judge"]]
yn = lambda b: "yes" if b else "no"
cut = lambda s, m=160: " ".join(s.split())[:m] + ("…" if len(" ".join(s.split())) > m else "")

md = f"""# Human vs judge agreement

## Note on the raters

The assignment asked for **two human raters** (human_a and human_b). The lecturer said the
bonus is done **individually**, so there is only one human rater here. The **judge's
`meaning_preserved` verdict is used as the second rater** instead of human_b. This measures
how well the judge matches one human; it is not human inter-rater agreement.

## Result ({n} rows, all `ok`, none REFUSED)

- Agreement: **{agree}/{n} = {po:.1%}**
- Cohen's kappa: **{kappa:.3f}** ({band}); chance agreement p_e = {pe:.3f}
  (human yes-rate {ph:.1%}, judge yes-rate {pj:.1%})

| | judge yes | judge no |
|---|---|---|
| **human yes** | {cm[(True, True)]} | {cm[(True, False)]} |
| **human no** | {cm[(False, True)]} | {cm[(False, False)]} |

Disagreements: {len(dis)} (human yes / judge no: {cm[(True, False)]}; human no / judge yes: {cm[(False, True)]}).

## Disagreements

| id | text | noise | level | seed | human | judge | judge score | cosine | final (start) |
|---|---|---|---|---|---|---|---|---|---|
"""
for r in sorted(dis, key=lambda r: int(r["id"])):
    md += (f"| {r['id']} | {r['text']} | {r['noise']} | {r['level']} | {r['seed']} | "
           f"{yn(r['human'])} | {yn(r['judge'])} | {r['score']} | {r['cosine']} | "
           f"{cut(r['final']).replace('|', '/')} |\n")
open("results/agreement.md", "w", encoding="utf-8").write(md)
print(md)
