# HDDA server run · 17 December 2026

All six stages finished successfully in 211 seconds on 17 December 2026. The job started at 19:51:42 UTC and used CPU linear algebra on cached features. The [verified findings](../reports/defense/RESULTS_AND_RECOMMENDATIONS.md) include all six comparisons.

## Reproduce the December run

The [frozen inputs](../artifacts/defense_inputs_20261217_4d83e5b2.tar.gz) include normalized vectors, sensor features, reference predictions, code, seeds, provenance and configuration. Use a fresh directory on Linux with Python 3.12, Bash, GNU coreutils and flock. From the repository root run

```bash
run_dir=$(mktemp -d)
tar -xzf artifacts/defense_inputs_20261217_4d83e5b2.tar.gz -C "$run_dir"
cd "$run_dir"
python3.12 -m venv .venv
.venv/bin/python -m pip install numpy==2.5.4 scipy==1.18.1 scikit-learn==1.9.1 threadpoolctl
bash scripts/launch_defense.sh "$PWD/.venv/bin/python"
cat results/status.json exit_code
```

The [original server output](../artifacts/defense_20261217_4d83e5b2.tar.gz) contains the predictions, tables, run log and checksums. For a local audit without fitting models, follow the [restore instructions](../README.md#verify-the-saved-results-after-cloning). The optional builder in the [plan](DEFENSE_EXPERIMENTS.md) needs the separate research caches only to recreate the input archive from scratch.

## Check the original server directory

The optional read-only PowerShell helper accepts an SSH alias via `./scripts/Check-Defense.ps1 -Server <alias>` and an optional `-KeyFile`. It also reads `HDDA_SSH_HOST` and `HDDA_SSH_KEY`. On the original host, use the commands below.

```bash
cd ~/hdda-defense-20261217-4d83e5b2
tail -n 12 run.log
cat results/status.json
cat exit_code
```

The status file changes at stage boundaries. The log shows individual transfer folds. The launcher writes exit_code when the job ends. A successful run requires both `complete` and exit code `0`. Code 124 indicates a timeout. If a stage fails, keep the directory and inspect the traceback. The launch script refuses to reuse an existing results directory.

## Locate the evidence

| Files under results/ | Use |
| --- | --- |
| run.json, status.json | Environment, input manifest fingerprint and progress |
| primary.json, pairs.csv, scores.csv, classes.csv | Published grouping, ten paired comparisons, two weighting rules and per-activity recalls |
| cycling.csv, cycling.json | Both 3 by 3 confusion matrices, exact predictions, cosine scores, indices and parameters |
| matched_pairs.csv, matched_classes.csv | Five fixed clip-count controls, each using all eleven groupings |
| errors.csv | Original three sources, predicted-label frequencies and score margins |
| arms.json, ablation.csv, ablation/ | Seven fixed CCA settings per original source, fold and activity |
| participant_counts.csv, participant_summary.csv, people/ | Paired methods on held-out people, coverage, restricted and 18-label predictions |
| observed/ | 385 source-fold records, each with CCA, minimal CCA and ridge predictions, plus CCA weights |

The original report uses the mean of five fold scores. Use the class-macro columns for the December comparison. Never average the published split into the ten regroupings. In participant_counts.csv the same held-out person's seen activities can recur across folds. Count the two explicit empty participant folds when reporting coverage.

The input archive SHA-256 is `4d83e5b2925fa4ae531cb211d2a4b65993da565cd7e2adb9b29724e20adea301`. Server Python 3.12.16 used NumPy 2.5.4, SciPy 1.18.1 and scikit-learn 1.9.1. All 55 original tuned PE video predictions and parameter selections matched the archived results before the cycling run. The server then passed the cycling control checks.

See [the experiment plan](DEFENSE_EXPERIMENTS.md) for the frozen questions, comparisons, controls and limits.
