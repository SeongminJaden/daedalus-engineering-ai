"""Plot center-majority angles for independent three-roller placements."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def draw(record, output):
    rows = record["all_triplets"]["decoded"]
    n = rows[0]["full"]["samples"]
    grid = np.zeros((len(rows), n), dtype=bool)
    for i, row in enumerate(rows):
        grid[i, row["majority_steps"]] = True
        if grid[i].sum() != row["full"]["middle_above_half"]:
            raise ValueError("Inconsistent angle count")
    counts = grid.sum(axis=0)
    angles = np.arange(n) * 360/n
    peak = counts.argmax()
    fig, (top, ax) = plt.subplots(2, 1, sharex=True, figsize=(11, 6.4),
                                  height_ratios=[1, 3], layout="constrained")
    fig.suptitle("Where does the center roller carry over half the load?", weight="bold", fontsize=15)
    top.bar(angles, counts, width=320/n, color="#266679")
    top.set(ylabel="Placements", ylim=(0, counts.max()+2), yticks=[0, 5, 10])
    top.annotate(f"{counts[peak]} of {len(rows)} at {angles[peak]:g}°", (angles[peak], counts[peak]),
                 (38, counts[peak]), arrowprops=dict(arrowstyle="->"), va="center")
    y, x = np.nonzero(grid)
    ax.scatter(angles[x], y+1, marker="s", s=18, color="#b53f22")
    ax.set(xlim=(-2, 360), xticks=np.arange(0, 361, 30), ylim=(len(rows)+.5, .5),
           yticks=[row["center"] for row in rows], ylabel="Center roller index",
           xlabel="Common rotation from archived orientation (degrees)")
    ax.set_axisbelow(True)
    ax.grid(color="#e2e7ec", linewidth=.6)
    for panel in (top, ax):
        panel.spines[["top", "right"]].set_visible(False)
    source = sum(row["full"]["middle_above_half"] for row in record["all_triplets"]["source"])
    fig.supxlabel(f"Job 400   /   Red squares: WEB export ({grid.sum():,} of {grid.size:,})   /   Source: {source} of {grid.size:,}   /   W/k = {record['full_load_travel_mm']} mm",
                  fontsize=10, color="#445667")
    fig.savefig(output, dpi=140)
    plt.close(fig)


if __name__ == "__main__":
    data = Path("docs/physical_ai")
    draw(json.loads((data / "workcell-web-400-platen-phase.json").read_text()),
         data / "workcell-web-400-platen-phase.png")
