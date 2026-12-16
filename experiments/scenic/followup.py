"""Compare paired MeanFlow runs at two training budgets."""
import json
from pathlib import Path
import sys

import torch
from blog import COLORS, OUT, PAPER, ROUTES, plt, save
from scenic import BUDGETS, rmse


def read_run(folder):
    if not (folder / "complete").exists():
        raise ValueError(f"Incomplete run in {folder}")
    config = json.loads((folder / "config.json").read_text())
    truth = torch.load(folder / "truth.pt", weights_only=True)
    metrics = json.loads((folder / "metrics.json").read_text())
    rows = []
    for route in ROUTES:
        for seed in config["seeds"]:
            run = torch.load(folder / f"{route}-MeanFlow-{seed}.pt", weights_only=True)
            for calls in BUDGETS:
                end = run["paths"][f"MeanFlow-{calls}"][-1]
                recorded = [r["rmse"] for r in metrics if r["model"] == "MeanFlow"
                            and (r["route"], r["seed"], r["calls"]) == (route, seed, calls)]
                if recorded != [rmse(end, truth)]:
                    raise ValueError(f"Metric mismatch for {route}, seed {seed}, {calls} calls")
                x, y = (end-truth).square().mean(0).sqrt().tolist()
                rows.append(dict(route=route, seed=seed, calls=calls, updates=config["steps"],
                                 rmse=recorded[0], horizontal=x, vertical=y))
    return config, truth, rows


def paired_plot(panels, labels, name):
    fig, axes = plt.subplots(1, 2, figsize=(8, 4), sharey=True, layout="constrained")
    for ax, (title, series) in zip(axes, panels):
        ax.set_facecolor(PAPER)
        for color, values in zip(COLORS, series):
            for pair in zip(*values, strict=True):
                ax.plot([0, 1], pair, color=color, lw=1, marker="o", alpha=.45, ms=5)
            means = [sum(group)/len(group) for group in values]
            ax.plot([0, 1], means, color=color, lw=3)
            for i, mean in enumerate(means):
                ax.text(-.06 if i == 0 else 1.06, mean, f"{mean:.2f}",
                        va="center", ha="right" if i == 0 else "left", color=color, size=14)
        ax.set_title(title, size=16)
        ax.set_xticks([0, 1], labels=labels)
        ax.set_xlim(-.5, 1.5)
        ax.set_ylim(0, 2.5)
        ax.set_axisbelow(True)
        ax.grid(axis="y", color="#dce2dd")
        ax.spines[:].set_visible(False)
        ax.tick_params(labelsize=13, length=0)
    axes[0].set_ylabel("RMSE (coordinate units)", size=14)
    save(fig, name)


if __name__ == "__main__":
    first, truth, short = read_run(Path(sys.argv[1]))
    second, reference, long = read_run(Path(sys.argv[2]))
    torch.testing.assert_close(truth, reference, atol=0, rtol=0)
    for key in ("seeds", "eval_seed", "samples", "batch", "centers", "weights", "sigma", "amplitude"):
        if first[key] != second[key]:
            raise ValueError(f"Unmatched setting: {key}")

    def values(rows, route, calls, metric):
        return [r[metric] for r in rows if r["route"] == route and r["calls"] == calls]

    directions = []
    for metric in ("horizontal", "vertical"):
        directions.append((metric.capitalize(), [
            [values(short, route, n, metric) for n in (1, 4)] for route in ROUTES
        ]))
    paired_plot(directions, ["1 jump", "4 jumps"], "directions.png")
    training = []
    for n in (1, 4):
        training.append(("One jump" if n == 1 else "Four jumps", [
            [values(rows, route, n, "rmse") for rows in (short, long)] for route in ROUTES
        ]))
    paired_plot(training, [f"{c['steps']:,}" for c in (first, second)], "training.png")
    (OUT / "followup.json").write_text(json.dumps(short+long, indent=2)+"\n")
