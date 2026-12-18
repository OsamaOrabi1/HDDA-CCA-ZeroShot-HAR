# Earlier presentations

For the final talk, open the [10-slide PDF](../../output/Moodle/HDDA_HAR_Slides.pdf) and [two-speaker script](../../output/Rehearsal/HDDA_HAR_Speaking_Script.md).

## Extended presentation and Q&A

Open the [31-slide PowerPoint](../../output/presentation/HDDA_Final_Presentation.pptx) and [matching speaking script](presentation_script.md).
Slides 1–23 are the main talk. Slides 24–31 answer likely questions, including the HDDA methods on slide 30.
The [oral review](../../output/pdf/HDDA_Oral_Review.pdf) gives short answers and examples.

## November progress presentation

The remaining instructions and the JSON files in this folder describe the earlier progress deck. Its original [speaking script](progress_script_november.md) is archived separately. The progress scripts rebuild that earlier version only.

Open `output/presentation/HDDA_Project_Progress.pptx` in PowerPoint.

The deck contains 17 main slides, 5 backup slides and 5 follow-up slides. The main story covers the
task, data, method, H1/H2/H3 tests, baseline comparisons, split sensitivity,
participant-held-out evaluation, activity failures, supervised LDA reference,
validation and optional next work. Backup slides contain all H1 tests, PCA and
CCA invariance diagnostics, full activity results, participant coverage and all
17 automated checks. Speaker notes contain explanations and evidence pointers.
The same notes are available in `presenter_notes.md`. Slides 23-27 follow the
supplied `research_gaps_review.pdf`: controlled H3 comparisons, failure diagnosis,
broader evaluation, sensitivity/provenance and a proposed three-week schedule.
`LECTURER_REQUIREMENTS_AND_NEXT_STEPS.md` maps all six lecturer requirements to
slides and explains qualifications to the review. Follow-up results are not yet
available.

All numbers come from the existing audited study. No experiments were rerun or
changed to create the slides. MPNet has the highest observed mean, but the deck
does not claim a confirmed advantage over other sources or a confirmed H3 gain.

## Rebuild

From the project root, with the project Python dependencies installed:

```powershell
python scripts/build_progress_slide_assets.py
```

The deck builder uses the installed Codex presentation skill and its Artifact
Tool runtime. It supports `RUNTIME_NODE_MODULES`, `PRESENTATIONS_SKILL_DIR` and
`RUNTIME_PYTHON` overrides. With the current Windows installation:

```powershell
& "$env:USERPROFILE/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node.exe" scripts/build_progress_deck.mjs --output=tmp/progress_original_22.pptx
& "$env:USERPROFILE/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node.exe" scripts/update_progress_deck.mjs --source=tmp/progress_original_22.pptx --output=output/presentation/HDDA_Project_Progress_rebuilt.pptx
```

Choose a new output filename for each build. Finalization preserves existing
files. Charts, tables, diagrams and text are editable PowerPoint objects. The
scientific diagnostic plots are embedded PNGs generated from saved evidence.

## Verification

The delivered 27-slide PPTX was imported again and every slide was rendered.
All changed and new slides were visually inspected. The other 19 slides render
pixel-identically to the previous deck. Package, layout, native chart/workbook and font checks passed
with zero layout warnings. This is portable package and rendering validation;
the deck was not opened in the native Microsoft PowerPoint application.

Original chart XML and embedded workbooks were preserved byte-for-byte after
checking the imported series. `validation.json` records the automated checks and
SHA-256 of the delivered deck.
