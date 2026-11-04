# HDDA project: execution, review and task allocation

## Recommendation

One person can operate the current code. The core implementation, feature preparation, frozen descriptions, scientific unit tests and synthetic end-to-end verification already exist. There is no need for three people to independently implement PCA, CCA and baselines again.

The remaining research work is substantial enough for a three-person course team: validate the data/protocol, independently check the mathematics/statistics, run the experiments, audit the results, and write the report. A split helps the quality of review and writing. It does not automatically shorten computation on one computer.

Recommended arrangement: one experiment operator and, if teammates are available, two reviewers with separate responsibilities. If working alone, follow the same phases sequentially. Do not start by adding more models or expanding the hyperparameter grid.

This is a plan, not a record of completed real-data hypothesis experiments. Current local evidence shows preparation and software verification; `results/` has no real study outputs at the time this plan was written.

## What already exists

| Component | Main files | Current state |
|---|---|---|
| PAMAP2 import and provenance | `scripts/prepare.py`, `data/import_manifest.json` | Raw files copied and hashes recorded |
| 378 sensor features | `src/hdda_har/features.py`, `data/features/` | 5,146 windows, 18 activities, 9 participant identities |
| Three frozen description sources | `data/vectors/` | PE text, PE video, MPNet text prepared |
| Class folds and fixed settings | `src/hdda_har/protocol.py`, `configs/` | Five published folds plus ten random regroupings |
| PCA, CCA and ridge | `src/hdda_har/linear.py` | Implemented; analytical tests available |
| H1, observed transfer, null, LOPO and LDA | `src/hdda_har/experiment.py` | Implemented; real full study not run |
| Tests and multiplicity correction | `src/hdda_har/statistics.py` | Implemented |
| Figures and generated report | `src/hdda_har/plots.py` | Implemented; plots checked using synthetic runs |
| Command-line runner and resume protection | `scripts/run_study.py` | Implemented |
| Reproducibility notebook | `notebooks/HDDA_CCA_Study.ipynb` | Default preparation-only execution passed |
| Validation | `tests/test_science.py`, `scripts/smoke_test.py`, `validation/verification.json` | 11 tests and complete synthetic workflow passed in the recorded environment |

The implemented run grid has 36 CCA candidates, evaluated with three inner pseudo-unseen groups. There are 55 observed outer folds per description source, and 50 random outer folds used by the H2 null. The latter needs 1,000 shuffled pairings for each of three sources: 150,000 outer null evaluations, each with inner selection. This is why the amount of computation is much larger than the amount of command-line work.

## Phase 1: review the study choices before real test results

Read `docs/METHODS.md`, `docs/PROPOSAL_REVIEW.md` and `configs/study.json`. Confirm the following choices before running a pilot or benchmark that evaluates real held-out windows:

- The primary study uses raw 100 Hz acc16/gyro signals, 5.21-second windows and 378 fixed statistics. It does not use the old GADF features or the 10-second UniMTS preparation.
- Continuous segmentation is intentional. The old window-start schedule, including omission of the last candidate, is retained. These choices are documented rather than presented as exact reproduction of the old reader.
- PE text and PE video are separate; PE-mix is not a fourth primary source.
- All fitting and hyperparameter selection use only the appropriate seen activities. In LOPO, they also exclude the held-out participant.
- The five published folds are reported separately from the ten random regroupings used for statistical comparisons.
- H3 compares two whole method families: tuned regularized/PCA CCA and fixed minimal CCA. It does not isolate the effect of one penalty alone.
- Supervised LDA is a participant-held-out reference with labelled training activities. It is not a matched record-protocol upper bound.
- Watching TV and car driving occur only for participant 101. LOPO must report missing training classes and test coverage.
- The ten regroupings are dependent because they reuse the same data. Interpret the Wilcoxon tests as sensitivity evidence.

Deliverable: a short review note accepting these choices or listing concrete corrections. Resolve genuine implementation/protocol issues before the main run. Keep the current grid and feature list fixed after examining real results; any later sensitivity analysis gets a separate configuration and output folder.

Do not edit the numerical implementation during a long run. The runner binds outputs to code, settings, input hashes and numerical-library versions. It rejects incompatible resumption; a change during an active process can also leave an unclear record of which code was loaded.

## Phase 2: verify the environment and estimate cost

Run from PowerShell:

```powershell
cd E:\Courses\HDDA\project
.\.venv\Scripts\python.exe scripts\run_study.py check
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Expected: real feature shape `(5146, 378)`, three vector sources, nine participants and passing scientific tests. The current `.venv` reuses existing system packages; recreating it on another machine requires installing the requirements. Prepared vectors avoid any need to redownload encoders for the study.

The saved synthetic verification can be inspected in `validation/verification.json`. After changing numerical code or moving to a new environment, rerun the complete synthetic workflow in a new directory:

```powershell
.\.venv\Scripts\python.exe scripts\smoke_test.py --output validation\team_smoke_01
```

Do not compare synthetic accuracies with PAMAP2 results. The synthetic workflow checks software paths and numerical bookkeeping.

Estimate real runtime:

```powershell
.\.venv\Scripts\python.exe scripts\run_study.py benchmark
```

Inspect `results/benchmark/timing.json`. The estimate is a rough extrapolation from one source/fold, not a promised completion time; different folds/sources differ, and long null runs reuse sensor bases. Repeating the same benchmark reuses its recorded timing. Use a new benchmark output directory to measure again.

The benchmark evaluates one shuffled real test fold. Keep the study settings fixed after inspecting it. If runtime is impractical, decide on an explicitly documented revised study before the main results are used; do not silently lower the permutation count or remove difficult folds.

Deliverable: passing checks plus a practical decision about where to run and how large each null chunk should be. CPU execution is sufficient; a GPU is not required by these linear models.

## Phase 3: run a small real-data integration pilot

This pilot exercises the real inputs with the unchanged study configuration. Use a separate output directory so incomplete pilot outputs are not mistaken for the primary study:

```powershell
.\.venv\Scripts\python.exe scripts\run_study.py h1 --start 0 --stop 5 --output results/pilot
.\.venv\Scripts\python.exe scripts\run_study.py transfer --groups published --limit-folds 1 --output results/pilot
.\.venv\Scripts\python.exe scripts\run_study.py null --groups random_00 --limit-folds 1 --start 0 --stop 2 --output results/pilot
.\.venv\Scripts\python.exe scripts\run_study.py lopo --limit-folds 1 --output results/pilot
.\.venv\Scripts\python.exe scripts\run_study.py ceiling --output results/pilot
.\.venv\Scripts\python.exe scripts\run_study.py report --output results/pilot
```

`--limit-folds 1` limits the selected stage to one outer fold; the LDA reference still runs its nine participant fits. All sources remain enabled. A report is expected to remain **partial**; the pilot must not produce final permutation conclusions.

Check these concrete outcomes:

- The real full-rank CCA invariance check passes.
- Saved selected parameters come from the fixed grid, and inner scores are finite.
- Test predictions are among that fold's unseen candidate activities.
- Confusion-matrix totals match the number of evaluated windows.
- Predictions, test indices, participant information and activity labels are consistent.
- The LOPO example handles participant 101's absent training activities explicitly.
- Null records contain the intended class permutation and repeat inner tuning.
- The generated figures are readable, and incomplete permutation p-values are withheld.

If a code bug is found, fix it, rerun the relevant analytical/synthetic checks and use a new pilot directory. Do not alter the model to improve the pilot's accuracy. If everything is correct, begin the full run with the same specification; there is no need to copy pilot files into it.

Deliverable: a successful real-data integration pilot and a short audit note. This is the final practical check before committing to the expensive null stage.

## Phase 4: execute the full study

For maximum simplicity, one command runs all stages:

```powershell
.\.venv\Scripts\python.exe scripts\run_study.py all
```

For easier supervision, the following staged sequence is preferable. It obtains the observed and robustness outputs before starting the longest null job, while preserving the same fixed analysis.

### 4A. H1: is rank-restricted alignment above the pairing null?

```powershell
.\.venv\Scripts\python.exe scripts\run_study.py h1
```

Expected: one observed H1 record per source, invariance diagnostics, and 1,000 permutation records per source. Each permutation record includes statistics for all three description ranks, 2/3/5. Infer H1 only after applying the planned correction over all nine source/rank tests.

### 4B. Observed transfer and H3 baselines

```powershell
.\.venv\Scripts\python.exe scripts\run_study.py transfer
```

Expected: 55 folds × 3 sources = 165 observed JSON records. Each contains tuned CCA, minimal CCA and ridge results; weights are saved separately. The stage also records seen-only validation scores, selected parameters, test indices, predictions and confusion matrices.

Published-fold performance is one table. The ten random-regrouping means are the primary sensitivity comparison. Average fold chance is 28.3333%, reflecting fold sizes 4,4,4,3,3.

### 4C. Participant robustness and supervised reference

```powershell
.\.venv\Scripts\python.exe scripts\run_study.py lopo
.\.venv\Scripts\python.exe scripts\run_study.py ceiling
```

Expected: 9 participants × 5 published class folds × 3 sources = 135 LOPO records, including explicit skipped records for empty test folds. The LDA file contains nine participant evaluations. Check coverage before averaging or comparing these scores.

### 4D. H2: the complete shuffled-description pipeline

```powershell
.\.venv\Scripts\python.exe scripts\run_study.py null --start 0 --stop 100
.\.venv\Scripts\python.exe scripts\run_study.py null --start 100 --stop 200
```

Continue with `[200,300)`, `[300,400)`, ... `[900,1000)`, or choose a larger final chunk. `--start` is inclusive and `--stop` is exclusive. All commands use the same `results/full` directory and the same preassigned permutation IDs.

Expected total: 3 sources × 10 random regroupings × 5 folds × 1,000 permutations = 150,000 null JSON records. Each repeats seen-only parameter selection. Do not replace this with shuffling individual windows, skipping tuning, or shuffling only the training vectors.

One process owns an output directory at a time. Stop with `Ctrl+C` if needed, then rerun the same command to resume completed records. Do not delete valid records merely because the result is negative.

### 4E. Generate the report

```powershell
.\.venv\Scripts\python.exe scripts\run_study.py report
```

Primary deliverables:

- `results/full/REPORT.md`
- `results/full/summary.json`
- `results/full/transfer.csv`
- `results/full/diagnostics.json`
- `results/full/figures/`
- Raw observed, null, H1, LOPO and LDA evidence, plus `run.json`.

Run `report` during execution if a progress summary is useful. Its partial status is expected until the required work is present.

## Phase 5: independently audit the real results

This is the most useful small code addition before submission: an independent `scripts/audit_results.py` or clearly separated notebook section. Such a standalone real-results audit is **not currently provided**; the existing smoke test recomputes metrics for synthetic outputs only. The primary runner already computes the study, so this is an evidence check rather than another model implementation.

The audit should:

1. Enumerate expected sources, groups, folds and permutation IDs. Check for missing or duplicate assignments, not just a total file count.
2. Verify input/code/settings identities against `run.json`; compare the saved environment and prepared input manifests.
3. Recompute macro accuracy from each observed record's saved predictions and feature-table labels. Check confusion counts, class support and candidate membership. Verify LOPO training/test participant separation and missing-class handling.
4. Recompute grouping means from fold scores. Recompute H1/H2 permutation p-values with the plus-one convention and the intended tail. Check Holm families, H3 difference directions and the final summary.
5. Confirm the same null permutation ID represents the same all-class reassignment across folds and sources.
6. Verify that `full_study_complete` is true and that the underlying evidence supports that flag. Do not accept the flag alone as an independent audit.
7. Write a compact `results/full/AUDIT.md` and/or `audit.json` listing checks, discrepancies and evidence counts.

For a first review, sample several observed folds, including the published folds and participant 101. For final submission, loop over all observed records and check the complete null ID structure. Independent code should derive quantities from saved evidence rather than simply return the existing summary's values.

This task can be done by one person, but a teammate who did not operate the experiments adds useful independence. Estimate the effort after inspecting the pilot JSON records; no extra training is needed.

## Phase 6: interpret and write the report

Answer the research questions separately:

| Question | Evidence needed | Interpretation to avoid |
|---|---|---|
| H1: shared rank-restricted structure? | True statistics vs complete pairing nulls, adjusted p-values | Calling full-rank CCA invariance evidence of semantic alignment |
| H2: transfer to unseen activities? | Regrouping macro accuracies, chance, full shuffled-pipeline null | Claiming transfer solely from above-chance accuracy on one published split |
| H3: benefit of regularized/PCA CCA? | Paired grouping differences, direction, signed-rank result | Treating a small two-sided p-value as proof of improvement without checking direction |
| Text vs video descriptions? | Same-protocol scores and uncertainty/sensitivity across groupings | Calling a descriptive comparison a separate confirmed hypothesis |
| New-participant robustness? | LOPO scores together with supported and unavailable classes | Comparing different class coverage as if tasks were identical |
| What do the features support? | PCA, correlations, conditioning and canonical coefficients | Treating original-unit coefficient norms as universal feature importance |

Suggested report contents:

1. Research question and why unrestricted CCA can ignore semantic geometry.
2. Data, exact features, description provenance and deviations from the old reader.
3. CCA/ridge definitions, fixed grid and seen-only nested evaluation.
4. H1 null distributions and corrected results.
5. Published and regrouped transfer results; H2 null and H3 differences.
6. Participant robustness, class coverage and supervised reference.
7. Limitations, supported conclusions and reproducibility instructions.

Useful figures are PCA/conditioning summaries, H1 null histograms, regrouping scores or paired differences, per-class confusion, and carefully labelled canonical coefficients. Keep a negative finding if the fixed analysis yields one. A failure of linear transfer is a valid result; it is not a reason to expand the search after seeing the test set.

Deliverable: the course report plus the notebook, fixed configuration and auditable output bundle. Generated `REPORT.md` is a starting table/report, not the finished scientific narrative.

## Phase 7: final reproducibility handoff

- Keep the original proposal, implementation, `requirements-tested.txt`, fixed configuration, feature/vector manifests and run manifest together.
- Keep `data/features/pamap2_features.npz`, its manifest, `windows.csv` and `data/vectors/` available. These are sufficient numerical inputs for rerunning the study; raw data are needed to rebuild features.
- Run the notebook using the finished `results/full` outputs and confirm that it displays the real report and figures. With long experiments disabled it is a result viewer/preflight notebook; enabling them reproduces the computation through the same scripts.
- Preserve the raw outputs needed to audit statistics. Do not submit only screenshots or a final accuracy table.
- Document how to rebuild the environment. Do not copy the Windows `.venv` to another OS and expect it to work.
- Confirm no synthetic validation result has entered the report's empirical tables.

## Optional allocation among three people

### Person 1: data, features and provenance

Read `features.py`, `protocol.py`, `prepare.py`, manifests and the source snapshot. Independently check sensor-column selection, feature order/formulas, window boundaries, Optional participant mapping, all 18 class labels and description-source separation. Inspect a few raw windows against their metadata and extracted features. Document the segmentation/windowing decisions and class coverage.

Deliverables: `docs/DATA_REVIEW.md`, agreed preprocessing, verified input bundle, and the data/feature section of the report. This person need not rebuild the prepared data unless a real discrepancy is found.

### Person 2: linear methods and statistical audit

Read `linear.py`, `statistics.py`, the tuning/permutation parts of `experiment.py`, and the analytical tests. Check centering, covariance/ridge scaling, compact Y computations, original-space ridge prediction, inner splits, rank restrictions, permutation assignment and multiplicity families. Implement the independent real-results audit described in Phase 5 after agreeing its expected inputs with Person 3.

Deliverables: `docs/METHOD_REVIEW.md`, an independent audit script/notebook section, audit output, and the methods/statistical interpretation sections.

### Person 3: experiment operation, figures and report integration

Own the exact code/configuration snapshot used for the main run. Run preflight, timing, pilot and full stages; track which permutation intervals are complete. Save failures and progress, coordinate bug fixes before restarting in a new versioned output directory, generate final figures and integrate the report/notebook with the reviewers' findings.

Deliverables: `docs/RUN_LOG.md`, the complete output directory and environment record, final figures, updated notebook and integrated report.

### Dependencies and coordination

Person 1 and Person 2 can review in parallel before the full run. Person 3 can check the environment while they review, then execute the fixed pilot after agreement. During the long null computation, the team can draft the introduction/methods and prepare the independent audit. Results and conclusions come after the evidence is complete and audited.

Keep one owner per edited file and one operator per output directory. Numerical changes must be coordinated before a run starts. No one should choose alternative features or penalties based on the main test scores.

## If the goal is to divide computation across three computers

That is a separate engineering task. The current runner supports source and permutation subsets, but it does **not** provide a validated cross-run merge command. Source subsets have different run identities; manifests also bind paths and environment versions. Do not concatenate summaries or blindly copy subset records into a supposedly complete run.

A safe distributed extension would first define compatible shard identities, assign disjoint work, validate inputs/code/configuration/permutation mappings, and add an audited merger that rejects conflicts and missing work before recomputing the summary. It would need its own tests. Do this only if the measured null runtime makes it necessary. For a single available computer, three human operators will not make the null stage faster.

## Practical solo schedule

This is a dependency order rather than a promised runtime:

1. Review the study choices; check the environment and run the timing measurement.
2. Run and inspect the small real-data pilot with the fixed plan.
3. Run H1, observed transfer, LOPO and LDA; start the shuffled null in resumable chunks.
4. While computation runs, draft the data/methods sections and write the independent audit.
5. Once the null is complete, generate the report, audit evidence and interpret results.
6. Finish the scientific report and run the notebook against final outputs.

If you only need to operate the prepared experiments, you can do it yourself. If all three people are contributing to the course project, share review, audit and writing responsibilities; that is more useful than splitting an already implemented pipeline into three artificial coding assignments.
