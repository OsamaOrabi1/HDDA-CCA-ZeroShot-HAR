# HDDA defense findings and recommendations

The skeleton descriptions helped when the model chose among a few new activities. When familiar activities were also valid answers, the model often chose one of them instead. Those two results are the strongest story for the final presentation.

All six planned stages finished on 17 December 2026 in 211 seconds. The downloaded archive and all 2,458 result files passed checksum verification. The [verification script](../../scripts/check_defense_results.py) recalculated scores from saved predictions and checked the original PE video replay, cycling controls, fixed CCA comparisons and held-out participant summaries. See the [verified numbers](verified_metrics.json), [CSV tables](tables/) and [raw run archive](../../artifacts/defense_20261217_4d83e5b2.tar.gz).

## What to show in the main talk

### 1. Skeleton descriptions improved recognition on most activity groupings

The same model learned from the same wearable recordings. We changed how each activity was described, using either real videos or videos of moving skeletons. We applied the same tuning rules to each source. Each test offered three or four unfamiliar activities. We measured recall for each activity, then gave all 18 activities equal weight.

| Description | Tuned CCA | Minimal CCA | Ridge regression |
| --- | ---: | ---: | ---: |
| PE text | 49.81% | 48.49% | 48.82% |
| MPNet text | 54.76% | 51.19% | 52.29% |
| Real video | 52.16% | 50.28% | 48.18% |
| Rendered skeletons | **59.71%** | 52.31% | 50.29% |

The text rows use the original saved predictions with the December weighting. All entries average the same ten regroupings. Chance is 27.78%. MPNet led the original three sources. Skeletons had the highest observed mean among the four in this exploratory comparison.

![Paired mean recall](paired_recall.png)

With tuned CCA, the gain over real video averaged **7.55 percentage points**. Skeletons won 8 of 10 regroupings. Differences ranged from −4.24 to +15.31 points, with an SD of 7.00 points. The separate published grouping gave 69.00% versus 46.13%, a much larger gain of 22.86 points. Reporting only that grouping would overstate the typical improvement.

The full comparison used 594 skeleton clips and 177 real clips. Five additional samples matched the real clip count for each activity. Skeletons averaged 59.16% across these draws, with individual draw means from 56.46% to 63.15%. All five means exceeded 52.16%. Having more clips alone appears insufficient to explain the gain. Clip selection, movement content and rendering still differ, and the original real-video encoder revision is unknown.

### 2. Familiar labels made recognition much harder

We left one participant out of training and tuning at a time. We then scored the same unseen activity windows twice, first with just their three or four unseen choices, then with all 18 labels. These numbers come from the published grouping and pool predictions by activity across people. Keep them separate from the ten-regrouping experiment above.

![Recall on the same held-out people](held_out_people.png)

| Tuned CCA description | Restricted unseen recall | All 18, unseen recall | All 18, seen recall | Harmonic mean |
| --- | ---: | ---: | ---: | ---: |
| PE text | 41.29% | 7.20% | 66.02% | 12.98% |
| Real video | 43.28% | 4.09% | 67.27% | 7.70% |
| MPNet text | 58.40% | 14.78% | 61.17% | 23.81% |
| Rendered skeletons | **66.19%** | **15.61%** | 69.94% | 25.52% |

With all 18 labels available, skeleton CCA selected a training activity for 4,017 of the 5,146 unseen windows (78.06%). This is a count of individual windows. The recall columns give each activity equal weight. The 15.61% figure measures unseen activities only. Uniform guessing in the all-label task gives 5.56%. The harmonic mean summarizes how well the model balances familiar and unfamiliar activities. No score calibration was fitted.

Two of 45 participant-fold combinations had no unseen windows, for participants 103 and 109 in the cycling fold. Keeping only true activities recorded for at least three people, with the original candidates unchanged, gives 64.10% restricted recall for skeletons and 59.75% for MPNet. Coverage remains a limitation. The next practical test is to adjust the scores of familiar and unfamiliar labels using training-only validation and then evaluate on fresh data.

### 3. Individual activities moved in opposite directions

![Change in recall by activity](activity_changes.png)

Skeletons improved 13 of 18 activities on average. Going upstairs gained 41.67 points, while standing lost 27.06 and sitting lost 23.60. These averages compare skeletons with real video across ten regroupings. They do not establish why a particular activity changed.

For the original MPNet published split, the model called 230 of 361 standing windows watching TV and 131 house cleaning. It called 90 of 105 driving windows ironing and 15 folding laundry. Of 313 cycling windows, it got 11 right, called 123 running and 179 Nordic walking. These counts locate errors and motivate the separate cycling test.

## What to include in the report and backup slides

**Cycling only.** Replace the HY-Motion cycling description with the Kimodo version, leaving the other 17 descriptions, training settings and test windows fixed. This is a single exploratory fold with 855 windows. The MPNet result above is a different model input and cannot serve as the baseline for this swap.

| Outcome | HY-Motion | Kimodo |
| --- | ---: | ---: |
| Correct cycling windows | 96/313 (30.67%) | 119/313 (38.02%) |
| Cycling called Nordic walking | 217 | 194 |
| Running called cycling | 6 | 13 |
| Nordic walking called cycling | 8 | 7 |
| Mean recall across the three activities | 73.58% | 74.85% |

The swap correctly recognized 23 more cycling windows but also drew more running windows into cycling. The overall three-activity gain was only 1.27 points.

**Which CCA settings mattered?** Changes below are percentage points relative to minimal CCA, averaged over the ten regroupings using equal activity weights. The three original sources were tested here.

| Fixed change | PE text | MPNet text | Real video |
| --- | ---: | ---: | ---: |
| Sensor penalty 0.01 | −0.61 | −0.67 | +1.30 |
| Description penalty 0.01 | +0.04 | −0.01 | 0.00 |
| Both penalties 0.01 | −0.29 | −0.65 | +1.33 |
| Keep 128 sensor components | −3.40 | −0.83 | −2.93 |
| Keep 5 description components | +9.28 | +2.58 | −3.15 |
| Weight by canonical correlation | −0.02 | +0.70 | +1.12 |

Reducing descriptions to five components helped both text sources and hurt real video. The ridge penalties had small, mixed effects. Keep the original conclusion that H3 remains unconfirmed. These exploratory settings cannot isolate the cause of the earlier tuned model's gain or change its corrected p-values.

## How to update the existing material

- Keep the original H1, H2 and H3 results and their statistical tests. Add a separate follow-up section explaining the new visual inputs, comparison rules and exploratory status. The HAR paper trained a different model on 5,148 windows. HDDA kept its original 5,146 windows and linear methods. These experiments used visual descriptions only. They do not test the paper's virtual accelerometers or fusion method.
- For a direct update to the original slide 8 chart, preserve equal fold weighting throughout that chart. PE text scores 50.47%, MPNet 55.46%, real video 52.90%, skeletons 60.41% and chance 28.33%. The original shuffled-description tests cover only the first three sources. If using the December table instead, label the equal activity weighting and use 27.78% chance. Do not mix the two conventions.
- Replace the old plan on slides 23–27 with the paired plot, the held-out participant plot and a short conclusion. Use the activity chart if time permits. Put cycling, fixed settings and matched clip details in backup. Keep the published grouping separate.
- State the limits explicitly. The ten regroupings and five clip samples reuse the same data. The December gains are descriptive. No new significance test, external validation or independent replication was performed. Prompt and feature sensitivity, the video alignment question and evaluation on another dataset remain open.

The charts are also available as [paired PDF](paired_recall.pdf), [participant PDF](held_out_people.pdf) and [activity PDF](activity_changes.pdf). Rebuild them with [plot_defense_results.py](../../scripts/plot_defense_results.py) after running the verification script.
