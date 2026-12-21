# Evals: noisy round-trip translation (EN→FR→HE→EN)

## 1. Setup
- **Agents:** `translator-fr` (EN→FR), `translator-he` (FR→HE), `translator-en` (HE→EN), each a `claude -p` call with a system prompt, model **haiku**. The judge uses **sonnet** and gets original + final + cosine/Levenshtein metrics.
- **Prompts:** version A = one-line "translate, output only the translation" ([`versions/A`](versions/A)); version B = role + silently list names/numbers/dates/negations + check + output only ([`versions/B`](versions/B)); same [judge](versions/judge.md).
- **Test set:** 4 English texts of 82–95 words ([`texts/`](texts)): abstract, news item, informal blog, report with a date and a name.
- **Noise grid:** none, char 20%, char 40%, word 20%, word 40%; seed 42, applied only before `translator-fr` ([`noise.py`](noise.py)). 20 loops per version, logs in [`runs/`](runs).

## 2. Results
Mean judge score (1–5) / cosine, REFUSED rows excluded (A: `t1 word 0.4`, B: `t1 char 0.4`):

| noise | A judge | B judge | A cos | B cos |
|---|---|---|---|---|
| none | 2.75 | 4.00 | 0.88 | 0.96 |
| char 20% | 2.25 | 2.50 | 0.85 | 0.87 |
| char 40% | 1.50 | 1.67 | 0.71 | 0.77 |
| word 20% | 1.25 | 1.00 | 0.59 | 0.39 |
| word 40% | 1.00 | 1.00 | 0.47 | 0.22 |

- Data: [`A.csv`](results/A.csv), [`B.csv`](results/B.csv); plot: [`noise-A.png`](results/noise-A.png) (word noise hurts more than char noise).
- Judge vs 10 human labels: judge 10/10 correct, cosine≥0.85 9/10 (one FP, id 9) — [`confusion.md`](results/confusion.md).
- A vs B (18 pairs, one-sided permutation test): judge +0.33, p=0.122; cosine −0.065, p=0.854. **H0 not rejected** — [`ab.md`](results/ab.md).

## 3. When does each metric lie?
- **Cosine:** high when typos or a changed name/negation leave the topic intact (id 9: 0.868 but meaning lost); low for a faithful but reworded translation.
- **Levenshtein:** measures surface text, so a lost "not" barely moves it, and it even rose under 20% char noise (0.68→0.74).
- **Judge:** one sample from one model on a coarse scale; it gave a clean run a 2 while marking it preserved, and its agreement with humans rests on only 10 labels.

## 4. 10/90 audit (from the logs, which hold the per-step split the CSVs lack)
| | calls | input tok | output tok | cost |
|---|---|---|---|---|
| **Product:** A translators | 58 | 94.7k | 44.5k | $0.041 (8%) |
| **Testing:** judge A+B | 38 | 57.7k | 16.9k | $0.400 |
| Testing: B translators | 57 | 226.5k | 62.1k | $0.067 |
| Testing: refused/failed calls | 3 | n/a | n/a | $0.013 |
| **Testing total** | | 284k+ | 79k+ | **$0.479 (92%)** |

Token counts include cache tokens. Testing is about 92% of the cost, mostly because sonnet judges the output of cheap haiku calls.

## 5. Limits
Only 4 texts, 10 human labels (2 positives), and 1 repeat per cell, so no run-to-run variance is known. Two loops were refused. The judge is the same model family as the translators.

## 6. Next steps
1. Add more texts and repeat each cell 3×, so the A/B test has the power to detect an effect.
2. Label 30+ rows by hand, balanced between kept and lost.
3. Check why B's cosine is much lower under word noise (0.39 vs 0.59 at 20%) while it is higher with no noise or char noise.
4. Handle refusals, for example by retrying or logging them as their own outcome.
5. Try cheaper judging: haiku as judge, or sonnet only when cosine and Levenshtein disagree.

---

# Bonus: scaled-up experiment (6 texts incl. Hebrew, 198 loops)

Done **individually**. The assignment asked for two human raters; the lecturer allowed adapting the bonus to individual work, so there is one human rater (`human_a`) and the **judge's `meaning_preserved` serves as the second rater**.

## B1. Setup
- **Texts:** 6 ([`texts/`](texts)): t1–t4 as before, plus `t5` (English, marketing, 79 words) and `t6` (**Hebrew**, marketing, 63 words). All names fictitious.
- **Loops:** English texts EN→FR→HE→EN; the Hebrew text HE→EN→FR→HE. The same three version-A translator prompts cover both orders, so no new prompts were needed ([`versions/A`](versions/A)). Translators haiku, judge sonnet with `versions/judge.md`.
- **Noise:** none, then char and word noise at 10/20/30/40/50% (11 conditions), seeds **42, 43, 44**, applied before the first translator. [`noise.py`](noise.py) now also handles Hebrew (Hebrew keyboard neighbours, Hebrew filler words); English output is byte-identical to before for the same seeds.
- **Grid:** 6 texts × 11 conditions × 3 seeds = **198 loops**, 4 workers, ~19 min. [`run_loop.py --full`](run_loop.py) is resumable and writes [`A_full.csv`](results/A_full.csv) and [`runs/log-A_full.jsonl`](runs).
- **Refusals:** a refused step is retried once; a second refusal is recorded as a `REFUSED` row. Result: **161 ok, 37 REFUSED**. All refusals are in noisy conditions (none in the 18 noise-free loops, none for Hebrew t6): char 0/18 up to 30%, then 3/18 at 40% and 11/18 at 50%; word 6/18 at 30%, 8/18 at 40%, 9/18 at 50%.

## B2. Noise chart
![Metrics vs noise, mean ± sd over texts and seeds](results/noise-A_full.png)

Mean ± sd over texts and seeds, REFUSED rows excluded ([`plot.py A_full`](plot.py)):

| noise | char cosine | char judge (1–5) | char refused | word cosine | word judge (1–5) | word refused |
|---|---|---|---|---|---|---|
| 0% | 0.92 ± 0.07 | 3.39 ± 0.85 | 0/18 | 0.92 ± 0.07 | 3.39 ± 0.85 | 0/18 |
| 10% | 0.90 ± 0.09 | 3.17 ± 0.79 | 0/18 | 0.82 ± 0.09 | 1.67 ± 0.84 | 0/18 |
| 20% | 0.87 ± 0.07 | 2.28 ± 0.83 | 0/18 | 0.70 ± 0.15 | 1.39 ± 0.85 | 0/18 |
| 30% | 0.80 ± 0.13 | 2.11 ± 0.90 | 0/18 | 0.61 ± 0.06 | 1.00 ± 0.00 | 6/18 |
| 40% | 0.69 ± 0.15 | 1.47 ± 0.52 | 3/18 | 0.54 ± 0.14 | 1.10 ± 0.32 | 8/18 |
| 50% | 0.42 ± 0.20 | 1.00 ± 0.00 | 11/18 | 0.62 ± 0.23 | 1.22 ± 0.44 | 9/18 |

Word noise hurts the judge score far more than char noise (1.67 vs 3.17 already at 10%). Survivor bias: where many loops are refused (≥30%), the means describe only the survivors; word-50% cosine rises slightly for this reason.

## B3. Human labels and agreement
- 40 `ok` rows picked with seed 7, stratified over text × noise type (all 6 texts incl. t6; none 13, char 13, word 14; every level) ([`pick_human_full.py`](pick_human_full.py), [`human_full.csv`](results/human_full.csv), key in [`human_key_full.csv`](results/human_key_full.csv)). I labelled `human_a` (meaning kept: yes/no): 20 yes, 20 no.
- **Human vs judge:** agreement **37/40 = 92.5%**, Cohen's kappa **0.850** (almost perfect). Three disagreements: id 7 (t5 char 0.3, human yes / judge no), id 10 (t6 no noise, human no / judge yes), id 19 (t1 no noise, human yes / judge no; the final text begins with a stray `<div dir="rtl">`). See [`agreement.md`](results/agreement.md).

## B4. Cosine threshold
Sweep 0.60–0.95 against `human_a` ([`threshold.py`](threshold.py), [`threshold.md`](results/threshold.md)):

![FP and FN vs cosine threshold](results/threshold.png)

- **Chosen: 0.94 (FP = 1, FN = 10).** FP (cosine says kept, human says lost) is costlier: a translation that lost its meaning would reach readers, while an FN only means an extra check of a good translation. As FP can only fall and FN only rise with the threshold, I took the lowest threshold with the fewest FP.
- **No threshold reaches FP = 0:** one human-lost row (t6, no noise, seed 43) has cosine 0.9716. Cosine cannot catch a meaning change that stays close in embedding space.
- **The price is high:** FN = 10 of the 20 good translations. For comparison 0.90 gives FP = 2, FN = 6. Cosine alone is not a safe gate; the judge or a human check is still needed.

## B5. A/B tests
Summary in [`ab.md`](results/ab.md).
1. **Prompt A vs B** (18 pairs): H0 "B is not better than A". Judge score +0.33, **p = 0.122**, effect size 0.37; cosine −0.065, p = 0.854. **H0 not rejected.**
2. **Judge haiku vs sonnet** (only the judge changed, same prompt, no new translations; [`judge_haiku.py`](judge_haiku.py), [`ab_judge.py`](ab_judge.py), [`ab_judge.md`](results/ab_judge.md)): H0 "haiku agrees with the human as well as sonnet". Accuracy vs `human_a` 80.0% (haiku) vs 92.5% (sonnet), exact McNemar **p = 0.125**, effect −12.5 points (−5 of 40 rows). **H0 not rejected.** Over all 161 ok rows haiku scores 0.37 lower (p < 0.0001, d_z = −0.64) at about 13% of sonnet's judge cost, so it is a harsher judge.

Both tests are underpowered (18 pairs; 40 rows, one rater): "not rejected" means "not shown".

## B6. 10/90 audit (bonus, from the logs; [`audit.py`](audit.py))
**Product** = the translator calls of the 198 loops. **Testing** = the sonnet judge, the haiku re-run, and refused calls.

| | calls | input tok | output tok | call-minutes | cost |
|---|---|---|---|---|---|
| **Product:** translators (haiku) | 487 | 3.30M | 404k | 55.0 | $0.386 |
| Testing: judge, sonnet (A_full) | 161 | 1.20M | 42k | 13.5 | $2.069 |
| Testing: judge, haiku re-run | 161 | 5.94M | 173k | 24.2 | $0.260 |
| Testing: refused calls (est.) | 89 | n/a | n/a | ~0 | ~$0.049 |
| **Testing total** | 411 | 7.14M+ | 215k+ | 37.7 | **$2.379** |

- **Testing is 86% of the cost** (product 14%), 67% of the tokens and 41% of the call-minutes. The product is cheap haiku translation; the cost sits in the sonnet judge. Using haiku as the judge cuts judge cost about 8× but it judges differently (B5).
- Token counts include cache reads. Minutes are summed call durations (4 calls ran in parallel; wall time was 2.8 + 18.9 min for the loops and 9.2 min for the haiku re-run). Refused calls log no tokens or cost, so their cost is estimated at the $0.00055 average of the 4 refusals that did record it (89 refused calls: 4 from the first t1 run, 48 first refusals and 37 second refusals in the full run).

## B7. Limits
One human rater with 40 labels (kappa and McNemar are rough); the second rater is the judge, which is from the same model family as the translators. Refusals remove the harshest conditions from the means. The 0.94 threshold hinges on one row. Costs depend on prompt-cache state.
- **Haiku-judge arm:** the judge is the same model as the translators (haiku). It is a separate agent with a clean context, but the same model, which may bias its scores.
