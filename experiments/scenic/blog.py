"""From this directory run python blog.py runs/paired to regenerate the post."""
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import torch

from scenic import BUDGETS, CENTERS, SIGMA, reference, shift

OUT = Path(__file__).resolve().parents[2] / "public/images/scenic"
COLORS = ["#13634e", "#b1481a"]
ROUTES = ["base", "detour"]
PAPER = "#faf9f6"


def save(fig, name):
    fig.savefig(OUT / name, dpi=140, facecolor=PAPER)
    plt.close(fig)


def clouds(folder, config, truth, history):
    # Use the same particles and axis limits throughout, including the detour.
    count = 256
    seed = config["seeds"][0]
    runs = [torch.load(folder / f"{route}-MeanFlow-{seed}.pt", weights_only=True)["paths"]
            for route in ROUTES]
    for calls in (0, *BUDGETS):
        fig, axes = plt.subplots(1, 2, figsize=(8, 4))
        fig.subplots_adjust(left=.05, right=.98, bottom=.12, top=.88, wspace=.16)
        for i, ax in enumerate(axes):
            ax.set_facecolor(PAPER)
            ax.set_aspect("equal")
            ax.set_title(["Original", "Detour"][i], color=COLORS[i], size=18)
            for center in CENTERS:
                ax.add_patch(plt.Circle(center.tolist(), 3*SIGMA, color="#dce2dd", zorder=0))
            if calls:
                points = runs[i][f"MeanFlow-{calls}"][-1, :count]
            else:
                # Integrate the reference once and translate it in the moving frame.
                times = torch.linspace(1., 0., len(history), dtype=torch.float64)
                offsets, _ = shift(times[:, None], config["amplitude"] * i)
                paths = history + offsets[:, None, :]
                ax.plot(paths[:, :48, 0], paths[:, :48, 1], lw=1, color=COLORS[i], alpha=.5)
                ax.scatter(*paths[0, :48].T, s=12, color="#3a4140")
                points = truth[:count]
            ax.scatter(*points.T, color=COLORS[i], s=10, alpha=.8, linewidths=0)
            ax.set(xlim=(-3.5, 4.5), ylim=(-3.4, 3.4), xticks=[-2, 0, 2, 4], yticks=[-2, 0, 2])
            ax.tick_params(labelsize=13, colors="#48544d", length=3)
            for spine in ax.spines.values():
                spine.set_color("#bdc7bf")
        save(fig, f"steps-{calls}.png")


def errors(rows):
    fig, ax = plt.subplots(figsize=(8, 4.3), layout="constrained")
    ax.set_facecolor(PAPER)
    for i, route in enumerate(ROUTES):
        subset = [row for row in rows if row["model"] == "MeanFlow" and row["route"] == route]
        for j, calls in enumerate(BUDGETS):
            values = [row["rmse"] for row in subset if row["calls"] == calls]
            x = j + (i-.5)*.35
            mean = sum(values)/len(values)
            ax.scatter([x]*len(values), values, facecolors="none", edgecolors=COLORS[i],
                       s=45, label=["Original", "Detour"][i] if j == 0 else None)
            ax.hlines(mean, x-.10, x+.10, colors=COLORS[i], lw=3)
            ax.text(x, max(values)+.09, f"{mean:.2f}", ha="center", color=COLORS[i], size=14)
    ax.set_xticks(range(4), labels=BUDGETS)
    ax.set_ylim(0, 2.65)
    ax.set_xlabel("MeanFlow jumps", size=15)
    ax.set_ylabel("Endpoint RMSE (coordinate units)", size=14)
    ax.tick_params(labelsize=13)
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#dce2dd")
    ax.spines[:].set_visible(False)
    ax.legend(loc="upper right", ncols=2, frameon=False, fontsize=14)
    save(fig, "errors.png")


if __name__ == "__main__":
    torch.set_num_threads(1)
    folder = Path(sys.argv[1])
    if not (folder / "complete").exists():
        raise SystemExit("Incomplete run")
    OUT.mkdir(exist_ok=True)
    config = json.loads((folder / "config.json").read_text())
    truth = torch.load(folder / "truth.pt", weights_only=True)
    z = torch.randn(config["samples"], 2, generator=torch.Generator().manual_seed(config["eval_seed"]))
    steps = json.loads((folder / "reference.json").read_text())["steps"]
    history = []
    reference(z[:48], steps, history=history)
    history = torch.stack(history)
    torch.testing.assert_close(history[-1], truth[:48])
    clouds(folder, config, truth, history)
    metrics = json.loads((folder / "metrics.json").read_text())
    errors(metrics)
    (OUT / "metrics.json").write_text(json.dumps(metrics, indent=2)+"\n")
