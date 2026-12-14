"""Compare the weakest roller reaction across the archived job 400 placement grid."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from scripts.measure_platen_compliance import reactions


def draw(record, output):
    steps = np.arange(-500, 501) / 100
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
    fig.suptitle("Load on the least-loaded roller", fontsize=16, weight="bold")
    for ax, key, label, color, ymax in zip(axes, ("source", "decoded"), ("Source", "WEB export"),
                                           ("#16636a", "#ad4221"), (35, 5), strict=True):
        lanes = [np.asarray(lane) for lane in record[key]["crown_xy_mm"]]
        minimum = np.array([min(reactions([lane - [x, 0.] for lane in lanes], .5)["shares"])
                            for x in steps])
        count = np.count_nonzero(minimum > .02)
        ax.fill_between(steps, minimum*100, color=color, alpha=.12)
        ax.plot(steps, minimum*100, color=color, lw=2.3)
        ax.axhline(2, color="#495664", ls="--", lw=1)
        ax.set(xlim=(-5, 5), ylim=(0, ymax), xticks=[-5, -2.5, 0, 2.5, 5],
               xlabel="Platen offset (mm)", ylabel="Minimum load share (%)")
        ax.set_title(f"{label}    ·    {count:,} of 1,001 above 2%", color=color, weight="bold", fontsize=11)
        ax.grid(axis="y", alpha=.2)
        ax.spines[["right", "top"]].set_visible(False)
    fig.supxlabel("Job 400   /   Rollers 19–21   /   W/k = 0.5 mm   /   Vertical spring model   /   Y scales differ",
                  fontsize=10, color="#495664")
    fig.savefig(output, dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    data = Path("docs/physical_ai")
    draw(json.loads((data / "workcell-web-400-platen-compliance.json").read_text()),
         data / "workcell-web-400-roller-load.png")
