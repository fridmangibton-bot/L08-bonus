# /// script
# requires-python = ">=3.10"
# ///
"""Pick 40 ok rows of results/A_full.csv (seed 7) for human rating. Usage: uv run pick_human_full.py

Stratified over (text x noise type) cells, spreading levels and, via the judge's verdict
(used for selection only, never written to the rating sheet), kept vs lost meaning.
Writes results/human_full.csv (id, original, final, human_a) and results/human_key_full.csv.
"""
import csv
import json
import random
from collections import Counter, defaultdict

N = 40
rng = random.Random(7)
rows = [r for r in csv.DictReader(open("results/A_full.csv", encoding="utf-8"))
        if r["status"] == "ok"]
cells = defaultdict(list)
for r in rows:
    cells[(r["text"], "none" if r["noise"] == "none" else r["noise"])].append(r)
for c in cells.values():
    rng.shuffle(c)
order = sorted(cells)
rng.shuffle(order)

lvl, meaning, pick = Counter(), Counter(), []
while len(pick) < N:
    for cell in order:
        pool = cells[cell]
        if not pool or len(pick) >= N:
            continue
        best = min(pool, key=lambda r: (lvl[(r["noise"], r["level"])],
                                        meaning[r["meaning_preserved"]]))
        pool.remove(best)
        pick.append(best)
        lvl[(best["noise"], best["level"])] += 1
        meaning[best["meaning_preserved"]] += 1
rng.shuffle(pick)  # ids must not reveal the stratification order

finals = {}  # (text, noise, level, seed) -> output of the loop's last translation step
for line in open("runs/log-A_full.jsonl", encoding="utf-8"):
    d = json.loads(line)
    if str(d.get("step", "")).startswith("translator-") and "output" in d and "error" not in d:
        finals[(d["text"], d["noise"], float(d["level"]), int(d["seed"]))] = d["output"]

with open("results/human_full.csv", "w", newline="", encoding="utf-8") as f, \
        open("results/human_key_full.csv", "w", newline="", encoding="utf-8") as g:
    w, k = csv.writer(f), csv.writer(g)
    w.writerow(["id", "original", "final", "human_a"])
    k.writerow(["id", "text", "noise", "level", "seed"])
    for i, r in enumerate(pick, 1):
        key = (r["text"], r["noise"], float(r["level"]), int(r["seed"]))
        orig = open(f"texts/{r['text']}.txt", encoding="utf-8").read().strip()
        w.writerow([i, orig, finals[key], ""])
        k.writerow([i, *key])
print("texts", sorted(Counter(r["text"] for r in pick).items()))
print("noise", sorted(Counter(r["noise"] for r in pick).items()))
print("level", sorted(Counter((r["noise"], r["level"]) for r in pick).items()))
print("judge meaning_preserved", dict(Counter(r["meaning_preserved"] for r in pick)))
