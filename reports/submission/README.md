# Earlier extended LaTeX report

For the final course submission, see the [seven-page paper with appendices](../../output/Moodle/HDDA_HAR_Report.pdf) and [reproduction guide](../../README.md#reproduce-the-report). The instructions below describe the earlier 27-page version.

- `main.tex` includes the December experiments in `followup.tex` and the visual appendix.
- `references.bib` and `main.bbl`: bibliography source and resolved bibliography.
- `results_macros.tex`, `tables/`: numeric macros and seven tables generated from audited evidence.
- `figures/` contains 17 original figures and three December figures in PDF and PNG. Four additional tables are in `followup.tex`.
- `FIGURE_GALLERY.md`: browsable figure gallery with descriptive scopes.
- `../../output/pdf/HDDA_Final_Report.pdf`: final compiled PDF.

Compile in this folder using a standard LaTeX distribution:

```text
pdflatex -interaction=nonstopmode -halt-on-error main.tex
bibtex main
pdflatex -interaction=nonstopmode -halt-on-error main.tex
pdflatex -interaction=nonstopmode -halt-on-error main.tex
```

Or run `python scripts/compile_submission.py` from the project root. It runs the
four passes and copies the final PDF to `output/pdf/`.

The source archive includes the LaTeX inputs and all referenced figures, so the
paper can compile independently of the experiment folders. Regenerating figures
and tables requires the full project and compatible audited numerical inputs:

```text
python scripts/restore_results.py --full
python scripts/check_defense_results.py
python scripts/build_submission_figures.py
python scripts/build_submission_tables.py
python scripts/compile_submission.py
```

The figure generator verifies the original numerical-code/input hashes. Its
checked null cache is bound to the original run and audit. Additional covariance,
class-geometry and standardized-coefficient views are descriptive, not new
confirmatory experiments. The original numerical code and results were not changed.

The final course version uses the NeurIPS preprint style and includes the required team contributions. Its [LaTeX source](../course/main.tex) reuses the figures and generated tables in this directory.
