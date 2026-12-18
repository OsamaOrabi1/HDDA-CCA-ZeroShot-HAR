# Repository contents and result snapshot

## Final course submission

The [Moodle folder](../output/Moodle/) contains the final report, ten slides and code ZIP.
Follow the [reproduction guide](../README.md#reproduce-the-report) from the extracted archive.
The [course sources](../reports/course/) include the seven-page main paper and its appendix.

## Earlier extended report and visual analysis

The extended paper is `output/pdf/HDDA_Final_Report.pdf` (27 pages, including
references and appendices). Editable LaTeX, bibliography, 11 tables
and 20 PDF/PNG figure assets are in `reports/submission/`. Its
`HDDA_LaTeX_Source.zip` compiles independently of the experiment data folders;
the figure gallery and compilation instructions are included. Figure/table
manifests bind the visual analysis to the audited numerical run. Validation is
recorded in `validation/submission_verification.json`.

## December follow-up

The [presentation and script](../reports/progress_slides/README.md) cover the primary study and six exploratory follow-ups.
The [server run guide](DEFENSE_SERVER_RUN.md) lists the December input and result archives and explains how to restore them. The [December tables](../reports/defense/tables/) can be read directly on GitHub.

## Completed study: 5 November 2026

`FINAL_REPORT.md` is the audited narrative report. `reports/final/` contains the
compact final tables, summary, audit, run manifest, supervised reference, confusion
matrices and figures for direct inspection on GitHub.

`artifacts/final_results_2026-11-05.zip` preserves the complete `results/full/`
tree, including all 150,000 H2 null records, 3,000 H1 permutations, observed and
participant-held-out predictions/weights, generated figures and final audit.
Its adjacent manifest gives every archived file's SHA256 and the archive checksum.
Extract into the project root to restore `results/full/`. This final snapshot
supersedes the partial snapshot below for reporting; the earlier file is history.
`scripts/audit_results.py --replay` can audit compatible local outputs without
recomputing the full null.

The original numerical code and inputs were not altered to produce the final
report. New audit/report utilities are outside the completed run's numerical
identity. The December fits are archived separately.

## Original partial snapshot

The repository includes the project proposal, all implementation code, tests,
documentation and execution plan, the executed preparation notebook, frozen
description vectors, the prepared 378-feature table, window metadata, provenance
manifests, and the recorded synthetic validation evidence.

`artifacts/results_snapshot.zip` preserves the real experiment records that existed
when the repository was prepared. Its adjacent manifest records the capture times,
member hashes, member counts and archive SHA256. The archive has passed ZIP CRC
verification. This is an **incomplete experiment snapshot**, not a final report:
at inspection the run contained H1, observed transfer and a partially completed
shuffled null; it had no summary/report or participant robustness outputs.

Extract this ZIP into the project root to restore its `results/...` records. Keep
it as evidence even if the current machine's `results/` later advances. Resuming
requires matching the original code, configuration, numerical-library/Python
versions and input identities in `results/full/run.json`. Paths are also part of
that identity, so moving the snapshot to a different checkout does not guarantee
automatic resumption. Start a new run/output folder on another machine unless
compatibility is established; do not bypass the identity checks.

Raw PAMAP2 (~1.73 GB), downloaded model caches, the local virtual environment,
temporary files and the changing `results/` tree are excluded from ordinary Git.
Raw files can be reacquired with `scripts/prepare.py download`; features can be
rebuilt with `scripts/prepare.py features`. The prepared feature NPZ and frozen
vectors are already tracked, so reproducing the numerical study does not require
redownloading raw data or encoder weights.

The repository also retains earlier synthetic validation runs as historical test
evidence. The latest recorded verification is identified by
`validation/verification.json`. Synthetic scores must never be used as PAMAP2
findings.
