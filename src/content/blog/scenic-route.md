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

The model on the right almost entirely misses the two leftmost clusters. A subtler mistake would be to fill all six clusters but send individual points to the wrong ones. The plot below tracks 4,096 starting points and measures how far each prediction lands from its own reference endpoint.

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

All five networks trained on the detour got better at making one jump and worse at making four. At 3,000 updates, four jumps gave the lowest average error. At 10,000, one jump did.

<details class="scenic">
<summary>Experiment details</summary>
<p>The original training paths linearly interpolate between independent draws of Gaussian noise and samples from a mixture of six Gaussians. The detour adds 1.5 sin²(πt) to the horizontal position and the derivative of that shift to the horizontal velocity.</p>
<p>Each of five seeds produced a pair of networks with identical initial weights, noise, data and sampled times. Each network had three hidden layers of 64 units and trained with Adam at a learning rate of 0.001 in batches of 256.</p>
<p>A fourth-order Runge–Kutta solver followed the known velocity field for 128 steps. The two routes’ reference endpoints agreed to within 0.000001 in root mean squared distance. Each plotted mean averages the endpoint RMSE of five runs.</p>
</details>

## Where might the four jumps go wrong?

Suppose the first jump leaves you a block from the café, on a street you barely know. You might know the route from the café to the lab perfectly and still get lost.

Something similar could be happening here. Each jump starts wherever the previous one landed. A small miss could send the network into a region it rarely saw during training. One way to check would be to start each jump at its correct position. If the longer-trained model still misses the next waypoint by more, then at least part of the trouble lies in the short jumps themselves.

All five pairs of networks saw the **same rightward detour**. It changed both position and speed, so the experiment can’t isolate the effect of curvature. The simplest route to try next is a mirror image. Swing the cloud just as far to the left, on the same schedule, and leave the six clusters where they are. Would one jump still overtake four?

[Code](https://github.com/aleccarruthers/aleccarruthers.github.io/tree/main/experiments/scenic) · [Original results](/images/scenic/metrics.json) · [Both training budgets](/images/scenic/followup.json)
