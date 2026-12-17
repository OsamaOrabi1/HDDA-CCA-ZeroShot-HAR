# Project presentation: speaking script

This script follows the current 27-slide presentation. Read the paragraphs aloud.
The short italic lines are actions for the speaker, not words to read.

For the main talk, present slides 1-17, then move to slides 23-27. Slides 18-22
are backup slides for questions. A script is included for every slide.

## Slide 1. Zero-shot activity recognition

Hello everyone. Our project studies how to recognize human activities using
wearable sensors and activity descriptions.

The main idea is simple. Can a model recognize an activity even when it has not
trained on sensor examples of that activity? This is called zero-shot activity
recognition. We will explain our method, show the results, and describe what we
plan to test next.

## Slide 2. Can descriptions help recognize a new activity?

Usually, we need labelled sensor recordings for each activity we want to
recognize. Collecting these recordings takes time.

We ask whether activity descriptions can help. In this example, the model learns
from fourteen activities. It then chooses between four different activities,
including walking and sitting. It has their descriptions, but it has not trained
on their sensor examples.

Our goal is to reduce the need to collect new labelled recordings for every
activity.

## Slide 3. The data: wearable signals and activity descriptions

We use the PAMAP2 dataset, with nine participants and eighteen activities.
The sensors are placed on the hand, chest, and ankle.

We divide the signals into short sections of about five seconds. This gives us
5,146 sections. We describe each section using 378 numerical features, such as
summary measurements of the signal.

We compare three sources of activity descriptions: PE text, MPNet text, and PE
video. Their vectors are already available. We do not train a new neural network.

## Slide 4. Learn the link using seen activities only

We first put the sensor features on a common scale. Then we use PCA to represent
them with fewer numbers.

Next, we use CCA to find a shared space for sensor features and activity
descriptions. In simple words, CCA looks for related patterns on the two sides.

For a new sensor section, we choose the closest unseen activity description.
We also compare this method with a simple linear method called ridge regression.
We choose the model settings using training activities only.

## Slide 5. Three questions guide the experiment

We have three research questions.

First, do sensor features and activity descriptions show a meaningful connection?
We expect correct pairs to match more strongly than randomly mixed pairs.

Second, can this connection help recognize activities excluded from training?
We expect performance above chance.

Third, does tuned CCA improve on a simpler CCA model? We expect a gain, but we
need to check whether that gain is consistent.

## Slide 6. We test many fixed activity splits

We test five published activity splits. We also create ten different groupings,
each with five splits. That gives fifty additional splits for each description
source.

In each test, the model chooses between three or four unseen activities. The
average chance score is about twenty-eight percent.

We choose settings without using the final test activities. These different
groupings help us check sensitivity, but they reuse the same people and data.
They are not independent new datasets.

## Slide 7. H1: text descriptions show low-rank alignment

*Point to the bars, then the vertical line and the table.*

The bars show alignment scores after we randomly mix the activity descriptions.
The vertical line shows the score with correct pairs. In this MPNet example,
the correct pairs give a much stronger score.

MPNet passes this test at all three settings shown in the table. PE text passes
at two settings. PE video does not pass at these settings.

This supports a connection for the text descriptions. We still need a separate
test to show whether that connection helps prediction.

## Slide 8. H2: descriptions help recognize unseen activities

*Point to the three model bars, then the chance bar.*

Here we measure recognition of unseen activities. The score gives equal weight
to each activity within a test split.

PE text reaches about fifty percent. MPNet reaches about fifty-five percent,
and PE video reaches about fifty-three percent. All are above the average chance
score of about twenty-eight percent.

MPNet has the highest observed average. These results apply to choosing among
three or four unseen activities, rather than all eighteen at once.

## Slide 9. Correct pairings beat the shuffled-description null

We also ask whether the correct descriptions matter.

For each source, we randomly mix the descriptions one thousand times and repeat
the training and tuning process. The bars show these shuffled results. The solid
line shows the result with correct descriptions.

For all three sources, the correct descriptions perform much better than the
shuffled results. All three pass the statistical test after we account for making
several comparisons. This supports useful transfer from the descriptions.

## Slide 10. H3: the regularization gain remains uncertain

Regularization limits how strongly the model fits the training data.
Here we compare tuned CCA with a simpler CCA model.

The average gains are positive. MPNet has the largest gain, at about 3.65
percentage points. But the plot shows that it does not improve in every grouping.
Some points are below zero.

After the statistical correction, we cannot confirm a reliable improvement.
This does not prove that the gain is zero. Also, this comparison changes several
settings together, so it does not isolate regularization alone.

## Slide 11. Simple linear baselines remain competitive

This chart compares tuned CCA, simpler CCA, and ridge regression on the same
activity splits.

Tuned CCA has the highest average for each source, but the simpler methods are
quite close. With MPNet, the scores are about fifty-five percent for tuned CCA,
fifty-two percent for simpler CCA, and fifty-three percent for ridge.

The practical message is that simple linear methods are useful reference points.
These average differences alone do not establish a reliable advantage.

## Slide 12. One activity split can reverse the ranking

This slide shows why we should not rely on only one grouping of activities.

For PE video, simpler CCA performs better on the published grouping: about
fifty-eight percent compared with forty-five percent for tuned CCA.

Across the random groupings, the order reverses. Tuned CCA averages about
fifty-three percent, compared with fifty-one percent for simpler CCA.

So the choice of activity split can change our conclusion. We need to show
both results.

## Slide 13. Held-out people have unequal activity coverage

We also test on a person who is excluded from training and tuning.
The upper plot shows MPNet accuracy for each held-out person. The lower plot
shows how many activities that person contributes.

The scores vary, but the people do not all perform the same activities.
For example, participant 109 has only five activities.

This means a high score can come from a narrower set of activities. We must
check activity coverage before comparing these participant scores.

## Slide 14. Good average accuracy hides severe failures

This plot shows how often the MPNet model correctly recognizes each selected
activity on the published splits.

Running, Nordic walking, and vacuum cleaning score above ninety-five percent.
But standing and car driving score zero, and cycling is only about three and
a half percent.

So a reasonable overall average does not mean the model works well for every
activity. We need to investigate which labels receive these wrong predictions
and why.

## Slide 15. Supervised LDA provides a separate reference

We also run LDA, a supervised classification method. It learns from labelled
examples and predicts among all eighteen activity labels.

Its average score across participants is about seventy-nine percent. If we first
pool the predictions and then give each activity equal weight, the score is about
sixty-eight percent. The difference comes from how we summarize uneven data.

This is a separate reference task. It uses training labels and a different set
of candidate activities, so we cannot directly rank it against our zero-shot scores.

## Slide 16. The code and saved evidence have been checked

We checked the code as well as the results. All seventeen automated checks passed.
They cover calculations, data handling, and keeping test data out of model fitting.

We also checked 150,000 saved records from the shuffled-description experiments.
We repeated thirty selected calculations and confirmed their results.

These checks help us trust the implementation and the saved numbers. They do
not remove the limits of the dataset or replace testing on new data.

## Slide 17. What we found and what comes next

Our main finding is that activity descriptions can support recognition of unseen
activities with a linear model. MPNet has the highest observed average in this study.

However, we have not confirmed a reliable advantage from the tuned CCA settings.
We also found strong differences across activities and test splits.

The original experiments, checks, and report are complete. Next, we plan to
separate the effects of individual settings, explain the failures, and test broader
conditions.

*For the main talk, move to slide 23. Slides 18-22 provide details if needed.*

## Slide 18. Backup: all H1 tests

This table contains all the alignment tests. We test three description sources
at three description dimensions, giving nine comparisons.

The adjusted p-values account for testing several comparisons. We use a threshold
of 0.05.

MPNet passes all three tests. PE text passes at dimensions two and three, but not
five. PE video does not pass these tests. This table supports our alignment finding;
prediction of unseen activities is tested separately.

## Slide 19. Backup: PCA and the CCA invariance check

The left plot shows how much sensor variation PCA keeps. Thirty-two components
keep about seventy-nine percent. One hundred and twenty-eight keep about
ninety-six percent.

The right plot checks unrestricted CCA. The curves for the description sources
and a simple activity-label representation almost overlap.

This means a high unrestricted correlation score alone cannot show that the
descriptions contain useful meaning. That is why we use restricted description
dimensions and shuffled comparisons in our alignment test.

## Slide 20. Backup: every activity and description source

This heatmap shows all eighteen activities for the three description sources.
Darker cells mean higher recall, which is the percentage of examples correctly
recognized for that activity.

The pattern changes across sources. A source that works well for one activity
can fail on another.

These are results from the published activity splits. Each activity is still tested
against its own group of three or four candidates. This is not an eighteen-way test.

## Slide 21. Backup: activity coverage across all people

This heatmap shows how much data we have for each activity and participant.
Darker cells mean more sensor sections, and empty cells mean no prepared examples.

The coverage is uneven. Watching TV and car driving appear only for participant
101. Participant 109 has only five activities.

This explains an important challenge: when we hold out different people, the
available training and test activities change. We need to report that coverage
alongside the accuracy.

## Slide 22. Backup: all 17 automated checks

This slide lists the seventeen automated checks. They cover feature extraction,
data windows, CCA and ridge calculations, and the evaluation metrics.

They also check that test data stays out of fitting and that incorrect saved
results are rejected.

All seventeen passed. This supports the correctness of the implementation.
It does not prove that the model will work equally well for new people,
activities, or datasets.

## Slide 23. Next: isolate what actually improves CCA

Our first next step is to understand which settings cause an improvement.
The current comparison changes several things together.

We will change one factor at a time: the sensor penalty, the description penalty,
the sensor PCA dimension, the description dimension, and the correlation weighting.

We will keep the activity splits and tuning rules the same. This will help us
separate the effects of individual choices. These experiments are planned;
we have not run them yet.

## Slide 24. Next: explain the failed activity predictions

We will start with the saved predictions. For activities with low or zero recall,
we will check which wrong labels the model chooses.

We will also check whether one candidate attracts too many predictions.

Another question concerns PE video. It helps unseen prediction, but it does not
pass our low-dimensional alignment test. These tests ask different questions.
We want to understand which patterns explain the difference.

The outputs will include confusion plots, prediction counts, and comparisons of
similarity scores.

## Slide 25. Next: test broader and person-independent settings

We plan three broader checks.

First, compare the methods on the same held-out people and supported activities.
Second, let the model choose among both seen and unseen labels, instead of only
three or four unseen labels. We will report how well it handles each group.

Third, prepare a second dataset. We will check its sensors and activity coverage
first, then fix the method before evaluating it. This will give stronger evidence
about whether our findings extend beyond PAMAP2.

## Slide 26. Next: check sensitivity and preserve reproducibility

We also want to know how much the results depend on our input choices.
We will fix a small set of description wordings in advance and compare groups
of sensor features.

We may test more activity splits, but these still reuse the same people and
activities. More splits do not give us independent new data.

For future runs, we will record the exact model versions and settings. This makes
new results easier to reproduce, while the missing version details from the
original PE vectors remain a limitation.

## Slide 27. Plan for the coming three weeks

In week one, we plan to fix the comparisons and investigate the failed activities.
The outputs will be a clear experiment plan and diagnostic plots.

In week two, we plan to run the controlled comparisons and test broader prediction
settings.

In week three, we plan to check sensitivity, review the new results, and update
the report. External dataset testing will follow when its data preparation is ready.

Our aim is to explain what works, where it fails, and how far the findings extend.
Thank you. We are ready for your questions.

---

## Quick term guide for rehearsal

- **Zero-shot:** recognizing an activity without training on its sensor examples.
- **Seen / unseen:** included / excluded from sensor training in that split.
- **Feature:** a number that describes part of a sensor signal.
- **Vector:** a list of numbers representing a signal or description.
- **PCA:** a way to summarize many measurements using fewer components.
- **CCA:** a method that finds related patterns in two sets of measurements.
- **Regularization:** limiting model fitting to reduce sensitivity to training data.
- **Ridge regression:** a linear prediction method with regularization.
- **LDA:** a supervised method for separating labelled activity classes.
- **LOPO:** leave one participant out of training and test on that person.
- **Recall:** the fraction of examples of an activity recognized correctly.
- **Percentage points:** the difference between two percentage scores; for example,
  55% minus 52% is 3 percentage points.
- **Shuffled comparison:** mixing activity-description pairs to check whether correct
  matching matters.
- **Adjusted p-value:** a statistical measure corrected for making several comparisons.

## Evidence used to prepare this script

The slide order and wording follow `slide_outline.json` and the current
`output/presentation/HDDA_Project_Progress.pptx`. Numerical findings follow the
audited results summarized in the slide notes. The proposed follow-ups follow
`research_gaps_review.pdf` and the qualifications recorded in
`LECTURER_REQUIREMENTS_AND_NEXT_STEPS.md`. No new experimental results are added.
