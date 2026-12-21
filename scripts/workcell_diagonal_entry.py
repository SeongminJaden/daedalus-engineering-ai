"""Measure axial access through a single displaced bushing on the original pin axis."""
from hashlib import sha256
import json

import numpy as np

from scripts.workcell_bore_entry import approach, classify
from scripts.workcell_phase_consensus import ROOT, DIRECTIONS, bounds, load, pin_gap
from scripts.workcell_pin_footprint import PARENT_SHA

OCTAGON = "af029369cfe10a81c42c955625c2de35230ba35d3c6b1f45da5631b11ef37994"


def read(name, digest):
    data = (ROOT / name).read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Unexpected input {name}")
    return data


def study():
    parent = json.loads(read("workcell-phase-octagon-v1.json", OCTAGON))
    inputs = json.loads(read("workcell-pin-visibility-400.json", PARENT_SHA))
    source = load(read("complex-workcell-001.glb", inputs["source_sha256"]))
    shared = load(read("workcell-reuse-001.glb", inputs["shared_sha256"]))
    poses = {r["node"]: shared.graph[r["node"]] for r in parent["rows"]}
    rows = []
    for case in parent["rows"]:
        node = case["node"]
        axis = bounds(source, node).mean(axis=0)[[0, 2]]
        pose, key = poses[node]
        target = pose.copy()
        direction = np.asarray(DIRECTIONS[case["direction"]])
        target[[0, 2], 3] += direction * case["signed_distance_um"] * 1e-6 / np.linalg.norm(direction)
        shared.graph.update(frame_to=node, matrix=target, geometry=key)
        gap = pin_gap(source, shared, node)
        if not np.isclose(gap, case["gap_um"], rtol=0, atol=1e-8):
            raise ValueError("Placement differs from pixel experiment")
        mesh = shared.geometry[key].copy().apply_transform(target)
        bracket = approach(mesh, axis - mesh.bounds.mean(axis=0)[[0, 2]])
        rows.append(dict(node=node, direction=case["direction"], signed_distance_um=case["signed_distance_um"],
                         gap_um=gap, first_contact_mm=bracket, agrees_with_projection=(bracket is None)==(gap>0)))
    depths = []
    for depth in (.5, .75, .9, 1.):
        states = [classify(r["first_contact_mm"], depth) for r in rows]
        depths.append(dict(depth_mm=depth, clear=states.count("clear"), contact=states.count("contact"),
                           unresolved=states.count("unresolved"),
                           clear_then_blocked=sum(s == "clear" and r["first_contact_mm"] is not None
                                                  for r, s in zip(rows, states, strict=True))))
    return dict(schema="daedalus.workcell_diagonal_entry.v1", parent_sha256=OCTAGON,
                source_sha256=inputs["source_sha256"], shared_sha256=inputs["shared_sha256"],
                diameter_mm=19.96, scope="Local flat-ended pin descent from the upper face. Isolated rigid bushing only.",
                depths=depths, rows=rows)


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
