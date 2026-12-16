---
title: Can a one-step generator take the scenic route?
description: If a generator can go from noise to data in one jump, why should it matter which way it went during training?
draft: false
publishedAt: 2026-12-15
---

If you leave home at eight and reach the lab at nine, your average velocity is the same whether you went straight there or stopped for coffee. All you need to calculate it is the displacement and the hour it took.

A [flow matching model](https://arxiv.org/abs/2210.02747) predicts the velocity at a particular instant. To generate a sample, you repeatedly ask the model which way to move. [MeanFlow](https://arxiv.org/abs/2505.13447) learns the average velocity over an interval, so you can ask for the entire trip in one go.

So why would MeanFlow care about the coffee stop? During training, the same network learns to predict shorter intervals too. At 8:30 you might still be at the café.

## Same start, same finish

I trained pairs of small networks to turn Gaussian noise into six clusters. For one network in each pair, I slid the whole cloud to the right and back during training. In the reference solution, each starting point lands in exactly the same place on both routes.

<figure class="scenic">
<fieldset>
<legend>Switch from the reference paths to the model’s jumps.</legend>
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
<figcaption>Switch to one jump and watch the two clusters on the left. Each view shows 256 endpoints, with 48 paths drawn in the reference view. Predictions come from seed 0 after 3,000 updates.</figcaption>
</figure>

## What did the detour cost?

The model on the right misses both left-hand clusters almost entirely. Even a point that lands in a cluster could have ended up in the wrong one. For each of 4,096 starting points, I measured the distance between the model’s prediction and the endpoint of its reference path.

<figure class="scenic">
<img width="1120" height="602" src="/images/scenic/errors.png" alt="Mean endpoint error for original versus detour at one jump is 0.65 versus 1.89. At two jumps it is 0.63 versus 1.14, at four 0.62 versus 0.99, and at eight 0.61 versus 1.06.">
<figcaption>Each ring is one training run. Bars show the mean across five paired seeds. Lower means closer to the intended endpoint.</figcaption>
</figure>

After 3,000 training updates, the detour raised the one-jump error from 0.65 to 1.89. Giving the model four jumps brought it down to 0.99. Eight jumps nudged it back up to 1.06.

## Did the cloud just drift to the right?

If the network had simply forgotten to undo the shift, the vertical coordinates should have been just as accurate. I split the error into its horizontal and vertical components to check.

<figure class="scenic">
<img width="1120" height="560" src="/images/scenic/directions.png" alt="With one jump the detour increases horizontal error from 0.46 to 1.57 and vertical error from 0.47 to 1.03.">
<figcaption>Green follows the original route and orange follows the detour. Thin lines connect results from the same training seed. Thick lines show the five-seed means.</figcaption>
</figure>

With one jump, the vertical error more than doubled. Sliding the predictions back to the left would still leave that entire error untouched.

## Would more training help?

I repeated the experiment with 10,000 updates, keeping the initial weights, sequence of training examples and evaluation points matched for each seed.

<figure class="scenic">
<img width="1120" height="560" src="/images/scenic/training.png" alt="From 3,000 to 10,000 updates, detour error falls from 1.89 to 1.18 for one jump and rises from 0.99 to 1.38 for four. Original route errors stay near 0.6.">
<figcaption>Training updates run along the horizontal axis. Each thin line follows one seed. The orange lines move in opposite directions for one and four jumps.</figcaption>
</figure>

All five detour models got better at the full trip and worse at making it in four jumps. At 3,000 updates I’d have used four jumps. At 10,000, one jump gave the lowest average error of all four settings.

Where do those four jumps go wrong? A small mistake on the first could put the model somewhere unfamiliar on the second. To test that, I’d start each jump at the correct point along the reference path and measure how far it misses the next one.

<details class="scenic">
<summary>Experiment details</summary>
<p>I paired Gaussian noise with independent samples from a mixture of six Gaussians. I interpolated linearly between each pair and added 1.5 sin²(πt) to the horizontal coordinate for the detour. I added the derivative of that shift to the training velocity. The shift changes both positions and speeds, so this experiment can’t isolate the effect of curvature.</p>
<p>Each network had three hidden layers of 64 units. I used Adam with a learning rate of 0.001 and batches of 256. Within each pair, both networks started with identical weights and saw the same noise, data and times.</p>
<p>I integrated the known velocity field with 128 fourth-order Runge–Kutta steps. The two reference endpoints agreed to within 0.000001 in root mean squared distance. I computed endpoint RMSE separately for each seed before averaging.</p>
</details>

[Code](https://github.com/aleccarruthers/aleccarruthers.github.io/tree/main/experiments/scenic) · [Original results](/images/scenic/metrics.json) · [Both training budgets](/images/scenic/followup.json)
