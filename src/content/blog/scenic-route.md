---
title: Can a one-step generator take the scenic route?
description: I gave two MeanFlow models the same noise and the same destinations. One learned a route that swings sideways and back.
draft: false
publishedAt: 2026-12-15
---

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
<figcaption>Follow the two islands on the left. Each view uses the same 256 starting points. The paths trace 48 of them. Predictions use training seed 0.</figcaption>
</figure>

## What did the detour cost?

<figure class="scenic">
<img width="1120" height="602" src="/images/scenic/errors.png" alt="Mean endpoint error for original versus detour at one jump is 0.65 versus 1.89. At two jumps it is 0.63 versus 1.14, at four 0.62 versus 0.99, and at eight 0.61 versus 1.06.">
<figcaption>Each ring is one training run. Bars show the mean across five paired seeds. Lower means closer to the intended endpoint.</figcaption>
</figure>

**One jump gave 2.9× the error on the detour.** Four jumps closed most of the gap. Eight didn’t help further.

<details class="scenic">
<summary>How I measured it</summary>
<p>MeanFlow learns the average velocity over a time interval. I shifted every training path sideways by 1.5 sin²(πt) and added the shift’s derivative to its velocity. The shift vanishes at both ends.</p>
<p>After 3,000 updates, I measured root mean squared distance to the numerical reference for 4,096 shared noise samples. This toy experiment changes position and speed together, so it can’t isolate curvature.</p>
</details>

[MeanFlow paper](https://arxiv.org/abs/2505.13447) · [Code](https://github.com/aleccarruthers/aleccarruthers.github.io/tree/main/experiments/scenic) · [Raw results](/images/scenic/metrics.json)
