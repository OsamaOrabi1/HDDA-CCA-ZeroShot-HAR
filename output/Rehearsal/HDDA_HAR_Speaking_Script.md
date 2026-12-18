# Zero-shot activity recognition

Yazan presents slides 1–5. Osama presents slides 6–10. Target time 8 min 53 sec. Allow another 4–5 minutes for questions.

## Slide 1 — Zero-shot activity recognition

**Yazan**  ·  0:00 to 0:28  ·  28 seconds

Good afternoon. I’m Yazan, and this is Osama. Imagine that your fitness tracker has learned to recognize walking and running, but it has never seen anyone cycling. Could it still recognize cycling if we gave it a description of the movement? That is the question behind our project.

## Slide 2 — Can descriptions replace missing examples?

**Yazan**  ·  0:28 to 1:23  ·  55 seconds

Usually, if we want to add cycling to an activity tracker, we ask people to wear sensors, ride a bike and label the recordings. That takes time. In zero-shot learning, we keep the cycling recordings out of training. We still give the model a description of cycling, just as we give it descriptions of familiar activities. Earlier work used text and video for this. Our question was how much a simple linear model could learn from those descriptions. There is also a trap. A high training correlation can appear even when we give each activity the wrong description.

## Slide 3 — Many features, only 18 activity descriptions

**Yazan**  ·  1:23 to 2:18  ·  55 seconds

We used the public PAMAP2 dataset. Nine people performed different combinations of eighteen activities. We cut their recordings into just over five thousand windows, each about five seconds long. We summarized each window with 378 numbers, including averages, energy and correlations between sensor axes. On the other side, each activity has one description for each source. We used two text encoders, MPNet and Perception Encoder, and also real video. A description can have over a thousand coordinates. But with only eighteen different descriptions, we have at most seventeen independent directions after centering. That is the high-dimensional problem we had to solve.

## Slide 4 — How we match movement to a description

**Yazan**  ·  2:18 to 3:18  ·  60 seconds

First, we put the sensor features on a common scale. Then we use principal component analysis, or PCA, to keep the main directions of variation. The chart shows why this can help. With 128 components we keep about 96 percent of the sensor variance. We also reduce the description space. Then canonical correlation analysis, or CCA, finds combinations of the two sets of features that vary together. We add a small penalty to keep nearly redundant directions from dominating. At test time, we project a new recording and each candidate description into the same space. We choose the closest direction using cosine similarity.

## Slide 5 — Three tests separate alignment from prediction

**Yazan**  ·  3:18 to 4:20  ·  62 seconds

We held out three or four complete activities at a time. We measured recall for each activity, meaning the share of its windows we got right. Then we averaged within each fold and gave every fold equal weight. Random guessing gives about 28 percent because some folds have three choices and others have four. Our first test asked whether the right descriptions line up with the sensor data at low rank. The second asked whether they help predict unseen activities compared with shuffling the descriptions. The third asked whether tuning helps compared with basic CCA. We also tested ridge regression as a simpler alternative. Osama will show what we found.

## Slide 6 — Correct descriptions beat shuffled ones

**Osama**  ·  4:20 to 5:17  ·  57 seconds

The dark bars show the correct descriptions. The lighter bars show what happened after we shuffled the descriptions and trained again. We repeated that a thousand times. All three sources beat the shuffled results after correction. MPNet text performed best on average, with about 55 percent recall. We also found low-rank alignment for both text sources. Video helped prediction even though we found no clear alignment at the ranks we tested. Ridge regression stayed competitive. Tuned CCA scored a little higher than basic CCA on average, but the difference was too uncertain after correcting for multiple comparisons. So we have good evidence that the descriptions help, and weaker evidence for tuning.

## Slide 7 — Skeletons beat real video in 8 of 10 groupings

**Osama**  ·  5:17 to 6:12  ·  55 seconds

We then asked whether showing just the body movement would help. We compared real videos with videos of moving skeletons. We used the same activity splits, but this time we gave every activity equal weight. That is why the real video score is slightly different from the last slide. Recall rose from about 52 percent to almost 60 percent. One concern was that we had more skeleton clips. So we repeated the test five times, matching the number of clips for each activity. The average stayed near 59 percent. Clip count alone seems unlikely to explain the gain.

## Slide 8 — A better cycling match also caused new errors

**Osama**  ·  6:12 to 7:07  ·  55 seconds

The average hides some large differences. Skeletons helped on stairs but hurt standing and sitting. To understand one failure, we looked closely at cycling. We kept the model fixed and changed only the clips describing cycling. The chart shows how many times the model chose cycling. In the first pair, that was the right answer. Correct predictions rose from 96 to 119, so we recovered 23 more windows. In the second pair, the person was actually running. Those errors rose from six to thirteen. Making one description a better match for cycling also made it more attractive for some running examples.

## Slide 9 — Unseen recall fell to 15.61% with all 18 labels

**Osama**  ·  7:07 to 8:03  ·  56 seconds

Our hardest test changed what the model was allowed to answer. We left one person out of training at a time. First, the model could choose only among the three or four new activities. With skeletons, it recognized about 66 percent on average. Then we gave the same model the same recordings, but allowed all eighteen labels. Recall for the new activities fell to about 16 percent. Every source showed a drop. In the skeleton test, the model chose a familiar activity for 78 percent of the unseen windows. This matters because a real tracker usually has to consider familiar activities too.

## Slide 10 — When can descriptions help?

**Osama**  ·  8:03 to 8:53  ·  50 seconds

To answer our opening question, descriptions can help a tracker recognize a new activity when the choices are limited. Our strongest warning is that this result depends on which labels can compete. We also tested only one dataset with nine people, so we need to check whether the finding holds elsewhere. Our next step would be to adjust how the model scores familiar activities, using only training data to set that adjustment. Then we would test the fixed rule on a second dataset. Thank you. We’re happy to take questions.
