# Next-stage plan after the completed PAMAP2 study

Date: 5 November 2026

## Decision

**The planned course study is complete. No new experiment is required to finish its report.** The data support linear unseen-activity transfer; MPNet text gives the highest observed CCA score. The planned corrected tests do not establish an advantage of the regularized/PCA family over minimal CCA.

Finish the course submission using [the audited final report](../FINAL_REPORT.md). Optional runs should answer a new question. Do not expand the old test search until H3 becomes significant. Keep the original numerical implementation, configuration and completed results unchanged. New stages need separate scripts, settings, output directories and provenance.

## Already completed after the run

- Every planned H1/H2 record and permutation assignment checked.
- All observed/LOPO/LDA prediction metrics independently recomputed.
- Group means, raw p-values and Holm corrections independently recalculated.
- Thirty selected model/null/participant replay checks passed.
- Per-class failure summaries and a pooled class-balanced reaggregation of the existing LOPO predictions added to the audit.

These validate and describe the existing evidence; they are not new independent confirmation experiments.

## Priority 1: explain failure cases using saved predictions

Question: why do some activities transfer well while others are never or rarely recognized?

MPNet CCA's published-fold recall is 0% for standing and car driving and 3.51% for cycling, while running and Nordic walking exceed 97%. Inspect these cases without changing the original evaluation.

1. Use `reports/final/AUDIT.json` and the confusion matrices to identify which candidate receives each failed activity's predictions. Show support and exact fold candidates.
2. Summarize predicted-class shares per fold to detect candidate descriptions that attract many windows (hubness).
3. Compare each activity's published and saved LOPO recalls. Check participant coverage before attributing failures to feature quality.
4. If canonical scores/prototype norms are needed, replay a fixed fit without searching new settings. Label this post hoc diagnostic analysis.

Suggested new utility: `scripts/analyze_failures.py`, writing to `reports/stage2_diagnostics/`. It should produce class tables and exploratory plots, not select a new best model or replace primary results. No full null rerun is needed. One person can do this.

## Priority 2: match the participant-held-out linear baselines

Question: does CCA offer useful new-participant performance relative to minimal CCA and ridge under identical conditions?

The original LOPO stage runs tuned CCA only. Supervised LDA uses a different labelled task. Participant 109 has only five represented activities, and watching TV/car driving have only participant 101. Participant/fold means and pooled class-macro recall can therefore differ substantially.

Prespecify this new design before fitting:

- Reuse the nine held-out participants, five published unseen groups, feature table, description vectors and training masks.
- Add minimal CCA and ridge predictions with the same participant exclusion and candidate descriptions as existing CCA. Ridge selection stays inside seen activities of training participants.
- Report every method with identical pooled class-macro aggregation, per-person/per-class results, supports and unavailable-training-class flags. Keep the original participant/fold mean alongside it.
- Define a sensitivity score for activities present in at least three participants. In the current prepared data this excludes watching TV, car driving and playing soccer. Keep the original candidate sets and fits; restrict only which true activities contribute to this sensitivity score, so fewer candidates do not make the task easier. Derive its chance value from the included classes' candidate sizes.
- Treat this already inspected dataset's comparisons as exploratory; do not relabel new post hoc p-values as confirmation of the original H3.

Suggested new files: `configs/stage2/lopo_baselines.json`, `scripts/run_stage2_lopo_baselines.py`, and `results/stage2_lopo_baselines/`. The runner should verify any reused CCA records, produce a new manifest, and audit participant separation, common test indices/candidates, nested tuning and metric reconstruction. It should not mix records into the original run identity.

Completion: a matched table separating method differences from participant, class-coverage and aggregation effects. No automatic repeat of the 150,000-fit null is needed for this descriptive comparison.

## Priority 3: isolate regularization if H3 is a research focus

Question: which change, if any, explains the positive average CCA-minus-minimal differences?

The current family changes PCA truncation, penalties and sometimes rho weighting. The MPNet gain is +3.65 percentage points, but Holm p=0.082031. That is not a confirmed improvement and does not isolate a single regularizer.

Controlled arms could be minimal full-rank CCA, X ridge only, Y ridge only, both-side ridge, X PCA only, and Y PCA only. Hold other choices fixed for each comparison. Specify numerical floors, finite grids, tuning budgets, paired contrasts and correction families before running. Do not choose the strongest arm from test results and describe it as prespecified confirmation.

Use a separate `configs/stage2/regularization_ablation.json` and `results/stage2_regularization/`. PAMAP2 results remain exploratory because this follow-up was motivated by them. More regroupings do not create independent activities or datasets. Completion is a clear effect/stability analysis and a frozen method for later external validation, including negative results if that is what occurs.

## Strongest optional extension: external validation

For a claim beyond this course study, validate a frozen method on a new dataset, such as MHEALTH, rather than continue searching PAMAP2.

- Declare PAMAP2 the development dataset and disclose that MPNet was selected after comparing these results.
- Freeze feature definitions, adaptation rules, candidate protocol, grids and metric before seeing new test outcomes.
- Adapt channels to the actual dataset; do not force PAMAP2's 378-feature shape or participant IDs onto it.
- Verify class names/description matching and preserve training/seen-only preprocessing and tuning.
- Include ridge and coverage checks; assess the dataset's own participant/activity limitations.

This requires dataset-specific preparation and tests. No external-dataset experiment has been started here.

## Order and ownership

1. Finish and submit the audited original study.
2. For a clearer explanation, do Priority 1 with saved data.
3. For stronger participant evidence, do Priority 2.
4. For a regularization mechanism study, prespecify Priority 3.
5. For broader claims, prioritize external validation over further PAMAP2 search.

One person can operate these sequentially. In a three-person team, split failure analysis/reporting, methods/ablation review, and participant-baseline execution/audit, with one owner per run directory. None of the optional new fits has been executed yet.
