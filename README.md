# Zero-shot activity recognition with wearable sensors and activity descriptions

**HDDA research project · Innopolis University · 18 December 2026**

Yazan Alnakri and Osama Orabi

## Final submission

| Material | Open or download |
| --- | --- |
| **Final report** | [Read the paper (PDF)](output/Moodle/HDDA_HAR_Report.pdf) · 7 pages of main text, references on page 8, appendices on pages 9–23 |
| **Final slides** | [View the 10-slide presentation (PDF)](output/Moodle/HDDA_HAR_Slides.pdf) |
| **Code and evidence** | [Download the reproducible code ZIP (24.7 MiB)](https://raw.githubusercontent.com/OsamaOrabi1/HDDA-CCA-ZeroShot-HAR/main/output/Moodle/HDDA_HAR_Code.zip) · [Instructions and figure-by-figure guide](reports/course/README.md) |

[All three submission files](output/Moodle/) · [LaTeX source](reports/course/main.tex) · [Appendix](reports/course/appendix.tex) · [Speaker notes](output/Rehearsal/HDDA_HAR_Speaking_Script.md) · [Slides with script (PDF)](output/Rehearsal/HDDA_HAR_Speaking_Script.pdf)

## Reproduce the report

Download the **code ZIP** above and extract it to a new folder. Open a terminal in the extracted folder containing `reproduce.py`, `requirements.txt` and `checksums.sha256`. These commands use the ZIP's directory layout. If you cloned this repository, first extract `output/Moodle/HDDA_HAR_Code.zip` outside the checkout.

Use **64-bit Python 3.12** on a CPU. The ZIP includes the prepared PAMAP2 features, frozen descriptions, fixed splits, saved predictions and permutation scores. No GPU, server access or raw dataset download is required.

**Windows PowerShell**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe reproduce.py
```

**Linux or macOS**

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python reproduce.py
```

This checks input hashes, runs 17 tests, recalculates metrics and statistical comparisons from saved evidence, and regenerates **20 figures and 11 tables**. Look for `Rebuilt 20 figures and 11 tables.` The [result-to-script map](reports/course/README.md#where-each-result-comes-from) and Appendix E identify the generator for each item.

### Build the PDF or refit the models

Run these commands in the same extracted folder. On Windows, use `.\.venv\Scripts\python.exe` in place of `python`.

| Goal | Command |
| --- | --- |
| Rebuild the paper, including all figures and tables | `python reproduce.py --pdf` |
| Refit all six follow-up stages and compare ten CSV files with the server results | `python reproduce.py --refit-followup` |
| Do both in one run | `python reproduce.py --refit-followup --pdf` |

The PDF build requires pdfLaTeX and BibTeX on your PATH, available in TeX Live or MiKTeX. The output is `HDDA_HAR_Report.pdf` in the extracted folder. The follow-up refit takes several minutes and creates `rerun/followup/`. Start with a fresh extraction for each follow-up refit.

**Full original study.** To retrain the original models and recompute all 150,000 shuffled transfer fits, run the two commands below. Allow many hours and space for over 150,000 records. The separate output directory preserves the evidence used by the report.

```sh
python scripts/run_study.py all --output rerun/original
python scripts/audit_results.py --output rerun/original --replay
```

Compare `rerun/original/summary.json` and `rerun/original/AUDIT.json` with the corresponding files in `results/full/`. The report builder always uses the supplied evidence. See [dataset access and frozen input provenance](reports/course/README.md#dataset-and-provenance) for optional raw-data preparation and the limits of recreating the upstream video vectors.

## What we found

Can a wearable recognize an activity without training recordings of that activity? We tested PCA, regularized canonical correlation analysis (CCA) and linear baselines on 5,146 sensor windows from nine people performing 18 activities.

- **Correct descriptions helped.** With three or four unseen choices, MPNet text reached 55.46% mean fold recall against 28.33% uniform chance. All three original sources beat shuffled assignments after Holm correction. The advantage of tuning over minimal CCA remained uncertain.
- **Moving skeletons improved recall in 8 of 10 groupings.** In the exploratory comparison, which weighted activities equally, recall rose from 52.16% for real video to 59.71% for skeletons.
- **The candidate labels mattered.** On the same unseen windows from held-out people, skeleton recall fell from 66.19% to 15.61% when all 18 labels could compete.

## Supporting evidence and earlier work

- [November study and audit](reports/final/AUDIT.md) · [Original metrics](reports/final/main_metrics.csv) · [Methods](docs/METHODS.md)
- [December experiment plan](docs/DEFENSE_EXPERIMENTS.md) · [Findings and plots](reports/defense/RESULTS_AND_RECOMMENDATIONS.md) · [CSV tables](reports/defense/tables/) · [Verified metrics](reports/defense/verified_metrics.json)
- [Repository workflow for a full checkout](docs/REPOSITORY_WORKFLOW.md) · [Archived results and manifests](docs/REPOSITORY_CONTENTS.md) · [December server run](docs/DEFENSE_SERVER_RUN.md)
- Earlier versions for reference only include the [extended 27-page report](output/pdf/HDDA_Final_Report.pdf) and [31-slide presentation](reports/progress_slides/README.md). Use the [final submission](#final-submission) above for assessment.
