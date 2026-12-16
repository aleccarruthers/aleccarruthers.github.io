---
title: Can a one-step generator take the scenic route?
description: If a generator can go from noise to data in one jump, why should it matter which way it went during training?
draft: false
publishedAt: 2026-12-15
---

Leave home at eight and reach the lab at nine. Whether you went straight there or took a detour for coffee, your average velocity over the hour is the same. Ask where you were at half past eight, though, and the coffee stop matters.

A [flow matching model](https://arxiv.org/abs/2210.02747) predicts the velocity at a particular instant. To generate a sample, you repeatedly ask the model which way to move. [MeanFlow](https://arxiv.org/abs/2505.13447) learns the average velocity over an interval, so you can ask for the entire trip in one go.

During training, the same network also learns to predict shorter stretches of the trip. Can the extra work of learning those stretches make the full trip harder to predict?

## Same start, same finish

The task is to turn a cloud of Gaussian noise into six clusters. In the panel on the right, the entire cloud swings sideways and back. The detour changes where each point is halfway through the trip. Every point still has exactly the same destination as its counterpart on the left.

<figure class="scenic">
<fieldset>
<legend>Switch from Paths to 1 to see where each model lands in one jump.</legend>
<label><input type="radio" name="jumps" value="0" checked>Paths</label>
<label><input type="radio" name="jumps" value="1">1</label>
<label><input type="radio" name="jumps" value="2">2</label>
<label><input type="radio" name="jumps" value="4">4</label>
<label><input type="radio" name="jumps" value="8">8</label>
<img width="1120" height="560" src="/images/scenic/steps-0.png" alt="Black starting points take two routes to identical endpoints in six target circles. The detour bends to the right.">
<img width="1120" height="560" src="/images/scenic/steps-1.png" alt="One jump forms several clusters on the original route. The detour misses both left islands.">
<img width="1120" height="560" src="/images/scenic/steps-2.png" alt="Two jumps bring more detour predictions back toward the left islands.">
<img width="1120" height="560" src="/images/scenic/steps-4.png" alt="Four jumps bring the detour cloud closer to the six targets.">
<img width="1120" height="560" src="/images/scenic/steps-8.png" alt="At eight jumps the detour predictions still spread between islands.">
</fieldset>
<figcaption>Each view shows 256 endpoints. The reference view traces 48 paths. Predictions come from seed 0 after 3,000 updates.</figcaption>
</figure>

## What did the detour cost?

With one jump, the model on the right almost entirely misses the two leftmost clusters. A subtler mistake would be to fill all six clusters but send individual points to the wrong ones. For each of 4,096 starting points, the error is the distance from the prediction to its own reference endpoint. The plot shows the root mean square of those distances (RMSE).

<figure class="scenic">
<img width="1120" height="602" src="/images/scenic/errors.png" alt="Mean endpoint error for original versus detour at one jump is 0.65 versus 1.89. At two jumps it is 0.63 versus 1.14, at four 0.62 versus 0.99, and at eight 0.61 versus 1.06.">
<figcaption>Each ring is one training run. Bars show the mean across five paired seeds. Lower means closer to the intended endpoint.</figcaption>
</figure>

After 3,000 training updates, the detour raised the one-jump error from 0.65 to 1.89. Giving the model four jumps brought it down to 0.99. Eight jumps nudged it back up to 1.06.

## Did the cloud just drift to the right?

A model that failed to undo the sideways shift could miss a cluster by quite a distance and still get the height exactly right. Splitting the error by axis gives a quick check.

<figure class="scenic">
<img width="1120" height="560" src="/images/scenic/directions.png" alt="With one jump the detour increases horizontal error from 0.46 to 1.57 and vertical error from 0.47 to 1.03.">
<figcaption>Green follows the original route and orange follows the detour. Thin lines connect results from the same training seed. Thick lines show the five-seed means.</figcaption>
</figure>

The detour more than doubled the vertical error in one jump. Even a perfect horizontal correction would leave the model well off course.

## Would more training help?

Perhaps 3,000 updates were enough to learn the original route but too few to learn the detour. The longer runs replayed the same first 3,000 updates, then continued to 10,000.

<figure class="scenic">
<img width="1120" height="560" src="/images/scenic/training.png" alt="From 3,000 to 10,000 updates, detour error falls from 1.89 to 1.18 for one jump and rises from 0.99 to 1.38 for four. Original route errors stay near 0.6.">
<figcaption>Training updates run along the horizontal axis. Each thin line follows one seed. The orange lines move in opposite directions for one and four jumps.</figcaption>
</figure>

All five networks trained on the rightward detour got better at making one jump and worse at making four. At 3,000 updates, four jumps gave the lowest average error. At 10,000, one jump did.

## What happens if the cloud goes left?

The simplest way to test whether the size and timing of the detour explain the reversal is to mirror it. Move the cloud just as far to the left, at exactly the same speed, and leave the six clusters where they are.

At 3,000 updates the two routes looked much alike. Four jumps beat one by 0.89 units on the right and 0.86 on the left. By 10,000 updates, **one jump had overtaken four in all five runs on the right and none on the left.**

Left and right gave opposite answers. What about up and down? The plot below subtracts the one-jump error from the four-jump error, so you can see when the two trade places.

<figure class="scenic">
<a href="/images/scenic/routes.png"><img width="1440" height="992" src="/images/scenic/routes.png" alt="Four-jump error minus one-jump error at 3,000 and 10,000 updates. Only the rightward shift crosses zero on average. The left, up and down shifts narrow the gap. The alternating shift widens it. Open the full-size plot."></a>
<figcaption>Follow each gray line from 3,000 to 10,000 updates. A crossing from below the dashed line to above it means one jump overtook four for that seed. Green shows the mean across five seeds.</figcaption>
</figure>

On both vertical routes, every network improved at one jump and lost accuracy at four. Yet four jumps had enough of a head start to stay ahead in seven of the ten runs. One jump overtook four twice going up and once going down.

## Two short detours

Would a smaller excursion be easier to learn? The last route splits the detour in two. The cloud swings half as far to the right, rejoins the original path halfway through, then swings left and back. The added motion still covers three units and reaches the same top speed, though its peak acceleration doubles.

The small gap in the last panel is deceptive. Both predictions missed by a wide margin. After 10,000 updates, the one-jump error was 2.52, more than twice the 1.18 on the rightward route. Even with four jumps the error was 2.16.

<details class="scenic">
<summary>Experiment details</summary>
<p>The baseline linearly interpolates between independent draws of Gaussian noise and samples from a mixture of six Gaussians. The four single detours add 1.5 sin²(πt) along the chosen direction and add the derivative of that shift to the training velocity. The alternating route fits two opposite swings into the same interval, each with half the amplitude and duration. That also changes acceleration, so this comparison can’t isolate the effect of changing direction.</p>
<p>Six routes and five seeds gave 30 MeanFlow networks. Within each seed, all six started with identical weights and saw the same noise, data and sampled times. Each had three hidden layers of 64 units and trained with Adam at a learning rate of 0.001 in batches of 256. The comparison uses checkpoints at 3,000 and 10,000 updates and the same 4,096 evaluation points throughout.</p>
<p>A fourth-order Runge–Kutta solver followed the known velocity field for 128 steps. Each route’s reference endpoints agreed with the baseline to within 0.000003 in root mean squared distance. The six-route experiment reproduced all 80 earlier MeanFlow error measurements for the original and rightward routes.</p>
</details>

## Where do the short jumps go wrong?

Suppose the first jump leaves you a block from the café, on a street you barely know. You might know the route from the café to the lab perfectly and still get lost.

Each jump starts wherever the previous one landed. A small miss could send the network into a region it rarely saw during training. One way to check would be to start each jump at its correct position. If the longer-trained model still misses the next waypoint by more, then some of the trouble lies in the short jumps themselves.

That still leaves the puzzle of left and right. Look back at the first plot. The clusters have different weights. The one in the upper right gets just 4% of the samples on average. Its counterpart in the upper left gets 22%. Flipping the detour leaves that asymmetry in place. The next experiment could flip the clusters instead. Would the advantage of one jump follow them across the page?

[Code](https://github.com/aleccarruthers/aleccarruthers.github.io/tree/main/experiments/scenic) · [Six-route results](https://github.com/aleccarruthers/aleccarruthers.github.io/blob/main/experiments/scenic/trajectory-results/metrics.json) · [Original results](/images/scenic/metrics.json) · [Errors by axis](/images/scenic/followup.json)
