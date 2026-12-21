# A/B test 2: judge model (sonnet vs haiku)

**One change only:** the judge model. Same prompt (`versions/judge.md`), same inputs, no new
translations; haiku re-judged the final texts already in `runs/log-A_full.jsonl`.

**H0:** the haiku judge agrees with the human labels as well as the sonnet judge does.

## Agreement with the human (the 40 rows of `human_full.csv`, label `human_a`)

| judge | correct vs human | accuracy |
|---|---|---|
| sonnet | 37/40 | 92.5% |
| haiku | 32/40 | 80.0% |

- Paired exact McNemar test: sonnet-right/haiku-wrong = 6, haiku-right/sonnet-wrong = 1
  (discordant pairs: 7). **p = 0.125** (two-sided; exact, so the seed does not matter).
- Effect size: accuracy difference haiku − sonnet = **-12.5%**
  (-5 rows of 40).
- Haiku replies that could not be parsed as a verdict (counted as wrong): 0.

## Score difference over all 161 ok rows (haiku − sonnet, judge_score 1-5)

- Mean score: sonnet 1.96, haiku 1.58. Mean paired difference **-0.373**
  (sd 0.579, Cohen's d_z = -0.64).
- Paired sign-flip permutation test (seed 0, 20,000 permutations): p < 0.0001.
- The two judges give the same meaning_preserved verdict on 143/161 rows (88.8%).


## Tokens, cost, time (judge calls only)

| judge | usage |
|---|---|
| sonnet | 1,198,686 in / 41,691 out tokens, $2.069, 13.5 min of judge-call time (161 calls) |
| haiku | 5,940,512 in / 173,376 out tokens, $0.260, 24.2 min of judge-call time (161 calls) |

Time is the sum of the individual call durations (4 calls ran in parallel). Token counts include cache reads, and cost and time depend on the prompt-cache state at the time, so they are not a strictly like-for-like comparison.

## Conclusion

Haiku matched the human on 80% of the 40 labelled rows against sonnet's 92.5% (-5 rows, exact McNemar p = 0.125), so H0 is not rejected at this sample size, but haiku also scores 0.37 points lower on average over all 161 rows (p < 0.0001) at about 13% of sonnet's judge cost.

*Caveat: only 40 labelled rows (one human rater), so the McNemar test has little power.*
