# Verdant permit-intake completeness eval: report

> **SYNTHETIC.** SYNTHETIC DATA: fictional permit applications and a simulated intake flagger generated for evaluation only. Not real Verdant, municipal or applicant data; not a model of any real jurisdiction's code.

- Applications: 600  |  seed: 42  |  dataset sha256: `86022e00bb82cd02fab0d7d46e42d04631d096b55fd886081fb50791d2757f17`

## Overall (micro)

| TP | FP | FN | precision | recall | F1 | macro F1 |
|---|---|---|---|---|---|---|
| 332 | 75 | 71 | 0.8157 | 0.8238 | 0.8198 | 0.7772 |

## Per issue

| issue | TP | FP | FN | precision | recall | F1 |
|---|---|---|---|---|---|---|
| missing_doc | 87 | 3 | 5 | 0.9667 | 0.9457 | 0.956 |
| setback_violation | 30 | 5 | 35 | 0.8571 | 0.4615 | 0.6 |
| height_violation | 119 | 10 | 19 | 0.9225 | 0.8623 | 0.8914 |
| parking_shortfall | 24 | 39 | 1 | 0.381 | 0.96 | 0.5455 |
| expired_survey | 39 | 3 | 3 | 0.9286 | 0.9286 | 0.9286 |
| inconsistent_address | 33 | 15 | 8 | 0.6875 | 0.8049 | 0.7416 |

## Staff / applicant burden

- False flags per application: 0.125
- Applications with >=1 false flag: 0.1217
- Missed-issue rate (FN / true issues): 0.1762
- Applications with >=1 missed issue: 0.1083

## Calibration

ECE (10 bins): **0.0859**  |  Brier: 0.1159  |  flags: 407

| bin | count | mean conf | accuracy | gap |
|---|---|---|---|---|
| [0.5, 0.6) | 14 | 0.5386 | 0.2857 | -0.2529 |
| [0.6, 0.7) | 41 | 0.6466 | 0.2683 | -0.3783 |
| [0.7, 0.8) | 102 | 0.7481 | 0.7745 | 0.0264 |
| [0.8, 0.9) | 117 | 0.8553 | 0.8974 | 0.0421 |
| [0.9, 1.0) | 133 | 0.9377 | 1.0 | 0.0623 |

## Recommendations

1. Under-flagging on setback_violation: recall 0.462 (35 missed). Add near-threshold test cases and check which rule version the checker applies.
2. Over-flagging on parking_shortfall: precision 0.381 with 39 false flags. Tighten the rule or route these flags to staff review before they reach applicants.
3. Over-flagging on inconsistent_address: precision 0.688 with 15 false flags. Tighten the rule or route these flags to staff review before they reach applicants.
4. Ordinance drift on setback_violation: recall 0.700 under v1 vs 0.356 under v2 (delta -0.344). Pin rule thresholds to each application's ordinance version and keep a regression set per ordinance release.
5. Confidence is miscalibrated: ECE 0.086; worst bin [0.6, 0.7) has mean confidence 0.647 vs accuracy 0.268 over 41 flags. Recalibrate (e.g. per-issue isotonic/histogram binning) before using confidence for routing.
6. Review-queue threshold 0.90 keeps the auto-surfaced false-flag rate at 0.000 (target <= 0.020) with 32.7% of flags auto-surfaced and 45.67 human reviews per 100 applications.
7. Staff/applicant burden baseline: 0.125 false flags per application; 17.6% of true issues missed. Track both per release.
