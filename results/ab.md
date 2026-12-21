# A/B tests: summary

Two A/B tests, each changing **one thing**. Details: [`ab_prompt.md`](ab_prompt.md) (test 1, written by `ab_test.py`) and [`ab_judge.md`](ab_judge.md) (test 2, written by `ab_judge.py`).

| | Test 1: prompt A vs B | Test 2: judge haiku vs sonnet |
|---|---|---|
| **Changed** | translator prompt: A = one line, B = role + silent check of names/numbers/dates/negations | judge model: sonnet → haiku (same prompt, same final texts, no new translations) |
| **H0** | B is not better than A (mean paired difference B − A ≤ 0) | the haiku judge agrees with the human labels as well as the sonnet judge |
| **Data** | 18 paired loops (`A.csv`, `B.csv`: 4 texts × 5 noise conditions, seed 42, refused rows dropped) | 40 human-labelled rows for agreement; all 161 ok rows of `A_full.csv` for scores |
| **Test** | one-sided paired permutation, 10,000 sign flips, seed 0 | exact McNemar on per-row correctness vs `human_a`; paired sign-flip permutation (seed 0) on the score difference |
| **p-value** | judge_score **p = 0.122**; cosine_sim p = 0.854 | agreement **p = 0.125** (McNemar); score difference p < 0.0001 |
| **Effect size** | judge_score +0.33 points (diff/sd = 0.37); cosine −0.065 (diff/sd = −0.27) | accuracy vs human: haiku 80.0% vs sonnet 92.5%, −12.5 points (−5 of 40 rows); score diff −0.37 points (d_z = −0.64) |
| **Decision at α = 0.05** | H0 **not rejected** | H0 **not rejected** for agreement |

## Conclusions

- **Test 1:** B's judge score is higher by 0.33 points, but with 18 pairs this could be chance (p = 0.122), and B's cosine is lower, so we cannot say B beats A.
- **Test 2:** haiku matched the human on 5 fewer of 40 rows than sonnet, which is not significant (p = 0.125), but haiku also scores 0.37 points lower on average over all 161 rows (p < 0.0001) at about 13% of sonnet's judge cost, so it is a harsher judge and its lower agreement may be real.

Both tests are underpowered (18 pairs, 40 rows, one human rater), so "not rejected" means "not shown", not "no difference".

**Limitation (test 2):** in the haiku-judge arm the judge is the same model as the translators (separate agent and clean context, but same model), which may bias its scores.
