"""Rebuild the figures from a completed run."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import torch

ROUTES = ['base', 'detour']


def errors(folder, rows, seeds):
    fig, axes = plt.subplots(1, 2, figsize=(9, 4.6), sharey=True, layout='constrained')
    styles = [('FM', 'Euler', '#a33b00', 'o'), ('FM', 'midpoint', '#9761aa', '^'),
              ('oracle', 'Euler', '#354759', 's'), ('oracle', 'midpoint', '#657885', 'x'),
              ('MeanFlow', 'MeanFlow', '#007766', 'D')]
    for ax, route in zip(axes, ROUTES):
        for model, method, color, marker in styles:
            subset = [row for row in rows if row['route'] == route
                      and row['model'] == model and row['method'] == method]
            label = model if model == method else f'{model} · {method}'
            for i, seed in enumerate([None] if model == 'oracle' else seeds):
                points = [(r['calls'], r['rmse']) for r in subset if r['seed'] == seed]
                ax.plot(*zip(*points), color=color, marker=marker, ms=4, lw=1,
                        alpha=1 if model == 'oracle' else .55,
                        linestyle='--' if model == 'oracle' else '-',
                        label=label if i == 0 else None)
        ax.set(title=route.capitalize(), xlabel='Field or network evaluations', yscale='log')
        ax.set_xscale('log', base=2)
        ax.set_xticks([1, 2, 4, 8], labels=['1', '2', '4', '8'])
        ax.grid(axis='y', alpha=.25, which='both')
    axes[0].set_ylabel('Endpoint RMSE (coordinate units, log scale)')
    fig.legend(*axes[0].get_legend_handles_labels(), loc='outside lower center', ncol=3)
    fig.savefig(folder/'errors.png', dpi=160)
    plt.close(fig)


def particles(folder, seed, calls):
    truth = torch.load(folder/'truth.pt', weights_only=True)[:128]
    colors = plt.cm.viridis((truth[:, 1]+3)/6)
    fig, axes = plt.subplots(1, 2, figsize=(9, 4.8), sharey=True, layout='constrained')
    limits = [-4., 5.]
    for ax, route in zip(axes, ROUTES):
        run = torch.load(folder/f'{route}-MeanFlow-{seed}.pt', weights_only=True)
        for count in (1, 2):
            points = run['paths'][f'MeanFlow-{count}'][:, :len(truth)]
            limits.extend([points.min().item()-.2, points.max().item()+.2])
        path = run['paths'][f'MeanFlow-{calls}'][:, :len(truth)]
        ax.plot(path[:, :, 0], path[:, :, 1], lw=.6, color='#416375', alpha=.25)
        ax.scatter(*truth.T, facecolors='none', edgecolors='#444', s=24, lw=.6)
        ax.scatter(*path[-1].T, c=colors, s=9)
        ax.set(title=route.capitalize(), xlabel='x', aspect='equal')
    axes[0].set_ylabel('y')
    for ax in axes:
        ax.set(xlim=(min(limits), max(limits)), ylim=(min(limits), max(limits)))
    fig.savefig(folder/f'jump{calls}.png', dpi=150)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('folder', type=Path)
    folder = parser.parse_args().folder
    if not (folder/'complete').exists():
        parser.error('Incomplete run')
    config = json.loads((folder/'config.json').read_text())
    rows = json.loads((folder/'metrics.json').read_text())
    seeds = config['seeds']
    errors(folder, rows, seeds)
    for calls in (1, 2):
        particles(folder, seeds[0], calls)
    (folder/'index.html').write_text(f"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>MeanFlow and the scenic route</title>
<style>
body {{max-width: 54rem; margin: 2rem auto; padding: 0 1rem; font: 1rem/1.5 system-ui}}
img {{width: 100%}}
#one:checked ~ .two, #two:checked ~ .one {{display:none}}
</style>
<h1>Does a detour change where MeanFlow lands?</h1>
<input type="radio" id="one" name="steps" checked><label for="one">One jump</label>
<input type="radio" id="two" name="steps"><label for="two">Two jumps</label>
<img class="one" src="jump1.png" alt="Direct MeanFlow predictions for both routes">
<img class="two" src="jump2.png" alt="MeanFlow predictions via the midpoint for both routes">
<p>Dots show predicted endpoints, rings show numerical references. Color tracks the
reference y coordinate. Lines connect sampled states for the first
{min(config['samples'],128)} points from training seed {seeds[0]}.</p>
<img src="errors.png" alt="Endpoint error against evaluation count for both routes">
<p>Lower is better. Each solid line shows one of {len(seeds)} training seeds after
{config['steps']} updates, evaluated on the same {config['samples']} noise samples.
Dashed lines use the analytic velocity. Error measures agreement with this specific
transport map. <a href="metrics.json">Raw metrics</a></p></html>""")


if __name__ == '__main__':
    main()
