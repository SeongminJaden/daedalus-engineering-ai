# /// script
# requires-python = ">=3.10"
# dependencies = ["matplotlib==3.10.8"]
# ///
"""Draw the radial ranges of the four surviving job 400 axle profiles."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def draw(directory, output):
    raw = json.loads((directory / "workcell-web-400-pin-radial-band.json").read_text())
    continuous = json.loads((directory / "workcell-web-400-axle-continuous.json").read_text())
    if continuous["export_sha256"] != raw["assets"]["workcell_glb.low.glb"]["sha256"]:
        raise ValueError("Axle measurements refer to different exports")
    extents = raw["export_extents_across_sampled_sections_mm"]
    labels = [f"Roller {index}" for index in (12, 13, 17, 23)] + ["Roller 23, recentered"]
    ranges = [extents[f"pin-{i}-1"] for i in (12, 13, 17, 23)]
    ranges.append((continuous["inner_mm"], continuous["outer_mm"]))
    low, high = raw["radial_band_mm"]
    with plt.rc_context({"svg.fonttype":"none", "svg.hashsalt":"job400-axle", "font.size":10}):
        fig, ax = plt.subplots(figsize=(8, 3.7))
        ax.axvspan(low, high, color="#e1f1ed")
        for y, (inner, outer) in enumerate(ranges):
            color = "#116450" if low <= inner <= outer <= high else "#9e452b"
            ax.plot([inner, outer], [y, y], marker="|", markersize=12, color=color, linewidth=2)
        ax.set(yticks=range(len(labels)), yticklabels=labels, xlabel="Distance from inspection axis (mm)",
               xlim=(5.60, 6.55), ylim=(4.55, -.8))
        ax.text((low+high)/2, -.55, "Permitted radial band", ha="center", color="#116450", fontsize=9)
        ax.set_title("Axle-pin radii on the four surviving roller ends", loc="left", fontweight="bold", pad=12)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.tick_params(axis="y", length=0)
        fig.tight_layout()
        fig.savefig(output, format="svg", metadata={"Date":None})
        lines = output.read_text().splitlines()
        output.write_text("\n".join(line.rstrip() for line in lines) + "\n")
        plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    draw(Path(__file__).resolve().parents[1] / "docs/physical_ai", args.output)
