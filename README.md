# HDDA: a linear shared subspace for zero-shot HAR

**Submission-ready paper:** [compiled PDF](output/pdf/HDDA_Final_Report.pdf),
[LaTeX source](reports/submission/main.tex), [portable source ZIP](reports/submission/HDDA_LaTeX_Source.zip),
and [17-figure gallery](reports/submission/FIGURE_GALLERY.md). The 21-page paper
includes seven data-bound tables and a visual appendix. Report reproduction and
compilation instructions are in [reports/submission/README.md](reports/submission/README.md).

This folder implements the supplied proposal using PAMAP2 statistics, PCA, regularized CCA, ridge regression, permutation tests and shrinkage LDA. No neural network is trained. Everything needed for the numerical study is local to this project; the original HAR repository is only a source of raw data and frozen PE vectors.

**Completed and audited on 5 November 2026:** MPNet text CCA reached **55.46%** mean unseen-activity accuracy versus **28.33%** mean fold chance. All three sources beat the corrected shuffled-pairing null; the regularized/PCA family's advantage over minimal CCA was **not confirmed after correction**. See the [final report](FINAL_REPORT.md), [audit](reports/final/AUDIT.md), [saved evidence](reports/final/) and [optional next-stage plan](docs/NEXT_STAGE_PLAN.md).

**Repository snapshots:** `artifacts/final_results_2026-11-05.zip` contains the completed, audited output tree. The earlier `artifacts/results_snapshot.zip` is an incomplete historical snapshot. Prepared features and all three description sources are tracked separately. See [repository contents](docs/REPOSITORY_CONTENTS.md) for extraction and resumption limits.

**Initial preparation on 2026-11-04:** 5,146 real windows, 378 features, all 18 activities, 9 participants; PE text (1,024), PE video (1,024), and frozen MPNet text (768) vectors. Synthetic verification outputs are under `validation/`; completed real outputs are under `results/full/` and archived as described above.

## Run on this machine

The local `.venv` is ready. It reuses existing system numerical/PyTorch packages and contains the added sentence-transformers package. No activation or GPU is required:

```powershell
cd E:\Courses\HDDA\project
.\.venv\Scripts\python.exe scripts\run_study.py check
```

Start the complete study:

```powershell
.\.venv\Scripts\python.exe scripts\run_study.py all
```

This runs H1, the 55 observed folds per source, the H2 shuffled null on 50 random folds per source, participant-held-out CCA, supervised LDA, and the report. It uses one BLAS thread by default. Leave the terminal open. `Ctrl+C` stops it; running the identical command resumes completed JSON records. A changed configuration, code, input hash or numerical-library version requires a new `--output` folder.

The expensive stage repeats seen-only parameter selection for **every** shuffled pairing: 150,000 outer null fits plus their inner fits. Measure one real null fold first if desired:

```powershell
.\.venv\Scripts\python.exe scripts\run_study.py benchmark
```

Timing goes to `results/benchmark/timing.json`; this also evaluates one shuffled real test fold. It does not change the study plan. Runtime depends on the CPU; there is no measured full-study runtime yet.

For shorter sessions, run stages separately:

```powershell
.\.venv\Scripts\python.exe scripts\run_study.py h1
.\.venv\Scripts\python.exe scripts\run_study.py transfer
.\.venv\Scripts\python.exe scripts\run_study.py null --start 0 --stop 100
.\.venv\Scripts\python.exe scripts\run_study.py null --start 100 --stop 1000
.\.venv\Scripts\python.exe scripts\run_study.py lopo
.\.venv\Scripts\python.exe scripts\run_study.py ceiling
.\.venv\Scripts\python.exe scripts\run_study.py report
```

`--start` is inclusive; `--stop` is exclusive. These select existing permutation IDs, not a new random seed. A report remains partial until all required IDs and folds exist; it withholds permutation p-values for incomplete nulls. One process at a time may write a given output directory.

Optional PowerShell wrapper: `powershell -ExecutionPolicy Bypass -File scripts\Run-Study.ps1 -Stage check`.

## Notebook

Open [notebooks/HDDA_CCA_Study.ipynb](notebooks/HDDA_CCA_Study.ipynb). It inspects local inputs and calls the same scripts, so there is only one implementation. Set `RUN_FULL_STUDY = True` to run the complete study from the notebook. The default displays prepared inputs without starting long experiments.

```powershell
.\.venv\Scripts\python.exe -m jupyter lab notebooks\HDDA_CCA_Study.ipynb
```

If JupyterLab is unavailable: `.\.venv\Scripts\python.exe -m pip install jupyterlab`.

## Outputs

| File or directory | Contents |
|---|---|
| `results/full/REPORT.md` | Generated readable report |
| `results/full/summary.json` | Group scores, raw and Holm-adjusted p-values, completion status |
| `results/full/transfer.csv` | Published and random-group CCA/minimal/ridge/chance scores |
| `results/full/figures/` | PCA, feature correlations, H1 nulls, transfer, confusion matrices, canonical weights |
| `results/full/observed/` | Parameters, validation scores, test indices, predictions, per-class confusion, weights |
| `results/full/h1/`, `null/` | Indexed permutations and null statistics, resumable individually |
| `results/full/lopo/`, `supervised_lda.json` | Participant robustness and all-class supervised reference |
| `data/features/windows.csv` | Every window's raw file, row, segment, timestamp, participant and activity |
| `data/*manifest.json`, `data/features/manifest.json` | Input hashes and preparation choices |
| `configs/study.json`, `configs/folds.json` | Fixed grid, seeds, feature definitions and complete class partitions |
| `validation/` | Automated tests, synthetic smoke results, real input preflight and environment |

## Recreate inputs or move to another machine

Use Python 3.11 or 3.12. A fresh environment needs only CPU numerical packages for the actual study:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts\prepare.py download
.\.venv\Scripts\python.exe scripts\prepare.py features
.\.venv\Scripts\python.exe scripts\run_study.py check
```

Keep the three small `data/vectors/*.npz` files with the project; then no encoder download or video download is needed. To rebuild from the supplied repository instead of downloading raw PAMAP2:

```powershell
.\.venv\Scripts\python.exe scripts\prepare.py import --source E:\vs\HAR-ZeroShot-ResMiniNet
.\.venv\Scripts\python.exe scripts\prepare.py features
```

To regenerate the 18 MPNet vectors only:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-mpnet.txt
.\.venv\Scripts\python.exe scripts\prepare.py mpnet --revision e8c3b32edf5434bc2275fc9bab85f82640a19130
```

The exact verified revision and prompts are in `data/vectors/mpnet_text.json`. Existing vectors are verified and reused; choose a separate file/project copy for a different encoder. The MPNet weights are optional after vector extraction. Raw PAMAP2 occupies about 1.8 GB; models, environment and outputs need additional space.

## Verify the implementation

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe scripts\smoke_test.py --output validation\synthetic_smoke_new
```

The smoke test exercises all stages on invented data, recomputes saved prediction metrics, checks idempotent resume, and rejects changed settings. Use a new smoke output directory on each invocation.

Read [docs/METHODS.md](docs/METHODS.md) for exact definitions and [docs/PROPOSAL_REVIEW.md](docs/PROPOSAL_REVIEW.md) for proposal clarifications and the existing-code audit. Do not compare these results directly with neural scores from a different window/channel/protocol setup.
