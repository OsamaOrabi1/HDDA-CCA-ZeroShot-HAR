# Zero-shot activity recognition

HDDA final presentation, 18 December 2026
Yazan Alnakri, Osama Orabi and Hamza Aldaghstany

**Present slides 1–23.** Allow about 10–12 minutes with pauses for the plots. Stop after slide 23. Use slides 24–31 for questions.

## Slide 1 — Zero-shot activity recognition

Can a wearable recognize an activity it has never seen in training? We tried to do this using words, real videos and videos of moving skeletons. We found that descriptions help, but the answer depends a lot on which activities the model can choose from.

## Slide 2 — Can descriptions help recognize a new activity?

Imagine we want a watch to recognize rope jumping. Collecting labeled sensor data for each new activity takes time. In this example, we train on 14 activities and hold out four, including rope jumping. The model gets a description of each possible answer and chooses the closest one.

## Slide 3 — PAMAP2 wearable signals and activity descriptions

We used PAMAP2. Nine people wore sensors on the hand, chest and ankle. We cut their recordings into just over five thousand short windows. Each window lasts about five seconds. We describe it with 378 numbers and use two existing models. MPNet encodes text. Perception Encoder, or PE, encodes text and video.

## Slide 4 — How the model learns from familiar activities

PCA keeps the main patterns in the data. CCA, or canonical correlation analysis, learns which sensor patterns go together with which description patterns. We also tried ridge regression, which predicts the description directly. At test time we choose the description that points in the closest direction.

## Slide 5 — Three questions guide the experiment

We asked three questions. First, do the right descriptions match the sensor patterns better than shuffled descriptions? Second, does that match help us recognize an activity we left out? Third, can we do better by tuning the model settings? We expected the answer to be yes for all three.

## Slide 6 — We test five folds in each activity grouping

A fold is one round of training and testing. We used the five published folds and made ten more groupings of five folds each. With three choices, guessing gives one in three. With four, it gives one in four. Averaging the folds gives 28.33 percent. That number comes from the number of choices.

## Slide 7 — Text descriptions align with sensor patterns

Rank here means how many main patterns we keep in the descriptions. At rank three, we keep three. The bars show scores after shuffling the descriptions. The real MPNet score is far to the right. After correcting for nine tests, MPNet passed at all three ranks, PE text at two, and video at none.

## Slide 8 — All three sources beat random guessing

Now we ask whether the model can pick the right activity. We measure how often it gets each activity right and average those scores within each fold. MPNet text scored about 55 percent, video 53, and PE text 50. All three beat the 28 percent we would expect from guessing.

## Slide 9 — Correct descriptions beat shuffled descriptions

Here we actually shuffled the descriptions. Walking might get the description of sitting. We did this a thousand times for each source and tuned the model again each time. The bars show these shuffled scores. The solid line shows the correct pairing. All three passed this test, even after correction.

## Slide 10 — The benefit of tuning remains uncertain

We compared tuned CCA with a basic version on the same ten groupings. The two-sided Wilcoxon signed-rank test checks whether the differences tend to favor one version. MPNet gained about 3.7 points, but the Holm correction for three tests raised its p-value to 0.082. That is above 0.05, so the improvement is still uncertain.

## Slide 11 — Simple linear methods stay competitive

The three bars for each source show tuned CCA, basic CCA and ridge regression. With MPNet, ridge reached about 53 percent and tuned CCA reached 55 percent. That small gap is why we kept the simpler methods in the comparison.

## Slide 12 — One activity grouping can reverse the ranking

Look at the video results. On the published grouping, basic CCA scored 58 percent and tuned CCA scored 45. Across the ten other groupings, tuned CCA came out slightly ahead. Changing which activities compete with each other can change which method wins.

## Slide 13 — Each person performed a different mix of activities

We also left one person out at a time. MPNet averaged about 58 percent when each person had one vote. But some people did many more activities than others. That makes a direct comparison between two people difficult.

## Slide 14 — MPNet missed every standing and driving example

On the published folds, MPNet recognized almost every running and Nordic walking window. It missed every standing and driving window. It also got only 11 of 313 cycling windows right. That made us wonder whether a different description could help.

## Slide 15 — How do moving skeletons compare with real video?

We then tried 594 clips of moving skeletons, including 176 generated motions and 418 from HumanML3D. We used them only as visual descriptions. We kept the same wearable data. From here on, every activity gets equal weight. That changes the chance score to 27.78 percent and the real video score to 52.16 percent.

## Slide 16 — Skeletons beat video in 8 of 10 groupings

Each pair of bars shows the same activities grouped in the same way. Skeletons won eight times and lost twice. The average gain was 7.55 percentage points. On the published grouping alone, it was nearly 23 points. The groupings reuse the same data, so we treat this as an exploratory result.

## Slide 17 — The gain persisted with equal numbers of clips

We had more skeleton clips than real clips. To check whether that explained the gain, we matched the number of clips for each activity and repeated the draw five times. Every draw still beat real video. Clip count alone seems unlikely to explain the gap, although the movements and the way we chose them also differed.

## Slide 18 — Skeletons helped 13 activities and hurt five

Each bar shows how much recall changed when we switched from real video to skeletons. Going upstairs gained almost 42 points. Standing lost 27 and sitting lost about 24. A better average can still hide a large loss for one activity.

## Slide 19 — A new cycling description recovered 23 more windows

We returned to cycling. This time we started from the skeleton model, which got 96 windows right. We changed only the ten clips used to describe cycling. The new clips raised that count to 119, but seven more running windows were called cycling. We only tested this swap on one fold.

## Slide 20 — Keeping five components helped text but hurt video

Earlier we changed several settings together. Here we start again from the basic model for every row. Look at the highlighted row. Keeping five main patterns helped both kinds of text but hurt real video. Stronger penalties had smaller, mixed effects. We still cannot say that stronger regularization always helps.

## Slide 21 — Familiar labels made new activities harder to identify

We used the published grouping and left one person out at a time. We tested the same windows twice. Look at the last two bars. With only new activities to choose from, skeletons reached 66 percent recall. With all 18 choices, recall on those same new activities fell to about 16 percent.

## Slide 22 — The model chose a familiar label 78% of the time

Why did recall fall so much? For nearly four out of five windows from new activities, the model picked a familiar activity. Familiar activities scored about 70 percent, but new ones scored only 16. The harmonic mean gives a low score if either group does poorly. Here it was about 26 percent.

## Slide 23 — Descriptions help when the choices are limited

Descriptions helped us recognize activities we left out of training. Moving skeletons were especially useful when the choices were limited. The main challenge is telling new activities apart from familiar ones. Next, we would adjust their scores using training data alone and test that rule on a second dataset. Thank you. We are happy to take questions.

---

# Backup slides for questions

## Slide 24 — A supervised model answers a different question

We also trained a supervised model called LDA. It could learn from labeled examples of the activities available for the other people. Averaging over people gave 79 percent. Pooling the results by activity gave 68 percent. This is a different task, so we use it only for context.

## Slide 25 — How we checked the original results

We checked the code, recalculated scores, and repeated 30 selected fits from the original study. For the follow-up, we checked the downloaded files and rebuilt the scores from saved predictions. These checks help catch errors in the results. They cannot tell us how well the method will work on another dataset.

## Slide 26 — All nine tests of sensor and description alignment

Each row is one description source and one rank. We used the Holm correction across all nine tests to reduce the risk of a false alarm. The adjusted p-value had to be below 0.05. Five rows passed. Video still helped prediction, because predicting a new activity is a separate test.

## Slide 27 — PCA and the full-rank CCA check

On the left, 128 components keep about 96 percent of the variation in the sensor data. On the right, the lines overlap. When we keep every available direction and use no penalty, simple activity labels give the same correlations as detailed descriptions. That is why we tested smaller ranks.

## Slide 28 — Recall for each activity on the published folds

Darker cells mean better recall. Look at computer work. Video recognized about 94 percent of those windows, while MPNet recognized about 14 percent. We see the opposite pattern for Nordic walking. The best source depends on the activity.

## Slide 29 — Activity coverage across all nine people

Each column is a person. Only one person recorded watching TV and driving. We checked what happened if we averaged only the 15 activities recorded by at least three people. Skeletons still led MPNet, about 64 percent to 60 percent. We kept the same possible answers.

## Slide 30 — How we applied HDDA to activity recognition

We had 378 sensor features and up to 1,024 numbers per description, but only 18 different activities. So we checked how many independent patterns we could learn. PCA helped us reduce the data. CCA helped us find patterns that sensor readings and activity descriptions shared. We used regularization to keep the calculations stable and SVD to find the matching directions. We also compared CCA with ridge regression and used LDA to see what happens when training labels are available.

## Slide 31 — Results for all methods on held-out people

Each row is one method with one description source. Restricted means the model chose only from unseen labels. The last three columns use all 18 labels. Skeletons with tuned CCA had the highest harmonic mean. For MPNet, 58.40 percent gives each activity one vote. The earlier 58.02 percent gave each person one vote.
