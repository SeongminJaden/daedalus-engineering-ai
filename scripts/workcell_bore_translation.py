"""Test the frozen four X probes against independent projected gaps during X and Z translation."""
from collections import Counter
from hashlib import sha256
import json

import numpy as np

from scripts.workcell_binding_audit import pin_gap
from scripts.workcell_binding_rays import EDGE_MM, NODE, ROOT, bounds, load, sample

HELD_OUT = "bushing-1-8"
OFFSETS_UM = (-100, -60, -40, -20, -10, 10, 20, 40, 60, 100)


def verdict(gap, failed):
    if not np.isfinite(gap):
        raise ValueError("Missing gap")
    if gap <= 0:
        return "detected" if failed else "missed"
    return "false_alarm" if failed else "clear"


def measure(source, node, raw):
    center = bounds(source, node).mean(axis=0)[[0, 2]]
    def depths(scene):
        z, names = sample(scene, points=[(node, *center)], offsets=np.c_[EDGE_MM, np.zeros(4)] / 1000)
        if not np.isfinite(z).all():
            raise ValueError("Missing depth observation")
        return z[0], names[0]
    reference, names = depths(source)
    floor = "bin-" + node.split("-")[1]
    if names.tolist() != [node, floor, floor, node]:
        raise ValueError("Unexpected reference registration")
    scene = load(raw)
    pose, key = scene.graph[node]
    rows = []
    for axis, steps in (("X", (0, *OFFSETS_UM)), ("Z", OFFSETS_UM)):
        for step in steps:
            target = pose.copy()
            target[0 if axis == "X" else 2, 3] += step * 1e-6
            scene.graph.update(frame_to=node, matrix=target, geometry=key)
            measured, _ = depths(scene)
            failed = np.flatnonzero(abs(measured - reference) > .0005).tolist()
            gap = pin_gap(source, scene, node)
            rows.append(dict(axis=axis, offset_um=step, gap_um=gap, failed_indices=failed,
                             verdict=verdict(gap, failed)))
    return rows


def study():
    raw = (ROOT / "workcell-reuse-001.glb").read_bytes()
    ref = json.loads((ROOT / "workcell-bore-rays-400.json").read_bytes())
    if sha256(raw).hexdigest() != ref["shared_sha256"] or list(EDGE_MM) != ref["edge_x_mm"]:
        raise ValueError("Changed mesh or ray locations")
    source = load(raw)
    cases = {node: measure(source, node, raw) for node in (NODE, HELD_OUT)}
    totals = {axis: dict(Counter(r["verdict"] for rows in cases.values() for r in rows
                                 if r["axis"] == axis and r["offset_um"])) for axis in ("X", "Z")}
    return dict(schema="daedalus.workcell_bore_translation.v1", source_sha256=ref["shared_sha256"],
                edge_x_mm=list(EDGE_MM), depth_limit_mm=.5, pin_diameter_mm=19.96,
                translated_counts=totals, cases=cases,
                scope="Local translations of one decoded placement at a time. Zero controls excluded from totals.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
