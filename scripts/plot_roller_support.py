# /// script
# requires-python = ">=3.10"
# dependencies = ["matplotlib==3.10.8"]
# ///
"""Plot the effect of follower width on the archived job 400 roller profiles."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def draw(directory, output):
    def load(suffix):
        return json.loads((directory / f"workcell-web-400-roller-{suffix}.json").read_text())

    mid, wide = load("turn"), load("width")
    if mid["axes_xy_m"] != wide["axes_xy_m"] or mid["z_m"] != wide["z_m"]:
        raise ValueError("The two reports must use the same axes and midspan")
    for key in ("source", "decoded"):
        if mid[key]["sha256"] != wide[key]["sha256"]:
            raise ValueError(f"Different {key} meshes in the two reports")
    xs = list(range(len(mid["axes_xy_m"])))

    def excursion(report, asset):
        return [p["excursion_mm"] for p in report[asset]["profiles"]]

    if excursion(mid, "source") != excursion(wide, "source"):
        raise ValueError("A shared source trace requires matching measurements")
    with plt.rc_context({"svg.fonttype": "none", "svg.hashsalt": "roller-support-400", "font.size": 10}):
        fig, ax = plt.subplots(figsize=(9, 4.3), layout="constrained")
        narrow = excursion(mid, "decoded")
        broad = excursion(wide, "decoded")
        ax.vlines(xs, narrow, broad, color="#959da5", linewidth=1)
        ax.scatter(xs, broad, color="#a04723", marker="^", label="WEB · 300 mm width")
        ax.scatter(xs, narrow, color="#186685", marker="o", label="WEB · midspan")
        ax.scatter(xs, excursion(mid, "source"), marker="_", s=85,
                   color="#373c43", label="Source · both widths")
        ax.set(xlabel="Roller position along the conveyor (index)", ylabel="Peak-to-peak support excursion (mm)",
               xticks=xs, ylim=(0, .54))
        ax.set_title("Support height over one roller revolution", loc="left", fontweight="bold")
        ax.legend(loc="lower center", ncols=3, frameon=False, fontsize=9)
        ax.grid(axis="y", color="#dce1e4", linewidth=.6)
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
        fig.savefig(output, format="svg", metadata={"Date": None})
        plt.close(fig)
    output.write_text("\n".join(line.rstrip() for line in output.read_text().splitlines()) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    draw(Path(__file__).resolve().parents[1] / "docs/physical_ai", parser.parse_args().output)
