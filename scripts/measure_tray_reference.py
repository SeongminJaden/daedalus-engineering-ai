"""Reuse one measured ring normal at every bore on the same job 400 tray."""
import argparse
import hashlib
import json
from itertools import combinations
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


def reference_plan(report):
    """Find a minimum reference set covering every reachable target on both meshes."""
    plans = []
    for tray in range(4):
        prefix = f"bushing-{tray}-"
        trials = sorted((r for r in report["trials"] if r["reference"].startswith(prefix)),
                        key=lambda r: r["reference"])
        margins = {r["reference"]: {x["target"]: min(x["export_um"], x["original_um"])
                                   for x in r["targets"]} for r in trials}
        targets = sorted(margins)
        reachable = [t for t in targets if any(v[t] > 0 for v in margins.values())]
        best = None
        for count in range(1, len(targets) + 1):
            for refs in combinations(targets, count):
                assignments = {t: max(refs, key=lambda ref: margins[ref][t]) for t in reachable}
                worst = min((margins[ref][t] for t, ref in assignments.items()), default=0.)
                if worst > 0 and (best is None or worst > best["minimum_margin_um"]):
                    best = dict(references=list(refs), assignments=assignments, minimum_margin_um=worst)
            if best is not None:
                break
        plans.append(dict(tray=tray, unreachable=sorted(set(targets)-set(reachable)), plan=best))
    return {key: report[key] for key in ("job", "sha256", "ring_record_sha256", "diameter_mm")} | dict(trays=plans)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("ring_record", type=Path)
    parser.add_argument("--plan", action="store_true", help="Select references for every jointly reachable target")
    args = parser.parse_args()
    result = measure(args.directory, args.ring_record)
    print(json.dumps(reference_plan(result) if args.plan else result, indent=2, allow_nan=False))
