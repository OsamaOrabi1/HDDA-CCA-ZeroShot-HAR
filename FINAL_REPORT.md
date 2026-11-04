# Final report: linear sensor-description alignment and zero-shot HAR

Date: **5 November 2026**

Audited run: `e0aedf01b9d598ad07102447c008036e1a8f5ece9c9febfc55c20a09f0139361`

## Findings in plain words

Activity descriptions contain useful information about wearable sensor patterns. A linear map can use that information to recognize activities excluded from its training classes. MPNet text gives the highest observed average CCA accuracy: **55.46%**, against **28.33%** mean fold chance. All three sources beat their complete shuffled-description null after correction.

The regularized/PCA CCA family scores higher than minimal CCA on average, but **none of those improvements passes the planned Holm-corrected H3 test at 0.05**. The study therefore supports useful linear transfer, while it does not establish that this regularization/tuning family is necessary or reliably better.

These are 3- or 4-candidate unseen-activity decisions within each fold, not 18-way all-activity accuracy. Source rankings and CCA-versus-ridge differences below are descriptive; no new confirmatory source-comparison test was introduced after seeing the results.

## 1. Completion and evidence checks

All planned stages are complete: all three sources, the five published folds, ten random regroupings, 1,000 pairing permutations, nine held-out participants, and the supervised LDA reference. `full_study_complete` is true and was checked against the underlying records.

| Evidence | Audited count |
|---|---:|
| Observed outer-fold records | 165 |
| Observed model-prediction records (CCA/minimal/ridge) | 495 |
| H1 observed records | 3 |
| H1 permutation records (each contains ranks 2/3/5) | 3,000 |
| H2 null records | 150,000 |
| LOPO records | 135 |
| LOPO empty-test-fold skips | 6 |
| Supervised participant evaluations | 9 |
| Selected deterministic replay checks | 30 |

The audit verified the original code/input hashes, configuration, fold plan, run digest and numerical environment. It recalculated all observed/LOPO/LDA prediction metrics and confusion matrices, checked every permutation ID and assignment, and independently recalculated group means, p-values and Holm corrections. Selected observed, null and participant-held-out fits were replayed, including inner CCA selection. All checks passed.

Audit limits: null files do not store their window predictions, so all 150,000 null accuracies cannot be recomputed from saved predictions alone. Six selected null fits were replayed. Replays use the recorded implementation; the separate analytical CCA/ridge tests provide another numerical check. Consistency checks do not validate every modelling assumption or create new independent data.

## 2. Data and evaluation

- PAMAP2: 5,146 windows, 378 fixed statistics, 18 activities, nine restored participant identities.
- Inputs: 18 accelerometer/gyroscope axes plus six magnitudes; 5.21-second windows at 100 Hz, 0.10-second overlap.
- Descriptions: separate PE text (1,024 dimensions), frozen MPNet text (768), and PE video (1,024). No neural model was trained in this study.
- Each model is fitted on seen activities only. Three inner pseudo-unseen activity groups select among 36 CCA candidates. Scaling and PCA are fitted inside each appropriate training split.
- Primary score: macro recall within each unseen fold; average the five folds within a regrouping, then average the ten random regroupings. Published folds are reported separately.
- Chance is 1/4 or 1/3 depending on fold size; the equal five-fold average is 28.3333%.
- Standard deviation below describes variation across the ten dependent regroupings. It is not a confidence interval or variation across independent datasets.

See [the fixed methods](docs/METHODS.md) and [proposal/code review](docs/PROPOSAL_REVIEW.md) for exact preprocessing, rank, grid and protocol choices.

## 3. Primary transfer results: ten random regroupings

| Description source | Tuned CCA, mean ± SD | Minimal CCA | Ridge | Shuffled CCA mean | H2 pairing p, Holm |
|---|---:|---:|---:|---:|---:|
| PE text | 50.47 ± 5.81% | 48.53% | 49.55% | 28.39% | 0.002997 |
| MPNet text | 55.46 ± 4.89% | 51.81% | 52.61% | 28.19% | 0.002997 |
| PE video | 52.90 ± 5.18% | 50.59% | 48.46% | 28.06% | 0.002997 |

CCA is above chance and above the fully retuned shuffled-pairing null for all sources. All three H2 pairing p-values are 0.002997 after correcting across sources. The planned one-sided chance comparisons also pass correction (0.002930), but the overlapping regroupings make these Wilcoxon results sensitivity evidence rather than ten independent replications.

MPNet text is the highest-scoring observed CCA source. Its mean is 4.99 percentage points above PE text and 2.56 above PE video. Its CCA mean is 2.85 points above its ridge mean. These comparisons were not tested as new confirmatory hypotheses.

## 4. H1: rank-restricted shared structure

Statistic: sum of squared canonical correlations after retaining 2, 3 or 5 description PCs. The nine source/rank tests form one Holm family.

| Source | Description rank | True statistic | Null mean | Raw p | Holm p | Passes 0.05? |
|---|---:|---:|---:|---:|---:|---|
| PE text | 2 | 1.7284 | 1.4783 | 0.003996 | 0.019980 | Yes |
| PE text | 3 | 2.6102 | 2.2177 | 0.001998 | 0.011988 | Yes |
| PE text | 5 | 3.9995 | 3.6969 | 0.032967 | 0.131868 | No |
| MPNet text | 2 | 1.7527 | 1.4775 | 0.000999 | 0.008991 | Yes |
| MPNet text | 3 | 2.5875 | 2.2164 | 0.000999 | 0.008991 | Yes |
| MPNet text | 5 | 4.1638 | 3.6918 | 0.000999 | 0.008991 | Yes |
| PE video | 2 | 1.5710 | 1.4758 | 0.177822 | 0.213786 | No |
| PE video | 3 | 2.3472 | 2.2113 | 0.106893 | 0.213786 | No |
| PE video | 5 | 3.9015 | 3.6908 | 0.055944 | 0.167832 | No |

MPNet text passes at all three ranks. PE text passes at ranks 2 and 3, but not 5 after correction. PE video does not pass H1 at these predefined ranks. This does not prove that video descriptions lack every useful linear relation: H1 measures a particular all-class rank-restricted alignment, while H2 measures a tuned classifier's unseen-activity transfer.

The full-rank unregularized CCA spectrum also matches one-hot class-indicator CCA. The largest recorded invariance discrepancy across sources is 2.44e-15. This confirms why unrestricted CCA correlations alone cannot establish semantic alignment.

H1 supports low-rank text alignment. It does not by itself show that the smallest representation is optimal for classification.

## 5. H3: does the regularized/PCA family improve accuracy?

| Source | Mean CCA minus minimal CCA, percentage points | Groupings with positive difference | Raw paired p | Holm p | Supported improvement? |
|---|---:|---:|---:|---:|---|
| PE text | +1.94 | 7/10 | 0.232422 | 0.464844 | No |
| MPNet text | +3.65 | 7/10 | 0.027344 | 0.082031 | No |
| PE video | +2.31 | 6/10 | 0.322266 | 0.464844 | No |

MPNet has the clearest average gain (+3.65 points), and its unadjusted p-value is 0.027344. The planned corrected value is 0.082031, so it does not meet the 0.05 threshold. Do not report H3 as confirmed or describe this as proof that regularization has no effect.

This comparison changes PCA truncation, penalties and possibly rho weighting together. It is not an isolated experiment on one ridge penalty. Ten regroupings reuse the same 18 activities, which limits the strength of the signed-rank interpretation.

## 6. Published folds: a separate sensitivity view

| Source | Tuned CCA | Minimal CCA | Ridge |
|---|---:|---:|---:|
| PE text | 42.23% | 45.76% | 47.00% |
| MPNet text | 54.91% | 54.28% | 54.29% |
| PE video | 45.37% | 58.02% | 43.36% |

The published split can tell a different story. In particular, PE video's minimal CCA scores 58.02%, while its tuned CCA scores 45.37%. Seen-only model selection does not guarantee an improvement on every unseen grouping. This is a reason to retain the fixed regrouping analysis and report the negative cases, not choose whichever split is most favourable.

## 7. New-participant robustness and supervised reference

| Source | LOPO mean over participant/fold averages | Pooled LOPO class-macro recall (exploratory) |
|---|---:|---:|
| PE text | 43.96% | 41.29% |
| MPNet text | 58.02% | 58.40% |
| PE video | 48.05% | 43.28% |

The first column reproduces the planned participant summary. The second is a clearly labelled exploratory reaggregation of the same saved predictions: each window is counted once and the 18 class recalls are equally weighted. It is not a new model or independently validated experiment.

Coverage matters. Watching TV and car driving appear only for participant 101. They are unavailable for training when that person is held out. Participant 109 has only five represented activities in the prepared windows, so its test folds have much narrower observed class coverage than a participant with all 18. Empty folds are skipped and supported classes are explicit. Do not interpret a higher LOPO number than a record score as proof of improved generalization under an identical task.

The all-class supervised shrinkage-LDA reference reaches **79.21%** as the mean participant macro score. Its pooled class-macro score is 68.48%. It has labelled training activities and predicts among all 18 labels; it is not a matched upper bound for 3-/4-candidate zero-shot evaluation. Classes absent from all other participants cannot be learned by that reference.

## 8. Feature geometry and failure analysis

The standardized 378-feature covariance has numerical rank **372** at the recorded relative tolerance. Its condition number on the retained numerical support is **4.93e+07**; the full matrix is treated as singular. This confirms substantial collinearity, but collinearity alone does not establish an accuracy gain from a particular regularizer.

The following are the weakest and strongest MPNet CCA activities on the published folds. These recalls use only each activity's original fold candidates, not an 18-way classifier. Full per-class data, including LOPO, are in the audit JSON.

| Activity | Published-fold recall | Windows |
|---|---:|---:|
| standing | 0.00% | 361 |
| car driving | 0.00% | 105 |
| cycling | 3.51% | 313 |
| computer work | 14.50% | 600 |
| rope jumping | 93.26% | 89 |
| vacuum cleaning | 95.47% | 331 |
| running | 97.28% | 184 |
| Nordic walking | 98.04% | 358 |

Selected CCA settings over all 55 observed folds per source (published plus random):

| Source | X PCA choices: 32 / 128 / full | Y PCA choices: 3 / 5 / full | rho weighting enabled |
|---|---|---|---:|
| PE text | 24 / 12 / 19 | 5 / 14 / 36 | 45/55 |
| MPNet text | 31 / 5 / 19 | 8 / 17 / 30 | 44/55 |
| PE video | 29 / 4 / 22 | 1 / 12 / 42 | 49/55 |

Canonical coefficient norms in the existing weight plots are expressed in original feature units. They are sensitive to units and correlated predictors; do not label the largest coefficient as a uniquely important physical cause.

## 9. Conclusions and limits

1. **H1: supported for low-rank text alignment**, with the source/rank qualifications above. It is not supported for PE video at these three predefined ranks.
2. **H2: supported within this fixed PAMAP2 evaluation** for all three sources, including the fully retuned pairing null.
3. **H3: not confirmed after the planned correction.** Positive average gains remain uncertain and do not justify a claim of necessity or reliable superiority.
4. **MPNet text is the best observed CCA source**, descriptively. The same data were used to compare sources, so that ranking needs external validation before a general claim.
5. The study concerns linear structure in fixed features, few activities and dependent regroupings. It does not establish nonlinear limitations, all-activity deployment accuracy, superiority to unmatched neural benchmarks, or generalization to new datasets.

No extra experiment is required to finish the planned course study: complete the written scientific presentation using these audited outcomes. Optional next tests should address participant/class coverage and isolate regularization effects, or validate a fixed method on another dataset. See [the next-stage plan](docs/NEXT_STAGE_PLAN.md). Do not rerun or expand the old test search until a favourable H3 p-value appears.

## 10. Reproducibility and files

- [Readable audit](reports/final/AUDIT.md) and [full audit/derived metrics](reports/final/AUDIT.json).
- [Primary metric table](reports/final/main_metrics.csv), [saved summary](reports/final/summary.json), [all grouping scores](reports/final/transfer.csv), and [original run manifest](reports/final/run.json).
- [Figures](reports/final/figures/) and [reproducibility notebook](notebooks/HDDA_CCA_Study.ipynb).
- The complete final `results/full` tree is preserved in `artifacts/final_results_2026-11-05.zip`, with an adjacent file/SHA256 manifest. The earlier partial archive remains historical evidence.
- Raw data, numerical inputs, original implementation and configuration remain unchanged. New audit/report scripts are separate from the recorded numerical code.

To recheck the completed local run:

```powershell
.\.venv\Scripts\python.exe scripts\audit_results.py --replay
.\.venv\Scripts\python.exe scripts\build_final_report.py
```

The audit does not rerun the full 150,000-fit null. It reads every saved null record and replays the fixed sample described above. Extracted results must match the original environment/path/code identity before trying to resume or rerun stages; never bypass the run guards.
