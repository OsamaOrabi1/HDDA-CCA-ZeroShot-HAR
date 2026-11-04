# Completed-run audit

Date: 2026-11-05

Status: **PASSED**

Run ID: `e0aedf01b9d598ad07102447c008036e1a8f5ece9c9febfc55c20a09f0139361`

## Coverage

| Record type | Checked |
|---|---:|
| h1_observed | 3 |
| h1_permutations | 3,000 |
| observed_method_predictions | 495 |
| observed_folds | 165 |
| h2_null_records | 150,000 |
| lopo_records | 135 |
| lopo_skips | 6 |
| supervised_people | 9 |

## Checks

- Original code/input hashes, run digest, fixed settings, fold plan and numerical environment match.
- All saved observed, LOPO and supervised metrics/confusion matrices recomputed from predictions.
- Every H1/H2 permutation index and complete assignment checked against the fixed seed.
- Group averages, raw p-values and Holm corrections independently recomputed.
- Selected deterministic replay checks: 30.

## Limits

- All observed/LOPO/LDA prediction metrics and all saved H1/H2 statistics/assignments were audited. Null predictions are not stored; only selected null accuracies were replayed.
- Selected replays use the original implementation, not an independent implementation of CCA. Analytical covariance/ridge tests provide a separate numerical cross-check.
- This checks artifact consistency and selected deterministic reproduction; it does not create independent participants/activities or prove the study's assumptions.
