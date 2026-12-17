# Presentation coverage and follow-up plan

The revised deck has 27 slides. Slides 1-17 present the completed study, slides
18-22 retain the backup material, and slides 23-27 give the proposed next stage.
No follow-up experiments have been run for this revision.

| Lecturer requirement | Coverage |
| --- | --- |
| Problem and motivation | Slide 2: recognizing activities absent from sensor training; collecting fresh labels for every activity is costly |
| Research question and hypothesis | Slide 5: H1 alignment, H2 unseen transfer, H3 improvement over minimal CCA; expected directions are explicit |
| Dataset and methodology | Slides 3-4 and 6: PAMAP2, frozen descriptions, linear alignment, nested tuning and activity splits |
| Experiments and preliminary results | Slides 7-16: H1/H2/H3, baselines, split sensitivity, LOPO, class failures, LDA and validation; detail on 18-22 |
| Analysis and challenges | Slides 10-15 and 17: inconclusive H3, split dependence, uneven participant coverage, zero-recall classes and task differences |
| Next steps in the coming weeks | Slides 23-27: controlled ablations, diagnosis, broader evaluation, sensitivity/provenance and a proposed three-week schedule |

## How the supplied review informs the plan

Source: `research_gaps_review.pdf`, sections 1-4. The review is a supplied
critique, not evidence that the proposed experiments have succeeded.

1. **Isolate H3 factors.** Freeze a reference and the comparison matrix. Vary
   sensor-side ridge, description-side ridge, sensor PCA, description rank and
   correlation weighting separately. Keep folds, candidate sets and tuning rules
   matched. Choose settings using inner validation only. Report paired gains and
   per-class outcomes; prespecify the correction family before new tests.
2. **Diagnose failures using saved evidence.** Inspect confusion matrices,
   candidate prediction frequencies and cosine margins. Test whether a dominant
   candidate attracts errors before calling the behavior hubness. Investigate
   the PE-video H1/H2 difference as alignment versus transfer, not a logical
   contradiction between the tests.
3. **Broaden evaluation.** Match baselines under participant-held-out splits and
   disclose class support. Add generalized zero-shot evaluation with all seen
   and unseen labels as candidates, reporting seen and unseen macro accuracy
   plus their harmonic mean. Select any calibration on inner validation.
   Check a second dataset's sensor modalities, descriptions and person/activity
   coverage before committing to external runs. Freeze the method before
   inspecting external outcomes.
4. **Check sensitivity and provenance.** Lock 3-5 prompt templates and feature
   block comparisons in advance. If feasible, characterize sensitivity with
   50-100 fixed regroupings. Record exact checkpoint revisions, extraction
   settings, vector hashes and seeds for future embeddings.

## Qualifications to the review

- It does not include a formal power analysis. The H3 result is inconclusive;
  a positive mean gain with an adjusted p-value above the threshold neither
  confirms a benefit nor establishes no effect. Ten nonzero pairs have a
  two-sided exact signed-rank floor of 2/2^10 = 0.001953125, but this fact alone
  does not establish the detectable effect size or prove the test could only
  detect an enormous effect.
- Additional regroupings reuse the same people and activities. They measure
  split sensitivity and do not create independent replication. Any resampling
  analysis must specify its unit and assumptions; nine people remain a small
  base for participant-level uncertainty.
- Sharing participants across seen and unseen classes is part of the main
  class-transfer protocol. It limits claims about new people, but it is not by
  itself proof of accidental preprocessing leakage. PAMAP2's incomplete coverage
  requires class- and fold-specific support checks under LOPO.
- Uniform candidate chance is 25% for four classes or 33.33% for three. The
  equally weighted five-fold average is 28.33%. Existing 55.46% MPNet accuracy
  is restricted-candidate performance, not an 18-way result.
- Future checkpoint logging cannot identify an unknown historical revision from
  vector hashes alone. Preserve the existing vectors and acknowledge the
  original provenance limit rather than inventing a checkpoint identity.

## Proposed schedule

| Period | Work | Reviewable output |
| --- | --- | --- |
| Week 1 | Lock comparisons and metrics, inspect failed classes, audit coverage | Ablation matrix and diagnostic plots |
| Week 2 | Controlled H3 ablations; pilot matched participant-held-out and generalized zero-shot tests | Paired effects and seen/unseen metrics |
| Week 3 | Sensitivity checks, uncertainty analysis, audit and report update | Audited plots and revised conclusions |

The schedule is a proposal, not a course deadline or a guaranteed runtime.
External validation follows only when dataset preparation and coverage checks
are ready. Scope large null campaigns after measuring pilot runtime. Keep the
original completed run unchanged.
