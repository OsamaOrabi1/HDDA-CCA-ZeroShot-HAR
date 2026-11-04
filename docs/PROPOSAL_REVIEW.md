# Proposal and existing-code review

## Scope implemented

The six-page supplied proposal asks whether fixed PAMAP2 statistics and frozen descriptions share a transferable low-dimensional linear subspace. Its deliverables map to the code as follows:

| Proposal item | Implementation |
|---|---|
| 378 fixed sensor statistics, physical sampling | `features.py`, `prepare.py features` |
| Separate PE text/video; MPNet | `prepare.py import`, `prepare.py mpnet` |
| PCA, covariance conditioning/correlations | `plots.py`, `diagnostics.json` |
| Full-rank CCA invariance vs descriptions/one-hot labels | H1 observed diagnostics, scientific unit tests |
| H1, ranks 2/3/5 and 1,000 class permutations | `run_study.py h1` |
| Seen-only nested tuning, CCA and ridge | `linear.py`, `experiment.py` |
| Published folds + ten random regroupings | `configs/folds.json`, `transfer` |
| H2 full shuffled pipeline, chance comparison | `null`, report aggregation |
| H3 minimal-vs-regularized CCA | `transfer`, report aggregation |
| Participant robustness and supervised LDA | `lopo`, `ceiling` |
| Confusion, canonical coefficients, p-values and report | `report` |
| One notebook reproducing computations | `notebooks/HDDA_CCA_Study.ipynb` calls the same scripts |

## What was reused

Source: `E:\vs\HAR-ZeroShot-ResMiniNet`, checked-out commit `c28e63f8cf64b3e8fbae201e30fded043c48b564`. It had unrelated local modifications and untracked experimental work. Nothing in that source repository was edited. `data/import_manifest.json` records the observed status and exact input hashes. Compact copies of the inspected source modules are in `docs/source_snapshot/`, including the SEZ-HARN reader licence.

Reuse only raw PAMAP2, the activity label order, published unseen folds, Optional-file participant mapping, the 5.21-second window/0.1-second overlap schedule, and separately stored PE text/video vectors. Do **not** use the 64-point GADF tensors or the prepared 10-second UniMTS comparison tensors: those remove the original spectrum or change the window duration and channel set. Do not import a neural training framework into the numerical study.

The source's main ResMiniNet path uses 27 PAMAP2 channels (acc16, gyro, magnetometer); this proposal uses 18 (acc16, gyro). Its main `pemix` representation mixes text and video; this proposal evaluates them separately. Prior neural scores cannot be used as matched baselines for this feature/window study.

## Clarifications fixed before real test evaluation

1. **Reader versions differ.** The actual `PAMAP2ReaderV2` does not trim 500 samples from segments; the older reader does. V2 skips activity-0 rows, can join separated blocks, stores float16, interpolates with a different edge policy, and drops the last candidate window. The new implementation uses float64, continuous label/timestamp segments, explicitly defined interpolation and the same start schedule. It is a documented statistical study, not a byte-identical reproduction of the old reader. Default preparation yielded 5,146 windows.
2. **Rank is small because activities are few.** There are 5,146 windows, so p=378 is not larger than the raw number of windows. There are only 18 distinct class vectors, so centered Y has rank at most 17, and only 13-14 dimensions in each outer seen set. Discuss this label-side rank limit rather than claiming p is larger than the number of sensor observations.
3. **55 vs 50 folds.** Ten random regroupings give 50 folds in addition to the five published folds. Published results are separate from the ten-group statistical comparison.
4. **Descriptions cannot affect full-rank unregularized CCA correlations.** This is checked numerically, and H1 uses rank-restricted descriptions. It does not mean every nearest-description classifier is invariant to every transform.
5. **Penalty scale must be fixed.** Alpha is relative to mean retained covariance variance; the complete grid and tie rule are documented. The compact joint alpha pairs are a bounded prespecified grid, not an independent search over every X/Y penalty pair.
6. **Fair shuffled nulls must repeat tuning.** The same shuffled pairing is used in training, inner validation and unseen candidates. Fixing the best true-pairing hyperparameters or shuffling training descriptions alone would test a different null.
7. **Regroupings are dependent.** They reuse the same dataset. Keep the proposed Wilcoxon comparisons but interpret them as sensitivity checks. Formal p-values do not create independent new activities or participants.
8. **A supervised ceiling needs a split.** The proposal leaves its split unspecified. We choose participant-held-out all-class shrinkage LDA to avoid overlap leakage. It is a supervised reference; its protocol differs from the primary record-class ZSL experiment.
9. **Some optional classes have only one participant.** Watching TV and car driving have only participant 101. LOPO must expose missing training activities and unequal test support rather than implying all classes are available in every participant split.
10. **Multiplicity families and outputs are explicit.** H1 adjusts all nine source/rank tests, while each H2/H3 family adjusts three source tests. Per-regrouping permutation p-values remain descriptive. Partial runs never emit final permutation p-values.

## Evidence status

Data preparation, real-input preflight, analytical scientific tests, and synthetic end-to-end execution establish implementation readiness. They do not establish sensor-description alignment, unseen-activity transfer, or regularization gains. No observed real outer-fold result was used to choose the current grid or feature definitions. Run the fixed study before writing substantive conclusions.

Primary external references consulted:

- [UCI PAMAP2 dataset](https://archive.ics.uci.edu/dataset/231/pamap2+physical+activity+monitoring) and [dataset readme](https://archive.ics.uci.edu/ml/machine-learning-databases/00231/readme.pdf): sensor layout, activity set and sampling.
- [MPNet model card](https://huggingface.co/sentence-transformers/all-mpnet-base-v2): frozen sentence embeddings, normalization and dimensionality.

The supplied proposal and previous research code remain the study's scope; this implementation does not assert new benchmark results.
