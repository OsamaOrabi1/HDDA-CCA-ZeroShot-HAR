# Fixed implementation specification

The numerical configuration is `configs/study.json`; `configs/folds.json` expands the fixed seed into all class partitions. These choices were set before running any observed real test-fold fits in this project. Preparation and synthetic software tests do not establish H1, H2 or H3.

## Data and windows

Use original 100 Hz PAMAP2 Protocol files 101-109 and Optional files renamed 110-114 by the existing pipeline. Optional participant identity is restored: 110→101, 111→105, 112→106, 113→108, 114→109. Reading Optional files as five new participants would invalidate participant-held-out evaluation.

Retain acc16 and gyro xyz at hand, chest, ankle. Zero-based columns in the original 54-column file are `[4,5,6,10,11,12,21,22,23,27,28,29,38,39,40,44,45,46]`. Ignore heart rate, magnetometers, temperature, orientation and the second accelerometer range. Keep physical units and float64 precision.

Default segmentation breaks at an activity change, activity 0, nonincreasing timestamp, or a timestamp gap exceeding 0.015 s. Missing values are linearly interpolated separately within each continuous labelled segment, with nearest finite edge values. A segment with an entirely missing channel is skipped and audited. This is offline preprocessing; it never interpolates between training/test people or activity segments.

Windows have 521 samples, stride 511 (0.10 s overlap). To preserve the prior reader's start schedule, starts are `arange(0, length-521, 511)[:-1]`. This intentionally omits the last candidate and does not include exact-length segments. There is no segment trimming, time resampling, per-window min/max scaling, or conversion to GADF. `legacy_v2` segmentation is available in feature preparation only for a separately configured sensitivity study; the fixed primary configuration uses continuous segments.

## Exact 378 features

The 18 channels and 6 triad magnitudes give 24 signals. Each signal has 15 features, ordered signal-first:

1. Mean; population standard deviation; minimum; maximum; median; Q75−Q25 using NumPy's linear quantiles.
2. Population standardized third moment (skewness) and fourth moment minus 3 (excess kurtosis). Constant signals receive 0 for both.
3. Energy = mean squared signal amplitude.
4. Mean-crossing rate = fraction of adjacent samples with different `signal > window_mean` truth values.
5. Dominant non-DC FFT-bin frequency of the demeaned signal; constant signals receive 0.
6. Integrated one-sided rectangular-window periodogram energy in `[0,.5)`, `[.5,3)`, `[3,10)`, `[10,50]` Hz. Normalize FFT power by N² and double non-DC positive frequencies (excluding Nyquist for even N). The four band energies sum to population variance.

For each of six triads append Pearson xy, xz, yz correlation: 18 more features. A zero-variance correlation is defined as 0. Total: 24×15 + 18 = 378. Names are in `src/hdda_har/features.py` and in the NPZ/manifest.

## Frozen descriptions

PE text uses the supplied repository's separate text file, with exact template `a video of a person {activity.lower()}.`. PE video averages L2-normalized clip vectors, then L2-normalizes the activity mean. **No PE-mix vector is used.** MPNet uses the frozen public `sentence-transformers/all-mpnet-base-v2`, with `a person {activity.lower()}` and L2-normalized embeddings. Its resolved commit, package version and all prompts are recorded in `data/vectors/mpnet_text.json`.

The source repository attributes PE extraction to PE-Core L/14 but does not record the original checkpoint revision in its NPZ. The import manifest preserves exact supplied bytes and this provenance limit. There is no new video extraction or annotation.

## Fits and predictions

Standardize X using training-window means and population standard deviations. A zero training SD becomes 1. PCA uses a deterministic symmetric covariance eigendecomposition in descending eigenvalue order; projections keep their natural variance, without whitening before covariance estimation. Description PCA is fitted to the unweighted set of seen class vectors; covariance estimation then weights descriptions by the number of training windows in each class. Both are centered using their appropriate training means. No unseen description is used to fit PCA.

For covariance C in d retained dimensions, ridge is `alpha * trace(C)/d`. Thus alpha is dimensionless and relative to mean variance in the retained space. The CCA SVD is `invroot(Cxx + ridge_x I) Cxy invroot(Cyy + ridge_y I)`. Use symmetric pseudoinverses with relative tolerance 1e-12. Discard canonical singular values below 1e-10 of the largest. Nonzero Y rank is at most C_seen−1; its compact PCA basis is algebraically equivalent to full Y-space ridge when no truncation is requested. Covariances use divisor n−1.

Predict by cosine similarity between X and candidate descriptions in the learned canonical space. The rho-weighted variant multiplies both embeddings by sqrt(rho), so the similarity uses rho-weighted products and norms. Saved `rho` values are singular values of the regularized objective, not claimed to equal held-out empirical Pearson correlations.

Ridge maps standardized X to the **original** Y space with an intercept. Compact SVD computations preserve the full unseen-description norm and the original-space cosine rule, including components orthogonal to the seen-description span. It has its own seen-only alpha selection. The test suite compares it with a direct full-space linear solve.

## Fixed tuning grid and folds

CCA grid: X components `{32,128,full}` × Y components `{3,5,full_seen_rank}` × relative `(alpha_x,alpha_y)` `{(.01,.01),(1,1)}` × rho weighting `{off,on}`: **36 candidates**. The joint penalty pairs bound CPU cost; X/Y penalties are not independently swept. `full` never means fitting PCA on test data. Minimal CCA uses full X and full seen Y rank, alpha_x=alpha_y=1e-10, unweighted cosine. Ridge alphas are `{.001,.1,10}`.

For every outer fit, divide its available seen activities into three fixed pseudo-unseen groups. Each inner fit estimates scaling, both PCAs and the map anew using the other inner activities. Validation evaluates the held-out group, with only that group as candidates. Choose the candidate with highest unweighted mean of the three group macro accuracies. Fixed grid order resolves exact ties. Inner selection never uses outer test windows or labels. For each null, repeat this whole selection using the permuted descriptions.

Published groups are copied from `zshar/config.py`: sizes 4,4,4,3,3. Also generate ten seeded partitions of the same sizes. This is **55 observed folds** (5 published + 50 random); inferential comparisons use the ten random regrouping means, with published results shown separately. An outer group score averages its five fold macro accuracies equally. Fold chance is 1/|U|; average chance across five folds is **28.3333%**, not 1/18 or 30%.

## Hypotheses and nulls

H1 fits all 18 activities descriptively, without tuning. Use full standardized X, no covariance ridge, and description PCA ranks 2,3,5. Statistic: sum of squared canonical correlations. Draw 1,000 independent class-row permutations uniformly; the plus-one one-sided p-value is `(1 + #null >= observed)/(1001)`. Each draw permutes whole activity-description assignments, never individual windows. Description PCA is refitted per pairing (the unweighted all-class PCA subspace is unchanged up to signs). Full-rank invariance is verified against permuted descriptions and one-hot class indicators with tolerance 1e-6.

H2 uses exactly the same seeded permutation ID across all 50 random outer folds and all description sources. For each permutation, reassign **all 18** description rows; use the reassigned prototypes for both fitting and candidate prediction, and rerun seen-only tuning. Average its fold scores within each regrouping. Compare the true average across the ten regroupings against the 1,000 corresponding null averages. Also save each regrouping's permutation p-value as a descriptive diagnostic. Compare the ten observed regrouping scores with their chance values using one-sided Wilcoxon signed-rank.

H3 compares tuned regularized/PCA CCA with fixed minimal CCA using two-sided paired Wilcoxon over ten regrouping means. Record the direction and mean of the difference; a small two-sided p alone does not establish improvement. H3 is a comparison of whole method families, not an isolated causal estimate of one ridge penalty.

Holm families: all 9 H1 source/rank tests; 3 H2 pairing tests; 3 H2 chance tests; 3 H3 tests. This H1 correction is more conservative than correcting only three sources at each rank. Incomplete nulls have no confirmatory permutation p-values. Three permutations in the synthetic smoke test are purely a code check.

The ten regroupings reuse the same activities, people and windows. Their scores are dependent. Wilcoxon results describe sensitivity to regrouping; they do not provide ten independent population replications. The permutation inference conditions on this dataset and the exchangeability of class-description assignments. Generalization beyond these 18 activities needs another dataset or a different sampling design.

## Participant robustness and supervised reference

LOPO repeats tuned CCA on the five published class folds for each of the nine held-out participants. Train and tune only on other participants. Keep all outer candidate descriptions; macro-average test classes with actual recorded windows and record their support. Missing seen training activities are excluded from fitting and explicitly listed, because watching TV and car driving are recorded only for participant 101. Empty held-out folds are recorded as skipped, not zero accuracy. These LOPO scores have a different activity mix from the record protocol; report coverage alongside them.

Shrinkage LDA (`solver='lsqr', shrinkage='auto'`) is fitted on labelled activities of the other participants, using their scaling only, and predicts all 18 activity labels for the held-out participant. Save its actual training class coverage, predictions and confusion matrices. Where an activity is absent from all other participants it cannot be learned. This is a supervised reference for the LOPO task, not a mathematical upper bound or an apples-to-apples ceiling on record-protocol ZSL. This participant-based split avoids leaking the 10 shared raw samples of adjacent windows across a random window train/test split.

## Provenance and resumption

The run manifest binds exact numerical input hashes, resolved sources, configuration, package versions, Python version and package source-file hashes. Stages write JSON through atomic replacements. The OS output-directory lock releases after a crash. Repeating a stage skips completed records. Different source subsets require different output directories. Inference counts and completion flags are derived from the expected permutation IDs, sources, groups and folds. The study performs no neural training and needs no CUDA.
