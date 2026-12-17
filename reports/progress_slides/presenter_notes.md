## 1. Zero-shot activity recognition

Explain zero-shot simply: recognize an activity whose sensor examples were excluded from training, using its description. This deck reports a completed, audited course study. Main slides 1-17 tell the story. Slides 18-22 provide supporting details for questions.
Sources: reports/submission/main.tex; reports/final/AUDIT.json.
Run: e0aedf01b9d598ad07102447c008036e1a8f5ece9c9febfc55c20a09f0139361

## 2. Can descriptions help recognize a new activity?

Use published fold 2 as an example. Training uses the other 14 activities. Walking, sitting, rope jumping and descending stairs are absent from sensor training. Test descriptions are available, and prediction selects among these four classes. Labels remain available only to evaluate predictions.

Sources: E:\Courses\HDDA\project\reports\final\AUDIT.json; E:\Courses\HDDA\project\reports\final\summary.json
Run: e0aedf01b9d598ad07102447c008036e1a8f5ece9c9febfc55c20a09f0139361
Motivation: labelled wearable recordings must be collected for new activities and users. The study asks whether frozen descriptions can reduce that requirement. This is a research motivation, not evidence of deployment readiness.

## 3. The data: wearable signals and activity descriptions

PAMAP2 has nine restored participant identities and 18 activities. This preparation yields 5,146 windows and 378 fixed features. We retain accelerometer and gyroscope signals from hand, chest and ankle at 100 Hz. Each window is 5.21 seconds. Frozen PE text and video vectors have 1,024 dimensions; MPNet text has 768. No neural model is trained. UCI source: https://archive.ics.uci.edu/dataset/231/pamap2+physical+activity+monitoring

## 4. Learn the link using seen activities only

The classifier aligns sensor statistics and repeated class-description vectors. Training-only standardization and PCA are followed by regularized CCA or ridge. CCA finds correlated directions. Test windows and candidate descriptions are mapped into the canonical space, then compared by cosine similarity. The prediction is among only the unseen fold candidates. Three inner pseudo-unseen groups choose settings without outer test labels.

## 5. Three questions guide the experiment

H1 tests whether the sum of squared canonical correlations is unusually large for true activity-description pairs after restricting description PCA to ranks 2, 3 or 5. H2 tests recognition of unseen activities above chance and a fully retuned shuffled-description null. H3 tests tuned regularized/PCA CCA against fixed full-rank minimally regularized CCA using paired grouping differences. H3 changes a family of settings, not just one penalty.

Sources: E:\Courses\HDDA\project\reports\final\AUDIT.json; E:\Courses\HDDA\project\reports\final\summary.json
Run: e0aedf01b9d598ad07102447c008036e1a8f5ece9c9febfc55c20a09f0139361
The three hypothesis statements describe the expected directions. The subsequent results distinguish supported and unconfirmed outcomes. H3 compares several jointly changed settings, so it cannot isolate the effect of ridge regularization.

## 6. We test many fixed activity splits

There are five published folds plus ten random regroupings of the same 18 activities, each with fold sizes 4,4,4,3,3. Thus there are 55 observed folds per source. Primary statistics use the ten random-group means. Every outer fit performs three inner pseudo-unseen groups over a 36-candidate CCA grid. Mean fold chance is (3x1/4 + 2x1/3)/5 = 28.3333%. These regroupings reuse activities and windows, so they are dependent sensitivity cases.

## 7. H1: text descriptions show low-rank alignment

The plot shows MPNet at rank 3: correct pairing is beyond every sampled null statistic. Holm correction uses all nine source/rank combinations. MPNet passes at ranks 2,3,5. PE text passes at ranks 2 and 3, but not 5. PE video passes none at these ranks. H1 is an all-class rank-restricted alignment test and does not itself establish transfer. Backup slide 18 gives all raw/adjusted p-values.

## 8. H2: descriptions help recognize unseen activities

Native chart values are literal audited means across ten random regroupings. They are fractions displayed as percentages. Chance is the equal five-fold average, not 1/18. MPNet is the best observed CCA source, but a separate source-superiority test was not prespecified. The task has only three or four unseen candidates per fold. SD over dependent regroupings is reported in the paper, not shown as an independent-data confidence interval here.

## 9. Correct pairings beat the shuffled-description null

Each distribution uses 1,000 permutations. Each permutation repeats nested selection and all 50 random outer folds. A single permutation reassigns all 18 descriptions consistently across training, validation and unseen candidates, and is shared across sources and folds. Raw p-values are 0.001998 for PE text and 0.000999 for MPNet and video. Holm-adjusted H2 pairing p is 0.002997 for every source. Null predictions are not stored, so independent auditing checks all records plus selected full replays.

## 10. H3: the regularization gain remains uncertain

The mean differences between tuned CCA and minimal CCA are +1.94,+3.65,+2.31 percentage points. All corrected p-values exceed 0.05. MPNet raw p=0.027344 becomes Holm p=0.082031. The plot shows every MPNet paired grouping difference, including three negative cases. This is not evidence of equivalence or no effect. The comparison changes PCA, penalties and possibly rho weighting together.

## 11. Simple linear baselines remain competitive

All values are means over the same ten random regroupings. CCA, minimal CCA and ridge use identical outer candidate sets. Ridge has its own seen-only inner alpha selection. CCA mean is higher here, but no additional confirmatory CCA-versus-ridge hypothesis was specified. For MPNet: tuned CCA55.46%, minimal51.81%, ridge52.61%.

## 12. One activity split can reverse the ranking

This is the PE-video source. Published CCA45.37% is below published minimal CCA58.02%. Over random regroupings the means reverse: tuned52.90% versus minimal50.59%. Seen-only tuning can still generalize poorly to a particular unseen grouping. Do not select the favourable split after looking at its result.

## 13. Held-out people have unequal activity coverage

The main curve is MPNet LOPO: training and tuning exclude the test participant. Planned source means are PE text43.96%, MPNet58.02%, PE video48.05%. Participant109 has only five represented activities and obtains a high score on that narrower coverage. TV and car driving only occur for101, so those activities are absent from training when101 is held out. Six empty test folds are explicit skips. This is not an identical task across participants.

## 14. Good average accuracy hides severe failures

These are per-class MPNet CCA recalls on the published class folds. Standing and car driving0%, cycling3.51%, vacuum95.47%, running97.28%, Nordic98.04%. Each activity has its own fixed three- or four-candidate fold. The result suggests post hoc confusion/hubness diagnosis, not tuning new settings until these test results improve.

## 15. Supervised LDA provides a separate reference

Shrinkage LDA learns from the other participants with available labels and predicts among all18 activity labels. It is a different task from restricted unseen-candidate CCA. Mean participant macro accuracy79.21%; pooled class-macro68.48%. Both summarize the same saved predictions differently. Missing classes in training cannot be learned, notably TV/driving for person101. Directly ranking LDA against 3-/4-candidate ZSL would be misleading.

## 16. The code and saved evidence have been checked

The17 exact automated checks are listed on slide22 and in tests/test_science.py plus tests/test_results_audit.py. They cover feature count/FFT energy, sensor columns, segmentation/windowing, CCA direct covariance algebra, unrestricted invariance, semantic rank restriction, training-only preprocessing, direct ridge solving and full unseen-vector norms, folds/chance/statistics, macro weighting and rejection of corrupted evidence. Independent audit verified all150000H2 records,3000H1 permutations and495observed model/prediction records, plus LOPO/LDA metrics. Thirty selected deterministic replay checks passed. Replays use the original implementation, not a wholly independent CCA implementation.

## 17. What we found and what comes next

The planned course study is complete, including code, fixed experiments, result audit, notebook and21-page report with17figures. Supported: rank-restricted text alignment and transfer above the full pairing null for all three sources. Unconfirmed: a reliable regularized/PCA advantage over minimal CCA after correction. Optional next work is failure diagnosis using saved records, matched participant-held-out baselines, and external validation of a method frozen after PAMAP2 development. No follow-up fits have been run.

Sources: E:\Courses\HDDA\project\reports\final\AUDIT.json; E:\Courses\HDDA\project\reports\final\summary.json
Run: e0aedf01b9d598ad07102447c008036e1a8f5ece9c9febfc55c20a09f0139361
Updated agenda: detailed planned follow-ups based on research_gaps_review.pdf are appended after the five backup slides. No new results are claimed.

## 18. Backup: all H1 tests

The H1 statistic is the sum of squared unregularized canonical correlations after description rank restriction. Holm correction covers all nine source/rank tests. A pass is an adjusted p-value below0.05. This table preserves raw p-values, so PE-text rank5 is clearly not a corrected discovery. No H1 result alone validates unseen recognition.

## 19. Backup: PCA and the CCA invariance check

There are5,146windows and378features, so p is not greater than the raw number of windows. The semantic side has18distinctvectors and centered rank at most17. Sensor covariance numerical rank372; condition number on support4.93e7.32sensorPCs explain78.90%,128explain96.10%. Full-rank unregularized CCA spectra match class-indicator CCA within2.44e-15. This demonstrates why raw full-rank correlations alone cannot test semantic meaning.

## 20. Backup: every activity and description source

This is published-fold recall for all18activities and all3sources. Each row uses its original fold candidate set, not18-way prediction. It is a descriptive breakdown of the same saved outputs and not a new statistical test. The complete report also gives pooled LOPO class recalls.

## 21. Backup: activity coverage across all people

The heatmap uses actual prepared window counts. TV and car driving appear only in101. Soccer appears in108and109. Participant109 has only5representedactivities. The final report provides exact counts and restored Optional-file participant mappings. This uneven support explains why person means and pooled class means answer different questions.

## 22. Backup: all 17 automated checks

The labels below map one-to-one to the17actual unittest methods in tests/test_science.py and tests/test_results_audit.py. These tests passed in validation/submission_tests.log. They check algebra and data handling; they do not create independent participants, activities or external validation. All detailed result-audit limits are recorded in reports/final/AUDIT.md.

## 23. Next: isolate what actually improves CCA

Source: research_gaps_review.pdf, sections 1-4 (5 November 2026). All tasks below are planned, not completed. Priority 1 from the review. Prespecify a reference configuration and the comparisons before running them. Hold folds, preprocessing, candidate sets and tuning budget constant. Vary sensor-side ridge and description-side ridge separately, then sensor PCA dimension, description rank and correlation weighting. Tune variants only within the inner folds. A one-factor screen isolates local effects; a small prespecified interaction check can follow if the screen suggests one. Report paired per-group and per-activity changes, not only an overall mean. The present H3 gain of 3.65 percentage points for MPNet remains inconclusive after correction; lack of confirmation does not prove zero effect.

## 24. Next: explain the failed activity predictions

Source: research_gaps_review.pdf, sections 1-4 (5 November 2026). All tasks below are planned, not completed. Review sections 2.3 and 3.2. Start from saved predictions, confusion matrices and canonical scores. For standing, car driving and cycling, measure which labels receive errors and how often each candidate is predicted. Check whether a few hub candidates dominate, using prediction frequency and cosine-margin distributions. Compare the same activities across published and random splits. Examine the PE-video H1/H2 discrepancy by inspecting rank-restricted alignment and recognition separately across ranks; H1 tests alignment while H2 tests transfer, so neither result logically contradicts the other. Any new rank sweep is exploratory unless prespecified, with training-only selection. Deliver class-level plots and candidate frequency/margin diagnostics.

## 25. Next: test broader and person-independent settings

Source: research_gaps_review.pdf, sections 1-4 (5 November 2026). All tasks below are planned, not completed. Review sections 2.1, 2.2, 3.1 and recommended follow-ups 3-5. First run matched CCA, minimal CCA and ridge comparisons under the same participant-held-out and activity-held-out splits. Audit class support and disclose unsupported folds; PAMAP2 cannot supply complete person-by-activity coverage. Add generalized zero-shot recognition with all 18 seen plus unseen candidate labels, reporting seen macro accuracy S, unseen macro accuracy U and H=2SU/(S+U), with any calibration selected only on inner pseudo-unseen validation. A broader candidate set is a different task, so do not compare its accuracy directly to restricted-candidate accuracy without that context. For external validation, select one dataset only after checking shared sensor modalities, label descriptions and participant-by-activity coverage; freeze the method after PAMAP2 development and before external outcomes are examined. Feasibility and data preparation come before full external runs.

## 26. Next: check sensitivity and preserve reproducibility

Source: research_gaps_review.pdf, sections 1-4 (5 November 2026). All tasks below are planned, not completed. Review sections 1.1, 1.3 and 3.1-3.3. Lock 3-5 prompt templates before measuring results. Compare prespecified sensor-feature blocks with the full fixed feature representation; keep test labels out of selection. If affordable, use 50-100 fixed regroupings to characterize split sensitivity, not as independent replications. Nine original people and eighteen activities limit participant/activity resampling; bootstrap uncertainty must state the resampling unit and dependence assumptions. The review does not provide a formal power analysis, so do not assert that the current study was demonstrably underpowered or that more regroupings solve power. Log exact checkpoints, revisions, extraction settings, vector hashes and seeds for future vectors. Preserve existing vectors and their unknown PE checkpoint provenance; new provenance cannot retroactively identify the original checkpoint. The main protocol shares participants by design and evaluates class transfer; this limits person generalization rather than proving accidental preprocessing leakage.

## 27. Plan for the coming three weeks

Source: research_gaps_review.pdf, sections 1-4 (5 November 2026). All tasks below are planned, not completed. Proposed relative schedule, not a course deadline. Week 1: lock the ablation matrix, metrics and multiplicity plan, diagnose saved failures and check dataset coverage. Week 2: run controlled H3 ablations with identical splits and nested tuning; pilot matched participant-held-out and generalized zero-shot evaluations. Week 3: complete sensitivity plots and uncertainty reporting, audit new artifacts and update the report. Run a frozen external evaluation only if dataset preparation and coverage checks are ready; otherwise document this as an extension. Large permutation campaigns should be scoped after measuring pilot runtime and prespecifying the inferential question. Completed original runs remain immutable.
