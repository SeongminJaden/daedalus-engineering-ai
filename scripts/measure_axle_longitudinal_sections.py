"""Measure the axial projection of each bridge in the archived job 400 workcell."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

import trimesh

from core.section_clearance import measure


def rows(scene):
    for index in range(24):
        x = index * .05
        for bank, start, end in [("+Z", .001, .004), ("-Z", -.404, -.401)]:
            cut = measure(scene, plane="y", at=.781, project="z",
                          window=[start, end, x - .007, x + .007])
            widths = cut["widths_m"]
            yield (index, bank, len(widths), 1000 * sum(widths),
                   1000 * max(widths, default=0.), 1000 * max(cut["gaps_m"], default=0.))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Directory with workcell.glb and decoded.glb")
    args = parser.parse_args()
    record = Path(__file__).resolve().parents[1] / "docs/physical_ai/workcell-web-400-tray-localization.json"
    hashes = json.loads(record.read_text())["mesh_sha256"]
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("asset", "roller", "bank", "intervals", "covered_mm",
                     "longest_span_mm", "largest_internal_gap_mm"))
    for filename in ("workcell.glb", "decoded.glb"):
        path = args.directory / filename
        if hashlib.sha256(path.read_bytes()).hexdigest() != hashes[filename]:
            parser.error(f"Expected archived {filename}")
        scene = trimesh.load_scene(path, process=False)
        for roller, bank, count, *lengths in rows(scene):
            writer.writerow((filename, roller, bank, count, *(f"{value:.6f}" for value in lengths)))
