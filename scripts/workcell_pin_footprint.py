"""Compare point probes and square pixel depth estimates on registered pin axes."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts.workcell_pin_visibility import ROOT, ROSTER, bounds, load, placement_checks, sample, score

PARENT_SHA = "5d10e02e57d30669693b917446ef989a6dc20a35afa58bfe096c5f3d4f34cb36"
WIDTHS_UM = (40, 100, 250, 500)
SIDE = 5


def offsets(side=SIDE):
    axes = .00998 * np.vstack((np.eye(2), -np.eye(2)))
    line = (np.arange(side) + .5) / side - .5
    grid = np.stack(np.meshgrid(line, line), axis=-1).reshape(-1, 2)
    return np.vstack([(axes[:, None, :] + grid * width * 1e-6).reshape(-1, 2) for width in WIDTHS_UM])


def aggregate(hits):
    valid = np.isfinite(hits).all(axis=-1)
    # Higher world Y is nearer to the overhead camera. Reject incomplete pixels.
    safe = np.where(valid[..., None], hits, 0.)
    return {key: np.where(valid, values, np.nan) for key, values in (
        ("nearest", safe.max(axis=-1)), ("median", np.median(safe, axis=-1)),
        ("mean", safe.mean(axis=-1)))}


def study(blob):
    archive = (ROOT / "workcell-pin-visibility-400.json").read_bytes()
    parent = json.loads(archive)
    raw = (ROOT / "complex-workcell-001.glb").read_bytes()
    shared = (ROOT / "workcell-reuse-001.glb").read_bytes()
    if (sha256(archive).hexdigest() != PARENT_SHA or sha256(raw).hexdigest() != parent["source_sha256"]
            or sha256(shared).hexdigest() != parent["shared_sha256"]):
        raise ValueError("Changed reference inputs")
    source = load(raw)
    centers = {k: bounds(source, k).mean(axis=0) for k in sorted(ROSTER)}
    points = [(k, p[0], p[2]) for k, p in centers.items()]
    def probe(scene):
        grids = [offsets(n) for n in (SIDE, 7)]
        heights, _ = sample(scene, points=points, offsets=np.vstack(grids))
        return [part.reshape(len(centers), len(WIDTHS_UM), 4, -1)
                for part in np.split(heights, [len(grids[0])], axis=1)]
    ref = probe(source)
    if not all(np.isfinite(grid).all() for grid in ref):
        raise ValueError("Incomplete source pixel")
    def measure(data):
        scene = load(data)
        check = placement_checks(scene, centers)
        if check["status"] != "measured":
            raise ValueError("Unregistered candidate")
        gaps = check["radial_gap_um"]
        hits = probe(scene)
        central = SIDE**2 // 2
        point = score(ref[0][:,0,:,central], hits[0][:,0,:,central], gaps)
        digest = sha256(data).hexdigest()
        if digest == parent["candidate_sha256"] and point != parent["layouts"]["pin_axes"]:
            raise ValueError("Point control changed")
        rows = []
        for side, original, observed in zip((SIDE, 7), ref, hits, strict=True):
            if score(original[:,0,:,side**2//2], observed[:,0,:,side**2//2], gaps) != point:
                raise ValueError("Grid center changed")
            for i, width in enumerate(WIDTHS_UM):
                a, b = aggregate(original[:, i]), aggregate(observed[:, i])
                for name in a:
                    result = score(a[name], b[name], gaps)
                    sites = result.pop("sites")
                    rows.append(dict(side=side, width_um=width, method=name, **result,
                                     false_alarms=[k for k, v in sites.items() if v["verdict"] == "false_alarm"],
                                     missed=[k for k, v in sites.items() if v["verdict"] == "missed"]))
        return dict(sha256=digest, point_failed=point["failed"], point_counts=point["counts"], rows=rows)
    return dict(schema="daedalus.workcell_pin_footprint.v1", parent_sha256=PARENT_SHA,
                side_samples=[SIDE, 7], depth_limit_mm=.5, shared=measure(shared), candidate=measure(blob),
                scope="Four cardinal pixels per site at 9.98 mm radius. Synthetic depth aggregation only.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    print(json.dumps(study(parser.parse_args().candidate.read_bytes()), indent=2, allow_nan=False))
