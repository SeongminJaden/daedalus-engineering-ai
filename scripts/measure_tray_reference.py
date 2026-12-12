"""Reuse one measured ring normal at every bore on the same job 400 tray."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from scripts.compare_bushing_context import guided_margin_um
from scripts.measure_bushing_probe_tilt import bushings


def measure(directory, ring_record):
    record = json.loads(ring_record.read_text())
    paths = [directory / n for n in ("workcell.glb", "decoded.glb")]
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    if hashes != record["sha256"] or record["job"] != 400 or record["ring_sites"] != 16:
        raise ValueError("Expected job 400 full-ring measurements for these two meshes")
    original, export = (bushings(p) for p in paths)
    rows = {r["name"]: r for r in record["bushings"]}
    expected = {f"bushing-{i}-{j}" for i in range(4) for j in range(9)}
    if any(set(parts) != expected for parts in (rows, original, export)):
        raise ValueError("Expected four matched trays with nine bushings each")
    trials = []
    for tray in range(4):
        names = [f"bushing-{tray}-{j}" for j in range(9)]
        for ref in names:
            slope = rows[ref]["export"]["slope_xz"]
            targets = []
            for target in names:
                pivot = np.asarray(rows[target]["pivot_m"])
                radius = record["diameter_mm"] / 2
                targets.append(dict(target=target,
                                    export_um=guided_margin_um(export[target], pivot, slope, radius),
                                    original_um=guided_margin_um(original[target], pivot, slope, radius)))
            trials.append(dict(reference=ref, targets=targets))
    return dict(job=400, sha256=hashes, ring_record_sha256=hashlib.sha256(ring_record.read_bytes()).hexdigest(),
                diameter_mm=record["diameter_mm"], trials=trials)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("ring_record", type=Path)
    args = parser.parse_args()
    print(json.dumps(measure(args.directory, args.ring_record), indent=2, allow_nan=False))
