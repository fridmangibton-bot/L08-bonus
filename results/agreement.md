# Human vs judge agreement

## Note on the raters

The assignment asked for **two human raters** (human_a and human_b). The lecturer said the
bonus is done **individually**, so there is only one human rater here. The **judge's
`meaning_preserved` verdict is used as the second rater** instead of human_b. This measures
how well the judge matches one human; it is not human inter-rater agreement.

## Result (40 rows, all `ok`, none REFUSED)

- Agreement: **37/40 = 92.5%**
- Cohen's kappa: **0.850** (almost perfect); chance agreement p_e = 0.500
  (human yes-rate 50.0%, judge yes-rate 47.5%)

| | judge yes | judge no |
|---|---|---|
| **human yes** | 18 | 2 |
| **human no** | 1 | 19 |

Disagreements: 3 (human yes / judge no: 2; human no / judge yes: 1).

## Disagreements

| id | text | noise | level | seed | human | judge | judge score | cosine | final (start) |
|---|---|---|---|---|---|---|---|---|---|
| 7 | t5 | char | 0.3 | 43 | yes | no | 2 | 0.7259 | rightwep Outdoor launched its Pass subscription program in March 2024. It offered members free delivery, early access to seasonal collections, and a 15% discoun… |
| 10 | t6 | none | 0.0 | 43 | no | yes | 3 | 0.9716 | לקחה החברה „נחל הזהב" קמפיין חדש לקפה בינואר 2024 תחת הסלוגן „הבוקר הטוב מתחיל כאן". במסגרת הקמפיין חולקו 25,000 דוגמיות בתחנות הרכבת, והמכירות בחנויות הרשת עלו… |
| 19 | t1 | none | 0.0 | 42 | yes | no | 3 | 0.9235 | <div dir="rtl"> This study examines how customized email subject lines affect consumer engagement in direct-response marketing. Through a randomized experiment … |
