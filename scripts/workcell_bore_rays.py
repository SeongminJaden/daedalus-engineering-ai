"""Compare four overhead edge depths with projected 19.96 mm pin gaps at all sites."""
import argparse
from collections import Counter
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path

import numpy as np

from scripts.workcell_binding_rays import EDGE_MM, ROOT, bounds, load, sample
from scripts.workcell_comparison import ROSTER, placement_checks


def coverage(rows):
    """Minimize the ray count on three trays, then score the fourth without refitting."""
    failures = {k: set(v["failed"]) for k, v in rows.items() if v["failed"]}
    subsets = [c for n in range(5) for c in combinations(range(4), n)]
    def fit(keys):
        return next(c for c in subsets if all(failures[k].intersection(c) for k in keys))
    folds = []
    for tray in range(4):
        test = {k for k in failures if k.startswith(f"bushing-{tray}-")}
        chosen = fit(failures.keys() - test)
        folds.append(dict(test_tray=tray, ray_indices=list(chosen), test_failures=len(test),
                          missed=sorted(k for k in test if not failures[k].intersection(chosen))))
    return dict(full_fit_indices=list(fit(failures)), leave_one_tray_out=folds)


def compare(reference, observed, gaps):
    ref, owners = reference
    depth, labels = observed
    if ref.shape != (len(ROSTER), 4) or any(a.shape != ref.shape for a in (depth, owners, labels)):
        raise ValueError("Expected four rays per registered bore")
    if not np.isfinite(ref).all() or set(gaps) != ROSTER:
        raise ValueError("Missing reference depth or registered gap")
    rows = {}
    for i, name in enumerate(sorted(ROSTER)):
        floor = "bin-" + name.split("-")[1]
        if owners[i].tolist() != [name, floor, floor, name]:
            raise ValueError("Unregistered reference ray")
        if not np.isfinite(gaps[name]):
            raise ValueError("Nonfinite clearance")
        delta = depth[i] - ref[i]
        failed = ~np.isfinite(delta) | (np.abs(delta) > .0005)
        rows[name] = dict(gap_um=gaps[name], failed=np.flatnonzero(failed).tolist(),
                          changed_labels=np.flatnonzero(labels[i] != owners[i]).tolist(),
                          height_change_mm=[round(float(v)*1000, 6) if np.isfinite(v) else None for v in delta])
    counts = Counter(("depth_fail" if r["failed"] else "depth_pass") +
                     ("_positive_gap" if r["gap_um"] > 0 else "_nonpositive_gap") for r in rows.values())
    return dict(coverage=coverage(rows), counts=dict(sorted(counts.items())), failed_per_ray=[sum(i in r["failed"] for r in rows.values())
                                                                 for i in range(4)], sites=rows)


def study(candidate):
    source = (ROOT / "complex-workcell-001.glb").read_bytes()
    shared = (ROOT / "workcell-reuse-001.glb").read_bytes()
    record = json.loads((ROOT / "workcell-web-400.json").read_bytes())["geometry"]
    reuse = json.loads((ROOT / "workcell-reuse-001.json").read_bytes())
    if sha256(source).hexdigest() != record["source"]["sha256"] or sha256(shared).hexdigest() != reuse["sha256"]:
        raise ValueError("Unrecognized controls")
    original = load(source)
    centers = {k: bounds(original, k).mean(axis=0) for k in sorted(ROSTER)}
    points = [(k, p[0], p[2]) for k, p in centers.items()]
    def probe(scene):
        return sample(scene, points=points, offsets=np.c_[EDGE_MM, np.zeros(4)] / 1000)
    reference = probe(original)
    def check(blob):
        scene = load(blob)
        checks = placement_checks(scene, centers)
        if checks["status"] != "measured":
            raise ValueError(f"Cannot pair placements: {checks['status']}")
        return dict(sha256=sha256(blob).hexdigest(), closed=checks["closed"],
                    **compare(reference, probe(scene), checks["radial_gap_um"]))
    control = check(shared)
    if any(r["changed_labels"] or r["failed"] or r["gap_um"] <= 0 for r in control["sites"].values()):
        raise ValueError("Shared input changed a reference observation")
    return dict(schema="daedalus.workcell_bore_rays.v1", source_sha256=record["source"]["sha256"],
                shared_sha256=control["sha256"], shared_counts=control["counts"],
                matches_web_400=sha256(candidate).hexdigest() == record["export"]["sha256"],
                edge_x_mm=list(EDGE_MM), depth_limit_mm=.5, pin_diameter_mm=19.96, candidate=check(candidate),
                scope="Fixed world axes. Four ideal overhead first hits per site. Projected surface distance only.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    print(json.dumps(study(parser.parse_args().candidate.read_bytes()), indent=2, allow_nan=False))
