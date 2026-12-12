# /// script
# requires-python = ">=3.10"
# dependencies = ["matplotlib==3.10.8"]
# ///
"""Draw measured contact gaps for three platen placements on the job 400 meshes."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def draw(record, output):
    with plt.rc_context({"svg.fonttype": "none", "svg.hashsalt": "platen-contact-400"}):
        fig, axes = plt.subplots(1, 2, figsize=(8, 3.4), layout="constrained", sharey=True)
        for ax, key, title in zip(axes, ("source", "decoded"), ("Source", "WEB export"), strict=True):
            asset = record[key]
            cases = {row["x_offset_mm"]: row for row in asset["placement_offsets"]}
            cases[0.] = asset
            offsets = sorted(cases)
            gaps = [cases[offset]["gaps_mm"] for offset in offsets]
            im = ax.imshow(gaps, cmap="Blues", vmin=0, vmax=0.9, aspect="auto")
            for i, row in enumerate(gaps):
                for j, gap in enumerate(row):
                    label = "contact" if abs(gap) <= 1e-7 else f"{gap:.6f}".rstrip("0")
                    ax.text(j, i, label, ha="center", va="center", color="white" if gap > 0.5 else "#102639")
            ax.set(xticks=range(len(record["rollers"])), xticklabels=record["rollers"],
                   yticks=range(len(offsets)), yticklabels=[f"{off:+g}" for off in offsets],
                   xlabel="Roller index", title=title)
        axes[0].set_ylabel("Platen center offset (mm)")
        fig.colorbar(im, ax=axes, label="Gap (mm)", shrink=.82)
        fig.suptitle("Which rollers support the loaded platen?", fontweight="bold")
        fig.savefig(output, metadata={"Date": None}, format="svg")
        plt.close(fig)
    output.write_text("\n".join(line.rstrip() for line in output.read_text().splitlines()) + "\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("record", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    draw(json.loads(args.record.read_text()), args.output)
