# Cosine threshold vs human labels

Data: the 40 rows of `human_full.csv` (20 judged kept by the human, 20 lost),
joined to `A_full.csv` through `human_key_full.csv`. Cosine says *kept* when
`cosine_sim >= threshold`.

- **FP** = cosine says kept, human says lost.
- **FN** = cosine says lost, human says kept.

## Chosen threshold: 0.94  (FP = 1, FN = 10)

Reasoning: FP is the costlier error for us. A translation that lost its meaning but passes
the check would reach readers, while an FN only means an extra manual check of a good
translation. FP can only fall and FN can only rise as the threshold goes up, so the rule is
the **lowest threshold that reaches the fewest FP** in the 0.60-0.95 range: it removes as much
of the costly error as cosine can, and keeps the extra checks (FN) as few as possible for that.

**No threshold in the range reaches FP = 0.** 1 human-lost row(s) have a cosine of
0.9716, above 0.95: the translation changed the meaning but stayed close in embedding
space, so cosine cannot catch it at any threshold here. FP bottoms out at 1 from 0.94.
The price is high: FN = 10 of 20 good translations would be re-checked. For
comparison, 0.90 gives FP = 2, FN = 6. Cosine alone is therefore not a safe gate; the
judge or a human check is still needed for that kind of loss.

Caveat: only 40 rows, so every count here moves by single rows.

![FP and FN vs threshold](threshold.png)

## Table

| threshold | FP | FN |
|---|---|---|
| 0.60 | 15 | 0 |
| 0.61 | 15 | 0 |
| 0.62 | 15 | 0 |
| 0.63 | 15 | 0 |
| 0.64 | 13 | 0 |
| 0.65 | 12 | 0 |
| 0.66 | 11 | 0 |
| 0.67 | 11 | 0 |
| 0.68 | 10 | 0 |
| 0.69 | 10 | 0 |
| 0.70 | 10 | 0 |
| 0.71 | 10 | 0 |
| 0.72 | 9 | 0 |
| 0.73 | 7 | 2 |
| 0.74 | 7 | 2 |
| 0.75 | 7 | 2 |
| 0.76 | 7 | 2 |
| 0.77 | 7 | 2 |
| 0.78 | 7 | 2 |
| 0.79 | 7 | 2 |
| 0.80 | 7 | 2 |
| 0.81 | 6 | 3 |
| 0.82 | 6 | 3 |
| 0.83 | 6 | 3 |
| 0.84 | 6 | 4 |
| 0.85 | 4 | 5 |
| 0.86 | 4 | 5 |
| 0.87 | 3 | 6 |
| 0.88 | 3 | 6 |
| 0.89 | 3 | 6 |
| 0.90 | 2 | 6 |
| 0.91 | 2 | 7 |
| 0.92 | 2 | 7 |
| 0.93 | 2 | 10 |
| 0.94 **←** | 1 | 10 |
| 0.95 | 1 | 10 |
