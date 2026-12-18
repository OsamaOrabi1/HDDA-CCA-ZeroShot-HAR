# HDDA HAR research project

Yazan Alnakri and Osama Orabi, Innopolis University

This archive reproduces the course report on CPU from prepared PAMAP2 features and fixed activity descriptions. It includes the experiment implementation, fold assignments, frozen inputs, original predictions, compact permutation statistics, follow-up predictions and LaTeX source. It excludes raw recordings, model downloads, virtual environments and redundant weight files. No GPU, Git clone or access to the authors' machine is required.

## Quick reproduction

Extract the ZIP to a short path, open a terminal in the folder containing reproduce.py and use 64-bit Python 3.12. On Windows run

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe reproduce.py
~~~

On Linux or macOS run

~~~sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python reproduce.py
~~~

Use the environment's Python for all commands below. On Windows replace python with .\.venv\Scripts\python.exe if the environment is inactive. The quick path verifies input hashes, runs 17 tests, checks predictions and statistics, and builds all 11 tables and 20 figures. To also build HDDA_HAR_Report.pdf, install a full TeX Live or MiKTeX distribution with pdfLaTeX and BibTeX on PATH and run

~~~sh
python reproduce.py --pdf
~~~

The NeurIPS 2025 style is bundled unmodified from https://media.neurips.cc/Conferences/NeurIPS2025/Styles.zip. Use the preprint option. A fresh extraction contains no prebuilt tables or plots. The numerical summaries are reproducible even when PDF creation dates or font metadata differ.

## Where each result comes from

| Report items | Script in scripts/ | Output |
|---|---|---|
| Original data, SVD, H1, H2, H3, supervised and participant controls | run_study.py, audit_results.py, check_course.py | results/full, with the original audit, summary and confusion matrices |
| Figures 1, 2, 5–14 and 16–20 | build_submission_figures.py | reports/submission/figures and visual_analysis.json in its parent |
| Tables 1–6 and 11 | build_submission_tables.py | reports/submission/tables and results_macros.tex in its parent |
| Follow-up comparisons, matched draws and ablations | run_defense.py, check_defense_results.py | reports/defense/verified_metrics.json and the saved CSVs in results/defense_20261217_4d83e5b2/results |
| Figures 3, 4 and 15 | plot_defense_results.py | reports/defense |
| Tables 7–10, paired effects, familiar-label count, chance and class changes | build_course_tables.py | reports/course/tables and reports/course/details.json |
| Report text, appendix and references | reproduce.py --pdf | reports/course/main.tex, appendix.tex and references.bib are the sources |

The quick path recomputes statistics from saved prediction records and the compact null arrays. Null arrays contain 3,000 alignment records at three ranks and 150,000 transfer scores. They have no per-window null predictions. The original audit includes its historical replay counts. To regenerate all permutations use the full refit below. The fixed seeds are in configs/study.json. The ten regroupings reuse the same data. The original means weight folds equally, while the follow-up means weight activities equally.

## Fresh model fits

To rerun the six follow-up stages from the frozen source vectors, check all ten output CSVs against the server run to absolute tolerance 1e-10, and rebuild the analysis, use

~~~sh
python reproduce.py --refit-followup
~~~

This creates rerun/followup and takes several minutes on a desktop CPU. Use a fresh extraction for another refit. The original and follow-up scripts intentionally use distinct result directories. The supplied reference predictions allow the follow-up to check whether the baseline agrees with the original study. The small followup.sha256 describes the inputs needed for this rerun. The historical server manifest accompanies the saved results separately.

The full original study repeats nested tuning for 150,000 null fits and can take many hours. Allow extra disk space for over 150,000 records. Keep results/full intact for the quick path. To run independently and compare the new summary and audit against the saved records, run

~~~sh
python scripts/run_study.py all --output rerun/original
python scripts/audit_results.py --output rerun/original --replay
~~~

The first command resumes when repeated with the same environment and settings. The second audits a complete run in its own environment. Inspect rerun/original/summary.json and AUDIT.json. The default analysis always uses the supplied evidence to preserve the paper's run identity. Numerical library versions, BLAS and hardware can affect last digits or ties.

## Dataset and provenance

[PAMAP2 on UCI](https://archive.ics.uci.edu/dataset/231/pamap2+physical+activity+monitoring) is the public sensor dataset. The prepared input has 5,146 rows and 378 columns. To download raw data and generate features separately, run

~~~sh
python scripts/prepare.py download
python scripts/prepare.py features --output rerun/features
~~~

The optional download is about 650 MB before unpacking. The frozen vectors in data/vectors are experimental inputs. They allow identical experiments without downloading videos or training an encoder. See data/provenance.json and data/vectors/mpnet_text.json. The original PE video checkpoint revision is unknown, so rebuilding the upstream embeddings from raw video is outside this archive. File hashes cover the supplied vectors. The repository at https://github.com/OsamaOrabi1/HDDA-CCA-ZeroShot-HAR also hosts the original archives and the longer project materials.
