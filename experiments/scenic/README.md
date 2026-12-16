# Does a detour change where MeanFlow lands?

Run from this directory in the existing research environment (Python 3.12,
PyTorch 2.15.0 for training and forward derivatives, Matplotlib 3.11.2 for plots).

```sh
conda activate research
python test_scenic.py
python scenic.py runs/repeat --steps 3000 --eval-seed 80001
python plot.py runs/repeat
python scenic.py runs/longer --steps 10000 --eval-seed 80001
python followup.py runs/repeat runs/longer
```

Open runs/repeat/index.html. The last two commands reproduce the longer run
and write the paired plots and per-seed data to public/images/scenic.
Use a fresh directory for each run. A missing
complete marker means the run ended early. Each run keeps its Python sources,
configuration, Git revision, reference checks, metrics, weights, training errors
and sampled states. Plotting reads the saved run. The default 10,000-update
configuration uses separate evaluation noise. Use the pilot for development.

## Design

The source is standard Gaussian noise. The data are six isotropic Gaussian
islands. With data at t=0 and noise at t=1, shift the linear interpolant
horizontally by A sin²(πt), with A equal to 0 or 1.5. Add its derivative to
the conditional velocity. Translating every trajectory back recovers the
base field, so the exact endpoint for each noise draw is identical.

For each training seed, all conditions share initialization, fresh synthetic
pairs, time draws, batch size, Adam settings and update count. Score the final
checkpoint without selection. The FM baseline sees (x,t,t). MeanFlow sees
(x,r,t), with r=t on 75% of examples in expectation. Both use the larger
of two logit-normal draws as t. MeanFlow uses detached adaptive weighting
and a stopped total derivative. This is a small CPU adaptation of
[MeanFlow](https://arxiv.org/abs/2505.13447). Training costs differ.
Compare routes within each objective. Elapsed training seconds repeat
across evaluation budgets for the same model.

## Reading the output

Endpoint RMSE is the square root of mean squared Euclidean distance to
the paired float64 RK4 reference. Check convergence and route agreement
in reference.json. Oracle curves apply the same coarse solvers to the
analytic field. Composition RMSE compares one jump with two half jumps.
Rare mass is the fraction within three standard deviations of the last
island center. Compare it against the same region in the reference.

A rise in one-call error indicates sensitivity to the training route even
when the true full jump is fixed. A rise confined to two calls suggests
testing intermediate predictions. The shift changes input locations and
velocity scales together, so this experiment cannot isolate curvature.

## Trajectory ablation

Run the paired MeanFlow comparison from this directory. Each training run saves
two checkpoints. Use a new folder for each invocation.

```sh
python ablate.py runs/check --smoke
python ablate.py runs/routes
python plot_routes.py runs/routes
```

The full run uses five seeds, 4,096 shared evaluation points (seed 80001),
and 3,000 and 10,000 updates. Compare four-jump RMSE minus one-jump RMSE
within a seed. A change from negative to positive means one jump overtook
four. This comparison reuses the exploratory evaluation sample.

The original route has zero shift. Right, left, up and down apply the same
1.5 sin²(πt) displacement along different unit vectors. The alternating
route moves right and then left as t decreases from 1 to 0. Each excursion
has half the amplitude and lasts half as long. All five added shifts travel
three units and have the same peak and RMS speed. Individual particle paths
can differ in length and speed. The alternating shift also changes peak
displacement and acceleration, so it cannot isolate reversal frequency.
