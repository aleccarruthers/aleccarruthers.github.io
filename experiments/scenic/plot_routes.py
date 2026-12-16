"""Plot the within-seed change in the benefit of using four jumps."""
import json
from pathlib import Path
from statistics import mean
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

LABELS = {"base": "Original", "right": "Right", "left": "Left",
          "up": "Up", "down": "Down", "zigzag": "Right then left"}


def plot(folder):
    config = json.loads((folder / "config.json").read_text())
    rows = json.loads((folder / "metrics.json").read_text())
    index = {(r["route"], r["seed"], r["updates"], r["calls"]): r["rmse"] for r in rows}
    checkpoints = [config["early"], config["steps"]]
    fig, axes = plt.subplots(2, 3, figsize=(9, 6.2), sharey=True, layout="constrained")
    fig.set_facecolor("#faf9f6")
    for ax, (route, title) in zip(axes.flat, LABELS.items(), strict=True):
        ax.set_facecolor("#faf9f6")
        ax.axhline(0, color="#575f59", linestyle="--", linewidth=1)
        pairs = []
        for seed in config["seeds"]:
            pair = [index[route, seed, step, 4] - index[route, seed, step, 1]
                    for step in checkpoints]
            pairs.append(pair)
            ax.plot([0, 1], pair, color="#78868b", alpha=.65, marker="o", ms=4, lw=1)
        averages = [mean(values) for values in zip(*pairs)]
        ax.plot([0, 1], averages, color="#125a49", lw=3, marker="D", ms=6)
        for i, value in enumerate(averages):
            ax.text(-.08 if i == 0 else 1.08, value, f"{value:+.2f}", size=11,
                    color="#125a49", ha="right" if i == 0 else "left", va="center",
                    bbox=dict(facecolor="#faf9f6", edgecolor="none", pad=1))
        ax.set_title(title, fontsize=14)
        ax.set_xticks([0, 1], labels=[f"{step:,}" for step in checkpoints])
        ax.set_xlim(-.65, 1.65)
        ax.tick_params(length=0, labelsize=11)
        ax.spines[:].set_visible(False)
        ax.grid(axis="y", color="#dce2dd", lw=.6)
        ax.set_axisbelow(True)
    fig.supylabel("Endpoint RMSE difference (four jumps − one jump)", fontsize=12)
    fig.supxlabel("Training updates     ·     Gray lines show five seeds, green shows their mean", fontsize=12)
    fig.suptitle("Above zero favors one jump  ·  Below zero favors four", fontsize=15)
    fig.savefig(folder / "routes.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    plot(Path(sys.argv[1]))
