"""Enumerate four-site inspection plans on a 4 by 9 bushing bank."""
import argparse
from hashlib import sha256
from itertools import permutations, product
import json
import math
from pathlib import Path

from scripts import workcell_bore_entry as entry
from scripts import workcell_collision_layer as layer


def plans():
    columns = range(9)
    return dict(one_column=((i,)*4 for i in columns),
                distinct_columns=permutations(columns, 4),
                unrestricted=product(columns, repeat=4))


def candidate_cases(blob, archive):
    raw = (entry.ROOT / "complex-workcell-001.glb").read_bytes()
    sidecar = (entry.ROOT / "workcell-bushing-collision-v1.glb").read_bytes()
    if sha256(raw).hexdigest() != "7b33ebebee27b6ade7a13edd6efe18b49d5091f15dc21d4ee1ae5533970a210b":
        raise ValueError("Source workcell changed")
    if sha256(sidecar).hexdigest() != archive["collision_sha256"]:
        raise ValueError("Collision geometry changed")
    source = entry.load(raw)
    centers = {n: source.geometry[n].bounds.mean(axis=0) for n in entry.ROSTER}
    scene = entry.load(blob)
    layer.summarize(scene, centers)
    targets = {layer.bushing_name(m): m.bounds.mean(axis=0) for m in scene.dump()}
    collision = entry.load(sidecar)
    origin, normals, support = entry.planes(next(iter(collision.geometry.values())))
    rows = [r for r in archive["cases"] if r["axis"] == "source"]
    for name in sorted(entry.ROSTER):
        pose, _ = collision.graph[name]
        offset = targets[name][[0, 2]] - pose[[0, 2], 3] - origin
        gap = min(support - normals @ offset) - .00998
        rows.append(dict(name=name, axis="visual", gap_um=float(gap * 1e6)))
    return rows


def screen(cases, relief_um):
    if not math.isfinite(relief_um) or not 0 <= relief_um < 9980:
        raise ValueError("Expected a positive remaining pin radius")
    gaps = {}
    for row in cases:
        key = row["axis"], row["name"]
        gap = row["gap_um"]
        if key in gaps or not math.isfinite(gap) or (
                "contacts" in row and (not row["agrees"] or (gap <= 0) != bool(row["contacts"]))):
            raise ValueError("Unverified or repeated bore")
        gaps[key] = gap
    if set(gaps) != set(product(("source", "visual"), entry.ROSTER)):
        raise ValueError("Incomplete bore bank")
    if any(gaps["source", name] <= 0 for name in entry.ROSTER):
        raise ValueError("Source already blocked")
    blocked = sorted(name for name in entry.ROSTER if gaps["visual", name] + relief_um <= 0)
    clear = [[f"bushing-{i}-{j}" not in blocked for j in range(9)] for i in range(4)]
    layouts = {}
    for kind, choices in plans().items():
        total = passes = 0
        first = None
        for cols in choices:
            total += 1
            if all(clear[i][j] for i, j in enumerate(cols)):
                passes += 1
                if first is None:
                    first = list(cols)
        layouts[kind] = dict(total=total, all_clear=passes, false_clear=passes if blocked else 0,
                             first_clear_columns=first)
    return dict(radius_reduction_um=relief_um, blocked=blocked, layouts=layouts)


def report(candidate=None):
    raw = (entry.ROOT / "workcell-bore-contacts-v1.json").read_bytes()
    if sha256(raw).hexdigest() != entry.CONTACT_SHA256:
        raise ValueError("Unexpected WEB archive")
    record = json.loads(raw)
    if candidate is not None:
        path, expected = candidate
        blob = Path(path).read_bytes()
        if sha256(blob).hexdigest() != expected:
            raise ValueError("Unexpected candidate")
        record.update(visual_sha256=expected, cases=candidate_cases(blob, record))
    return dict(schema="daedalus.bore_inspection.v1", visual_sha256=record["visual_sha256"],
                collision_sha256=record["collision_sha256"],
                archive_sha256=entry.CONTACT_SHA256 if candidate is None else None,
                cases=[screen(record["cases"], r) for r in (0, 50, 100, 150, 200, 250, 350)],
                scope="One site per row. Analytical radius reduction from 9980 um at fixed mid-bore "
                      "axes. Layout counts have no probability weights. No insertion or load test.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", nargs=2, metavar=("GLB", "SHA256"))
    print(json.dumps(report(parser.parse_args().candidate), indent=2, allow_nan=False))
