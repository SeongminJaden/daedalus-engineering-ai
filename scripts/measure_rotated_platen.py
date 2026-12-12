"""Check platen support on rollers 19–21 at the archived maximum-drop orientation."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from scripts.measure_roller_platen_pitch import equilibrium
from scripts.measure_workcell_roller_turn import roller_profiles


def measure(path, axes, normal):
    nx, ny = normal
    rotation = np.array([[ny, nx], [-nx, ny]])
    lanes = []
    for i, profile in enumerate(roller_profiles(path, axes, 0.300)):
        if 19 <= i <= 21:
            lanes.append(axes[i] + profile @ rotation / 1000)
    center = axes[20][0]
    nominal = equilibrium(lanes, center)
    nominal["placement_offsets"] = [
        dict(x_offset_mm=offset, **equilibrium(lanes, center + offset / 1000))
        for offset in (-1., 1.)
    ]
    left, right = nominal["placement_offsets"]
    transition = left["support_x_span_m"][1]
    shared_vertex = abs(transition - right["support_x_span_m"][0]) < 1e-10
    if shared_vertex and center - .001 < transition < center + .001:
        # Adjacent support segments meet at a single load line. Replay
        # either side and at the vertex to expose non-unique pitch there.
        nominal["support_transition"] = dict(
            x_offset_mm=(transition - center) * 1000,
            replay=[dict(offset_from_transition_um=offset, **equilibrium(lanes, transition + offset * 1e-6))
                    for offset in (-1., 0., 1.)])
    return nominal


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    cli.add_argument("synchrony_report", type=Path)
    args = cli.parse_args()
    prior = json.loads(args.synchrony_report.read_text())
    pair = next(p for p in prior["decoded"]["pairs"] if (p["left"], p["right"]) == (20, 21))
    normal = pair["continuous"]["minimum"]["normal_xy"]
    manifest = json.loads((args.directory / "manifest.json").read_text())
    axes = sorted(c[:2] for c in manifest["anchors"]["roller"]["bounds_centers_m"])
    result = dict(job=400, rollers=[19, 20, 21], normal_xy=normal, contact_width_m=0.300,
                  platen_length_m=0.150, center_x_m=axes[20][0])
    for asset, name in (("source", "workcell.glb"), ("decoded", "decoded.glb")):
        path = args.directory / name
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != prior[asset]["sha256"]:
            cli.error(f"Digest mismatch for {name}")
        result[asset] = dict(sha256=digest, **measure(path, axes, normal))
    print(json.dumps(result, indent=2, allow_nan=False))
