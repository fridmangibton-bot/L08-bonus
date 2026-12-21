# A/B test: is version B better than version A?

**H0:** B is not better than A (mean paired difference B - A <= 0). One-sided paired permutation test, 10,000 random sign flips, seed 0.

| metric | n pairs | mean A | mean B | mean diff (B-A) | p (one-sided) | effect size (diff/sd) |
|---|---|---|---|---|---|---|
| judge_score | 18 | 1.778 | 2.111 | +0.333 | 0.1220 | 0.37 |
| cosine_sim | 18 | 0.708 | 0.643 | -0.065 | 0.8535 | -0.27 |

**Conclusion:** We cannot reject H0 at alpha=0.05: no significant evidence that B beats A (judge_score p=0.122, cosine_sim p=0.854).
